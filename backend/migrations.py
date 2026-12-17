from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

TABLES_AJOUTEES = (
    "invitation",
    "piece_jointe",
    "participation",
    "evenement_morceau",
    "evenement_info",
    "groupe_photo",
    "tentative_connexion",
    "code_verification",
    "membre_fonction",
)

COLONNES_AJOUTEES = {
    "utilisateur": [
        ("version_session", "INTEGER NOT NULL DEFAULT 0"),
        ("double_auth", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("google_sub", "VARCHAR(255) UNIQUE"),
    ],
    "disponibilite": [
        ("date_fin_repet", "DATE"),
        (
            "id_dispo_type",
            "INTEGER REFERENCES disponibilite(id_dispo) ON DELETE CASCADE",
        ),
    ],
    "evenement": [("date_fin_event", "DATE"), ("heure_arrivee", "TIME")],
}

# Colonnes devenues facultatives.
COLONNES_FACULTATIVES = (("utilisateur", "mdp_hash"),)

ANCIENNES_INFOS = (
    ("logement_event", "Logement"),
    ("repas_event", "Repas"),
    ("transport_event", "Transport"),
    ("contact_event", "Contact sur place"),
    ("remarques_event", "Autres infos"),
)


def mettre_a_jour_schema(engine: Engine) -> None:
    from backend.models import Base

    inspecteur = inspect(engine)
    tables = set(inspecteur.get_table_names())
    colonnes_existantes = {
        table: {c["name"] for c in inspecteur.get_columns(table)}
        for table in COLONNES_AJOUTEES
        if table in tables
    }

    obligatoires = {
        (table, c["name"])
        for table, _ in COLONNES_FACULTATIVES
        if table in tables
        for c in inspecteur.get_columns(table)
        if not c["nullable"]
    }

    for nom in TABLES_AJOUTEES:
        if nom not in tables:
            Base.metadata.tables[nom].create(engine, checkfirst=True)

    with engine.begin() as conn:
        for table, existantes in colonnes_existantes.items():
            for nom, definition in COLONNES_AJOUTEES[table]:
                if nom not in existantes:
                    conn.execute(
                        text(f"ALTER TABLE {table} ADD COLUMN {nom} {definition}")
                    )
        for table, nom in COLONNES_FACULTATIVES:
            if (table, nom) in obligatoires:
                conn.execute(
                    text(f"ALTER TABLE {table} ALTER COLUMN {nom} DROP NOT NULL")
                )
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
                text(
                    "UPDATE utilisateur_groupe SET role = 'admin' WHERE role = 'super_admin'"
                )
            )
