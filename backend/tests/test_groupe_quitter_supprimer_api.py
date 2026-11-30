"""Supprimer un groupe et quitter un groupe."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import backend.database
import backend.main
from backend.auth import get_current_user
from backend.config import Settings
from backend.database import get_db
from backend.models import (
    Base,
    Equipement,
    Evenement,
    Groupe,
    GroupeEvenement,
    Invitation,
    Morceau,
    Participation,
    Repertoire,
    Utilisateur,
    UtilisateurGroupe,
)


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


def _membres(ctx):
    data = ctx.client.get(f"/api/groupes/{ctx.id_grp}/membres").json()
    return {m["nom_user"]: m["role"] for m in data["membres"]}


def _compter(ctx, modele):
    with Session(ctx.engine) as db:
        return db.scalar(select(func.count()).select_from(modele))


def _en(ctx, nom):
    ctx.courant["id"] = ctx.ids[nom]


def _demain():
    return (date.today() + timedelta(days=1)).isoformat()


# --- Quitter ------------------------------------------------------------------


def test_un_membre_peut_quitter_le_groupe(ctx):
    _en(ctx, "Arthur")
    r = ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter")
    assert r.status_code == 204
    # Il ne voit plus le groupe…
    assert ctx.client.get("/api/groupes").json() == []
    assert ctx.client.get(f"/api/groupes/{ctx.id_grp}").status_code == 404
    # … et le groupe ne le compte plus.
    _en(ctx, "Paul")
    assert "Arthur" not in _membres(ctx)
    assert ctx.client.get(f"/api/groupes/{ctx.id_grp}").json()["nb_membres"] == 2


def test_le_seul_admin_ne_peut_pas_quitter(ctx):
    r = ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter")
    assert r.status_code == 409
    assert "seul admin" in r.json()["detail"]
    assert _membres(ctx)["Paul"] == "admin"


def test_un_admin_peut_quitter_s_il_reste_un_autre_admin(ctx):
    ctx.client.patch(f"/api/groupes/{ctx.id_grp}/membres/{ctx.ids['Arthur']}", json={"role": "admin"})
    assert ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter").status_code == 204

    _en(ctx, "Arthur")
    assert _membres(ctx) == {"Arthur": "admin", "Louis": "membre"}
    # Arthur est maintenant le dernier admin : il ne peut plus partir.
    assert ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter").status_code == 409


def test_quitter_un_groupe_dont_on_ne_fait_pas_partie(ctx):
    _en(ctx, "Arthur")
    ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter")
    assert ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter").status_code == 404


def test_quitter_retire_les_reponses_aux_evenements(ctx):
    ev = ctx.client.post(
        f"/api/groupes/{ctx.id_grp}/evenements",
        json={"type": "repetition", "date_debut": _demain(), "heure_debut": "19:00", "heure_fin": "22:00"},
    ).json()
    _en(ctx, "Arthur")
    ctx.client.put(
        f"/api/groupes/{ctx.id_grp}/evenements/{ev['id_event']}/participation",
        json={"reponse": "present"},
    )
    assert _compter(ctx, Participation) == 1
    ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter")
    assert _compter(ctx, Participation) == 0


def test_se_retirer_soi_meme_passe_par_quitter(ctx):
    r = ctx.client.delete(f"/api/groupes/{ctx.id_grp}/membres/{ctx.ids['Paul']}")
    assert r.status_code == 403


# --- Supprimer ----------------------------------------------------------------


def test_un_membre_ne_peut_pas_supprimer_le_groupe(ctx):
    _en(ctx, "Arthur")
    assert ctx.client.delete(f"/api/groupes/{ctx.id_grp}").status_code == 403
    assert _compter(ctx, Groupe) == 1


def test_un_non_membre_ne_peut_pas_supprimer_le_groupe(ctx):
    with Session(ctx.engine) as db:
        intrus = Utilisateur(nom_user="Intrus", email_user="intrus@example.test", mdp_hash="h")
        db.add(intrus)
        db.commit()
        ctx.courant["id"] = intrus.id_user
    assert ctx.client.delete(f"/api/groupes/{ctx.id_grp}").status_code == 404


def test_un_admin_supprime_le_groupe_et_tout_son_contenu(ctx):
    base = f"/api/groupes/{ctx.id_grp}"
    rep = ctx.client.post(f"{base}/repertoires", json={"nom_rep": "Rock"}).json()
    ctx.client.post(f"{base}/repertoires/{rep['id_rep']}/morceaux", json={"titre_song": "Lithium"})
    ctx.client.post(f"{base}/equipements", json={"nom_equipement": "Table de mixage"})
    ctx.client.post(f"{base}/invitations", json={"email": "kurt@example.com"})
    ev = ctx.client.post(
        f"{base}/evenements",
        json={"type": "concert", "date_debut": _demain(), "toute_journee": True, "lieu": "La Cave"},
    ).json()
    ctx.client.put(f"{base}/evenements/{ev['id_event']}/participation", json={"reponse": "present"})

    # Un deuxième groupe ne doit pas être touché.
    autre = ctx.client.post("/api/groupes", json={"nom": "Oasis"}).json()
    ctx.client.post(
        f"/api/groupes/{autre['id_grp']}/evenements",
        json={"type": "repetition", "date_debut": _demain(), "toute_journee": True},
    )

    # Un autre admin peut aussi supprimer.
    ctx.client.patch(f"{base}/membres/{ctx.ids['Arthur']}", json={"role": "admin"})
    _en(ctx, "Arthur")
    assert ctx.client.delete(base).status_code == 204
    assert ctx.client.get(base).status_code == 404
    assert ctx.client.get("/api/groupes").json() == []

    _en(ctx, "Paul")
    assert [g["nom_grp"] for g in ctx.client.get("/api/groupes").json()] == ["Oasis"]
    assert _compter(ctx, Groupe) == 1
    assert _compter(ctx, UtilisateurGroupe) == 1
    assert _compter(ctx, Repertoire) == 0
    assert _compter(ctx, Morceau) == 0
    assert _compter(ctx, Equipement) == 0
    assert _compter(ctx, Invitation) == 0
    assert _compter(ctx, Participation) == 0
    assert _compter(ctx, Evenement) == 1
    assert _compter(ctx, GroupeEvenement) == 1
