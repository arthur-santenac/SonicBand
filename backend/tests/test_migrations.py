"""Une base créée avec un ancien schéma doit devenir identique à une base neuve."""

import re
from pathlib import Path

from backend.migrations import mettre_a_jour_schema
from backend.tests.conftest import INIT_SQL
from sqlalchemy import text

ANCIEN_SCHEMA = Path(__file__).parent / "schemas" / "decembre_2026.sql"

DONNEES = """
INSERT INTO utilisateur (nom_user, email_user, mdp_hash) VALUES
    ('Paul', 'paul@example.test', 'h'), ('Arthur', 'arthur@example.test', 'h');
INSERT INTO groupe (nom_grp) VALUES ('Nirvana');
INSERT INTO utilisateur_groupe (id_user, id_grp, role) VALUES (1, 1, 'admin'), (2, 1, 'membre');
INSERT INTO evenement (titre_event, type, date_event) VALUES ('Concert', 'concert', '2030-01-05');
INSERT INTO groupe_evenement VALUES (1, 1);
INSERT INTO participation (id_user, id_event, reponse) VALUES (1, 1, 'present'), (2, 1, 'absent');
INSERT INTO equipement (nom_equipement) VALUES ('Ampli');
INSERT INTO evenement_equipement VALUES (1, 1);
INSERT INTO morceau (titre_song) VALUES ('Lithium');
INSERT INTO evenement_morceau VALUES (1, 1, 1);
"""

# Les mêmes données dans une base neuve, où groupes et évènements ont un code public.
DONNEES_NEUVES = (
    DONNEES.replace(
        "INSERT INTO groupe (nom_grp) VALUES ('Nirvana')",
        "INSERT INTO groupe (code_grp, nom_grp) VALUES ('Nirvana123', 'Nirvana')",
    )
    .replace(
        "INSERT INTO evenement (titre_event,",
        "INSERT INTO evenement (code_event, titre_event,",
    )
    .replace("VALUES ('Concert',", "VALUES ('Concert123', 'Concert',")
)


def recreer(engine, sql: str) -> None:
    with engine.begin() as conn:
        conn.exec_driver_sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
        conn.exec_driver_sql(sql)


def structure(engine) -> dict[str, set]:
    """Colonnes, contraintes et index, sans leur ordre ni le nom des contraintes."""
    requetes = {
        "colonnes": "SELECT table_name, column_name, data_type, character_maximum_length,"
        " is_nullable, replace(column_default, 'CURRENT_TIMESTAMP', 'now()')"
        " FROM information_schema.columns"
        " WHERE table_schema = 'public'",
        "contraintes": "SELECT conrelid::regclass::text, pg_get_constraintdef(oid)"
        " FROM pg_constraint WHERE connamespace = 'public'::regnamespace",
        "index": "SELECT tablename, regexp_replace(indexdef, 'INDEX \\S+ ON', 'INDEX ON')"
        " FROM pg_indexes WHERE schemaname = 'public'",
    }
    with engine.connect() as conn:
        return {
            nom: {tuple(r) for r in conn.execute(text(sql))}
            for nom, sql in requetes.items()
        }


def contenu(engine) -> dict[str, list]:
    tables = ("utilisateur", "utilisateur_groupe", "evenement", "participation")
    with engine.connect() as conn:
        return {
            t: [dict(r._mapping) for r in conn.execute(text(f"SELECT * FROM {t}"))]
            for t in (*tables, "evenement_equipement", "evenement_morceau", "morceau")
        }


def test_ancien_schema_mis_a_jour_comme_une_base_neuve(engine):
    recreer(engine, INIT_SQL.read_text(encoding="utf-8"))
    neuve = structure(engine)

    recreer(engine, ANCIEN_SCHEMA.read_text(encoding="utf-8") + DONNEES)
    avant = contenu(engine)
    mettre_a_jour_schema(engine)
    migree = structure(engine)
    for nom in neuve:
        assert migree[nom] == neuve[nom], nom

    apres = contenu(engine)
    for table, lignes in avant.items():
        assert len(apres[table]) == len(lignes)
        for ancienne, nouvelle in zip(lignes, apres[table], strict=True):
            assert ancienne.items() <= nouvelle.items()

    mettre_a_jour_schema(engine)
    assert structure(engine) == migree
    assert contenu(engine) == apres


