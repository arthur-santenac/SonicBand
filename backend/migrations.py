"""Mises à jour légères du schéma d'une base déjà créée.

`create_all` (SQLite) et `database/init.sql` (PostgreSQL) ne créent les tables que
si elles n'existent pas : une base créée avant l'ajout d'une colonne ne la reçoit
pas. On ajoute ici au démarrage les tables et colonnes manquantes, sans rien effacer.

On convertit aussi l'ancien rôle « super_admin » en « admin » : il n'y a plus
que deux rôles (admin et membre) et un groupe peut avoir plusieurs admins.

Enfin, les anciennes infos pratiques à champs fixes (logement, repas, transport,
contact, autres infos) deviennent des infos libres (titre + description) dans la
table evenement_info, puis leurs colonnes sont supprimées.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

# Tables apparues après la première version de la base.
TABLES_AJOUTEES = (
    "piece_jointe",
    "participation",
    "evenement_morceau",
    "evenement_info",
    "groupe_photo",
)

# table -> [(colonne, définition SQL valable pour SQLite et PostgreSQL)]
COLONNES_AJOUTEES = {
    "disponibilite": [
        ("date_fin_repet", "DATE"),
        (
            "id_dispo_type",
            "INTEGER REFERENCES disponibilite(id_dispo) ON DELETE CASCADE",
        ),
    ],
    "evenement": [
        ("date_fin_event", "DATE"),
        ("heure_arrivee", "TIME"),
    ],
}

# Anciennes colonnes d'infos pratiques -> titre de l'info libre qui les remplace.
ANCIENNES_INFOS = (
    ("logement_event", "Logement"),
    ("repas_event", "Repas"),
    ("transport_event", "Transport"),
    ("contact_event", "Contact sur place"),
    ("remarques_event", "Autres infos"),
)


def mettre_a_jour_schema(engine: Engine) -> None:
    from backend.models import Base

    # On lit tout le schéma avant d'ouvrir la transaction d'écriture : l'inspecteur
    # peut réutiliser la même connexion et annuler ce qui y a été fait.
    inspecteur = inspect(engine)
    tables = set(inspecteur.get_table_names())
    colonnes_existantes = {
        table: {c["name"] for c in inspecteur.get_columns(table)}
        for table in COLONNES_AJOUTEES
        if table in tables
    }

    for nom in TABLES_AJOUTEES:
        if nom not in tables:
            Base.metadata.tables[nom].create(engine, checkfirst=True)

    with engine.begin() as conn:
        for table, existantes in colonnes_existantes.items():
            for nom, definition in COLONNES_AJOUTEES[table]:
                if nom not in existantes:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {nom} {definition}"))
        anciennes = [
            (col, titre)
            for col, titre in ANCIENNES_INFOS
            if col in colonnes_existantes.get("evenement", set())
        ]
        for col, titre in anciennes:
            conn.execute(
                text(
                    "INSERT INTO evenement_info (id_event, titre_info, description_info) "
                    f"SELECT id_event, :titre, {col} FROM evenement "
                    f"WHERE {col} IS NOT NULL AND {col} <> '' ORDER BY id_event"
                ),
                {"titre": titre},
            )
            conn.execute(text(f"ALTER TABLE evenement DROP COLUMN {col}"))
        if "utilisateur_groupe" in tables:
            conn.execute(text("DROP INDEX IF EXISTS utilisateur_groupe_un_super_admin"))
            conn.execute(
                text("UPDATE utilisateur_groupe SET role = 'admin' WHERE role = 'super_admin'")
            )
