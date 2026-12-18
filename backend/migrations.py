import re

from sqlalchemy import bindparam, inspect, text
from sqlalchemy.engine import Connection, Engine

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
    "notification",
    "activite",
)

COLONNES_AJOUTEES = {
    "utilisateur": [
        ("version_session", "INTEGER NOT NULL DEFAULT 0"),
        ("double_auth", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("rappels_email", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("email_verifie", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("calendrier_hash", "VARCHAR(64) UNIQUE"),
        ("google_sub", "VARCHAR(255) UNIQUE"),
        (
            "plateforme_musique",
            "VARCHAR(10) CHECK (plateforme_musique IN ('youtube', 'spotify', 'apple'))",
        ),
    ],
    "disponibilite": [
        ("date_fin_repet", "DATE"),
        (
            "id_dispo_type",
            "INTEGER REFERENCES disponibilite(id_dispo) ON DELETE CASCADE",
        ),
    ],
    "evenement_equipement": [
        ("apporte_par", "INTEGER REFERENCES utilisateur(id_user) ON DELETE SET NULL"),
        ("charge", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ],
    "morceau": [
        ("duree_song", "INTEGER"),
        ("lien_spotify", "VARCHAR(255)"),
        ("lien_apple", "VARCHAR(255)"),
    ],
    "participation": [("commentaire", "VARCHAR(300)")],
    "evenement": [
        ("date_fin_event", "DATE"),
        ("heure_arrivee", "TIME"),
        ("id_serie", "INTEGER"),
        (
            "etat_event",
            "VARCHAR(20) CHECK (etat_event IN ('idee', 'salle_non_reservee', "
            "'salle_reservee', 'planifie', 'en_preparation', 'assure'))",
        ),
        ("duree_visee", "INTEGER"),
    ],
}

# Colonnes devenues facultatives.
COLONNES_FACULTATIVES = (("utilisateur", "mdp_hash"),)

# Valeurs permises d'une colonne, quand la liste a changé depuis sa création. Les lignes
# dont la valeur n'est plus permise sont supprimées (réponses « peut_etre » retirées).
VALEURS_PERMISES = {
    ("participation", "reponse"): ("present", "absent"),
    ("code_verification", "usage"): (
        "reinitialisation",
        "connexion",
        "activation",
        "rappels",
        "verification",
    ),
}

# Liens d'écoute saisis autrefois dans lien_youtube, rangés dans leur colonne.
LIENS_RANGES = (
    ("lien_spotify", r"^https?://([a-z0-9-]+\.)*spotify\.com/"),
    ("lien_apple", r"^https?://music\.apple\.com/"),
)

ANCIENNES_INFOS = (
    ("logement_event", "Logement"),
    ("repas_event", "Repas"),
    ("transport_event", "Transport"),
    ("contact_event", "Contact sur place"),
    ("remarques_event", "Autres infos"),
)


def _imposer_valeurs(conn: Connection, table: str, colonne: str, valeurs) -> None:
    """Remplace la contrainte CHECK d'une colonne si sa liste de valeurs a changé."""
    for contrainte in inspect(conn).get_check_constraints(table):
        definition = contrainte["sqltext"]
        if colonne not in definition:
            continue
        if set(re.findall(r"'([^']*)'", definition)) == set(valeurs):
            continue
        conn.execute(
            text(f"DELETE FROM {table} WHERE {colonne} NOT IN :valeurs").bindparams(
                bindparam("valeurs", expanding=True)
            ),
            {"valeurs": list(valeurs)},
        )
        liste = ", ".join(f"'{v}'" for v in valeurs)
        conn.execute(text(f"ALTER TABLE {table} DROP CONSTRAINT {contrainte['name']}"))
        conn.execute(text(f"ALTER TABLE {table} ADD CHECK ({colonne} IN ({liste}))"))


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
        if "lien_spotify" not in colonnes_existantes.get("morceau", {"lien_spotify"}):
            for colonne, motif in LIENS_RANGES:
                conn.execute(
                    text(
                        f"UPDATE morceau SET {colonne} = lien_youtube, lien_youtube = NULL "
                        "WHERE lien_youtube ~* :motif"
                    ),
                    {"motif": motif},
                )
        if "email_verifie" not in colonnes_existantes.get(
            "utilisateur", {"email_verifie"}
        ):
            # Ces comptes ont déjà prouvé leur adresse : par un code, ou en étant créés
            # avec Google (sans mot de passe). Un Google relié ensuite peut avoir une
            # autre adresse que le compte : il ne prouve rien.
            conn.execute(
                text(
                    "UPDATE utilisateur SET email_verifie = TRUE WHERE double_auth "
                    "OR rappels_email OR (google_sub IS NOT NULL AND mdp_hash IS NULL)"
                )
            )
            # Les invitations déjà rattachées à un compte non vérifié repassent à
            # l'adresse : le vrai destinataire les retrouvera après vérification.
            conn.execute(
                text(
                    "UPDATE invitation SET id_user = NULL WHERE statut = 'en_attente' "
                    "AND id_user IN "
                    "(SELECT id_user FROM utilisateur WHERE NOT email_verifie)"
                )
            )
        for table, nom in COLONNES_FACULTATIVES:
            if (table, nom) in obligatoires:
                conn.execute(
                    text(f"ALTER TABLE {table} ALTER COLUMN {nom} DROP NOT NULL")
                )
        for (table, colonne), valeurs in VALEURS_PERMISES.items():
            if table in tables:
                _imposer_valeurs(conn, table, colonne, valeurs)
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
