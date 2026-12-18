"""Fixtures communes : les tests de l'API tournent sur une vraie base PostgreSQL.

L'adresse de la base vient de TEST_DATABASE_URL (jamais de DATABASE_URL) et son nom doit
finir par « _test » : les tables sont effacées avant chaque test.
"""

import os
import smtplib
from pathlib import Path
from types import SimpleNamespace

# Avant d'importer l'application : elle refuse de démarrer avec une clé trop courte.
os.environ.setdefault("JWT_SECRET", "cle-de-test-assez-longue-pour-signer-les-jetons")

import backend.database
import backend.main
import pytest
from backend.auth import get_current_user
from backend.config import Settings, get_settings
from backend.database import get_db
from backend.models import Utilisateur, UtilisateurGroupe
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

INIT_SQL = Path(__file__).resolve().parents[2] / "database" / "init.sql"


@pytest.fixture(scope="session")
def moteur_test():
    """Connexion à la base de test, refusée si ce n'est pas une base « _test »."""
    adresse = os.environ.get("TEST_DATABASE_URL")
    if not adresse:
        pytest.exit(
            "TEST_DATABASE_URL n'est pas défini. "
            "Lance les tests avec : docker compose run --rm tests",
            returncode=2,
        )
    if not (make_url(adresse).database or "").endswith("_test"):
        pytest.exit(
            "Le nom de la base de TEST_DATABASE_URL doit finir par « _test » : "
            "les tests effacent toutes ses tables.",
            returncode=2,
        )
    engine = create_engine(adresse)
    yield engine
    engine.dispose()


@pytest.fixture
def engine(moteur_test, monkeypatch):
    """Base propre pour chaque test, recréée avec le vrai schéma (database/init.sql)."""
    with moteur_test.begin() as conn:
        conn.exec_driver_sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
        conn.exec_driver_sql(INIT_SQL.read_text(encoding="utf-8"))
    monkeypatch.setattr(backend.database, "engine", moteur_test)
    return moteur_test


@pytest.fixture
def api(engine, reglages_par_defaut):
    """Client de l'API sur la base de test ; `courant["id"]` est l'utilisateur connecté."""
    courant = {"id": None}

    def override_db():
        with Session(engine) as db:
            yield db

    app = backend.main.app
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id_user=courant["id"]
    )
    with TestClient(app) as client:
        yield SimpleNamespace(client=client, courant=courant)
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def reglages_par_defaut(monkeypatch):
    """Les tests n'utilisent jamais les réglages e-mail et Google de la machine."""
    for nom, champ in Settings.model_fields.items():
        if nom.startswith(("smtp_", "google_")):
            monkeypatch.setattr(get_settings(), nom, champ.default)
    monkeypatch.setattr(get_settings(), "rappels_automatiques", False)


class Boite(list):
    """Liste des e-mails envoyés, avec la classe du faux serveur (`serveur`)."""


@pytest.fixture
def boite(monkeypatch):
    """E-mails « envoyés » : un faux serveur SMTP les garde dans une liste.

    `boite.serveur` est la classe du faux serveur, pour changer son comportement.
    """
    messages = Boite()

    class FauxSMTP:
        # Mettre à False imite un relais local sans chiffrement (Mailpit).
        propose_starttls = True

        def __init__(self, *_args, **_options):
            self.chiffre = False
            self.identifie = False

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def ehlo(self):
            return 250, b"ok"

        def has_extn(self, extension):
            return extension.lower() == "starttls" and self.propose_starttls

        def starttls(self, **_options):
            assert self.propose_starttls
            self.chiffre = True

        def login(self, *_identifiants):
            assert self.chiffre
            self.identifie = True

        def send_message(self, message):
            message.chiffre, message.identifie = self.chiffre, self.identifie
            messages.append(message)

    monkeypatch.setattr(smtplib, "SMTP", FauxSMTP)
    messages.serveur = FauxSMTP
    monkeypatch.setattr(get_settings(), "smtp_host", "smtp.test")
    monkeypatch.setattr(get_settings(), "smtp_user", "sonicband@exemple.fr")
    return messages


@pytest.fixture
def client_reel(engine, api):
    """Client avec la vraie authentification : il faut envoyer un jeton valide."""
    del backend.main.app.dependency_overrides[get_current_user]
    return api.client


@pytest.fixture
def ctx(engine, api):
    with Session(engine) as db:
        users = [
            Utilisateur(
                nom_user=nom, email_user=f"{nom.lower()}@example.test", mdp_hash="h"
            )
            for nom in ("Paul", "Arthur", "Louis")
        ]
        db.add_all(users)
        db.commit()
        ids = {u.nom_user: u.id_user for u in users}

    api.courant["id"] = ids["Paul"]
    groupe = api.client.post("/api/groupes", json={"nom": "Nirvana"}).json()
    with Session(engine) as db:
        for nom in ("Arthur", "Louis"):
            db.add(
                UtilisateurGroupe(
                    id_user=ids[nom], id_grp=groupe["id_grp"], role="membre"
                )
            )
        db.commit()
    return SimpleNamespace(
        client=api.client,
        ids=ids,
        courant=api.courant,
        id_grp=groupe["id_grp"],
        code_grp=groupe["code_grp"],
        groupe=groupe,
        engine=engine,
    )
