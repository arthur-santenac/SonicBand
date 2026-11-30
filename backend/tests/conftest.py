"""Fixture partagée des tests d'API : une base SQLite en mémoire et trois musiciens.

`ctx` crée Paul, Arthur et Louis, puis le groupe « Nirvana » dont Paul est admin
(Arthur et Louis y sont membres). `ctx.courant["id"]` choisit l'utilisateur connecté.
"""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import backend.database
import backend.main
from backend.auth import get_current_user
from backend.config import Settings
from backend.database import get_db
from backend.models import Base, Utilisateur, UtilisateurGroupe


@pytest.fixture
def ctx(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        users = [
            Utilisateur(nom_user=nom, email_user=f"{nom.lower()}@example.test", mdp_hash="h")
            for nom in ("Paul", "Arthur", "Louis")
        ]
        db.add_all(users)
        db.commit()
        ids = {u.nom_user: u.id_user for u in users}

    courant = {"id": ids["Paul"]}

    def override_db():
        with Session(engine) as db:
            yield db

    monkeypatch.setattr(backend.database, "engine", engine)
    monkeypatch.setattr(backend.main, "get_settings", lambda: Settings(database_url="sqlite://"))
    backend.main.app.dependency_overrides[get_db] = override_db
    backend.main.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id_user=courant["id"]
    )
    with TestClient(backend.main.app) as client:
        groupe = client.post("/api/groupes", json={"nom": "Nirvana"}).json()
        with Session(engine) as db:
            for nom in ("Arthur", "Louis"):
                db.add(UtilisateurGroupe(id_user=ids[nom], id_grp=groupe["id_grp"], role="membre"))
            db.commit()
        yield SimpleNamespace(
            client=client, ids=ids, courant=courant, id_grp=groupe["id_grp"], groupe=groupe,
            engine=engine,
        )
    backend.main.app.dependency_overrides.clear()
    engine.dispose()