def test_base_neuve_inchangee_par_la_mise_a_jour(engine):
    neuve = structure(engine)
    mettre_a_jour_schema(engine)
    assert structure(engine) == neuve


def test_les_anciens_liens_spotify_et_apple_sont_ranges(engine):
    recreer(engine, ANCIEN_SCHEMA.read_text(encoding="utf-8"))
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO morceau (titre_song, lien_youtube) VALUES "
                "('A', 'https://youtu.be/a'), ('B', 'https://open.spotify.com/track/b'), "
                "('C', 'https://music.apple.com/fr/album/c'), "
                "('D', 'https://www.deezer.com/track/d'), "
                "('E', 'https://exemple.fr/?spotify.com/')"
            )
        )
    mettre_a_jour_schema(engine)
    mettre_a_jour_schema(engine)
    with engine.connect() as conn:
        liens = conn.execute(
            text(
                "SELECT titre_song, lien_youtube, lien_spotify, lien_apple FROM morceau "
                "ORDER BY titre_song"
            )
        ).all()
    assert [tuple(ligne) for ligne in liens] == [
        ("A", "https://youtu.be/a", None, None),
        ("B", None, "https://open.spotify.com/track/b", None),
        ("C", None, None, "https://music.apple.com/fr/album/c"),
        ("D", "https://www.deezer.com/track/d", None, None),
        ("E", "https://exemple.fr/?spotify.com/", None, None),
    ]


def test_les_reponses_peut_etre_sont_retirees(engine):
    neuve = structure(engine)
    with engine.begin() as conn:
        conn.exec_driver_sql(DONNEES_NEUVES)
        conn.exec_driver_sql(
            "ALTER TABLE participation DROP CONSTRAINT participation_reponse_check;"
            "ALTER TABLE participation ADD CHECK"
            " (reponse IN ('present', 'peut_etre', 'absent'));"
            "UPDATE participation SET reponse = 'peut_etre', commentaire = 'Je finis tard'"
            " WHERE id_user = 2"
        )
    mettre_a_jour_schema(engine)
    mettre_a_jour_schema(engine)
    assert structure(engine) == neuve
    with engine.connect() as conn:
        reponses = conn.execute(
            text("SELECT id_user, reponse FROM participation")
        ).all()
    assert [tuple(r) for r in reponses] == [(1, "present")]


def test_groupes_et_evenements_recoivent_un_code_public(engine):
    recreer(engine, ANCIEN_SCHEMA.read_text(encoding="utf-8") + DONNEES)
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO groupe (nom_grp, url_photo) VALUES "
            "('Queen', '/api/groupes/2/photo?v=1734'), "
            "('Muse', NULL), ('Blur', '/api/groupes/4/photo');"
            "INSERT INTO evenement (titre_event) VALUES ('Répétition')"
        )
    mettre_a_jour_schema(engine)

    requete = "SELECT nom_grp, code_grp, url_photo FROM groupe ORDER BY id_grp"
    with engine.connect() as conn:
        groupes = conn.execute(text(requete)).all()
        evenements = conn.scalars(text("SELECT code_event FROM evenement")).all()
    codes = [g.code_grp for g in groupes]
    for liste in (codes, evenements):
        assert all(re.fullmatch(r"[A-Za-z0-9]{10}", code) for code in liste)
        assert len(set(liste)) == len(liste)
    _, queen, muse, blur = groupes
    assert queen.url_photo == f"/api/groupes/{queen.code_grp}/photo?v=1734"
    assert muse.url_photo is None
    assert blur.url_photo == f"/api/groupes/{blur.code_grp}/photo"

    mettre_a_jour_schema(engine)
    with engine.connect() as conn:
        assert conn.execute(text(requete)).all() == groupes
