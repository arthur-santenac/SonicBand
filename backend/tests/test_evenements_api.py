"""Évènements : création par les admins, aperçu des évènements à venir et réponses."""

from datetime import date, timedelta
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
from backend.models import Base, Evenement, GroupeEvenement, Utilisateur, UtilisateurGroupe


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


def _en(ctx, nom):
    ctx.courant["id"] = ctx.ids[nom]


def _jour(n):
    return (date.today() + timedelta(days=n)).isoformat()


def _creer(ctx, **data):
    corps = {"type": "repetition", "date_debut": _jour(1), "heure_debut": "19:00", "heure_fin": "22:00"}
    corps.update(data)
    return ctx.client.post(f"/api/groupes/{ctx.id_grp}/evenements", json=corps)


def _liste(ctx):
    return ctx.client.get(f"/api/groupes/{ctx.id_grp}/evenements").json()


def test_un_admin_fixe_une_repetition(ctx):
    r = _creer(ctx, lieu="  Studio Nord ")
    assert r.status_code == 201
    ev = r.json()
    assert ev["type"] == "repetition"
    assert ev["titre"] == "Répétition à Studio Nord"
    assert ev["lieu"] == "Studio Nord"
    assert ev["date_debut"] == ev["date_fin"] == _jour(1)
    assert (ev["heure_debut"], ev["heure_fin"]) == ("19:00", "22:00")
    assert ev["toute_journee"] is False
    assert ev["presents"] == ev["absents"] == []
    assert [m["nom_user"] for m in ev["sans_reponse"]] == ["Arthur", "Louis", "Paul"]
    assert ev["ma_reponse"] is None


def test_concert_toute_la_journee_sur_plusieurs_jours(ctx):
    ev = _creer(
        ctx, type="concert", date_debut=_jour(2), date_fin=_jour(3), toute_journee=True, lieu="La Cave"
    ).json()
    assert ev["titre"] == "Concert à La Cave"
    assert (ev["date_debut"], ev["date_fin"]) == (_jour(2), _jour(3))
    assert ev["toute_journee"] is True
    assert (ev["heure_debut"], ev["heure_fin"]) == ("00:00", "23:59")


def test_sur_plusieurs_jours_l_heure_de_fin_peut_etre_avant_le_debut(ctx):
    r = _creer(ctx, date_debut=_jour(1), date_fin=_jour(2), heure_debut="20:00", heure_fin="02:00")
    assert r.status_code == 201


def test_un_membre_ne_peut_pas_creer_d_evenement(ctx):
    _en(ctx, "Arthur")
    r = _creer(ctx)
    assert r.status_code == 403
    _en(ctx, "Paul")
    assert _liste(ctx) == []


def test_un_admin_nomme_peut_creer_un_evenement(ctx):
    ctx.client.patch(f"/api/groupes/{ctx.id_grp}/membres/{ctx.ids['Arthur']}", json={"role": "admin"})
    _en(ctx, "Arthur")
    assert _creer(ctx).status_code == 201


@pytest.mark.parametrize(
    "donnees",
    [
        {"type": "fete"},
        {"heure_debut": "22:00", "heure_fin": "19:00"},
        {"heure_debut": None},
        {"date_debut": _jour(3), "date_fin": _jour(2)},
        {"date_debut": _jour(-2)},
        {"lieu": "x" * 256},
    ],
)
def test_donnees_invalides_refusees(ctx, donnees):
    assert _creer(ctx, **donnees).status_code == 422


def test_l_apercu_ne_montre_que_les_evenements_a_venir_dans_l_ordre(ctx):
    _creer(ctx, date_debut=_jour(5), lieu="B")
    _creer(ctx, date_debut=_jour(0), lieu="A")
    with Session(ctx.engine) as db:
        passe = Evenement(titre_event="Vieux concert", type="concert", date_event=date.today() - timedelta(days=3))
        db.add(passe)
        db.flush()
        db.add(GroupeEvenement(id_grp=ctx.id_grp, id_event=passe.id_event))
        db.commit()
    assert [e["lieu"] for e in _liste(ctx)] == ["A", "B"]
    tous = ctx.client.get(f"/api/groupes/{ctx.id_grp}/evenements", params={"tous": True}).json()
    assert len(tous) == 3

    groupe = ctx.client.get(f"/api/groupes/{ctx.id_grp}").json()
    assert groupe["prochain_evenement"]["date_debut"] == _jour(0)
    assert groupe["prochain_evenement"]["type"] == "repetition"


def test_les_evenements_sont_reserves_aux_membres_du_groupe(ctx):
    ev = _creer(ctx).json()
    autre = ctx.client.post("/api/groupes", json={"nom": "Oasis"}).json()
    _en(ctx, "Arthur")
    assert ctx.client.get(f"/api/groupes/{autre['id_grp']}/evenements").status_code == 404
    # Un évènement ne peut pas être lu à travers un autre groupe.
    _en(ctx, "Paul")
    r = ctx.client.put(
        f"/api/groupes/{autre['id_grp']}/evenements/{ev['id_event']}/participation",
        json={"reponse": "present"},
    )
    assert r.status_code == 404


def test_repondre_je_viens_puis_je_ne_peux_pas(ctx):
    ev = _creer(ctx).json()
    url = f"/api/groupes/{ctx.id_grp}/evenements/{ev['id_event']}/participation"
    _en(ctx, "Arthur")
    r = ctx.client.put(url, json={"reponse": "present"})
    assert r.status_code == 200
    assert r.json()["ma_reponse"] == "present"
    assert [m["nom_user"] for m in r.json()["presents"]] == ["Arthur"]

    # Recliquer sur le même bouton garde la réponse.
    assert ctx.client.put(url, json={"reponse": "present"}).json()["ma_reponse"] == "present"

    r = ctx.client.put(url, json={"reponse": "absent"})
    assert r.json()["presents"] == []
    assert [m["nom_user"] for m in r.json()["absents"]] == ["Arthur"]

    _en(ctx, "Louis")
    ctx.client.put(url, json={"reponse": "present"})
    ev = _liste(ctx)[0]
    assert ev["ma_reponse"] == "present"
    assert [m["nom_user"] for m in ev["presents"]] == ["Louis"]
    assert [m["nom_user"] for m in ev["absents"]] == ["Arthur"]
    assert [m["nom_user"] for m in ev["sans_reponse"]] == ["Paul"]

    assert ctx.client.put(url, json={"reponse": "peut-etre"}).status_code == 422


def test_un_membre_retire_ne_compte_plus(ctx):
    ev = _creer(ctx).json()
    _en(ctx, "Louis")
    ctx.client.put(
        f"/api/groupes/{ctx.id_grp}/evenements/{ev['id_event']}/participation",
        json={"reponse": "absent"},
    )
    _en(ctx, "Paul")
    ctx.client.delete(f"/api/groupes/{ctx.id_grp}/membres/{ctx.ids['Louis']}")
    ev = _liste(ctx)[0]
    assert ev["absents"] == []
    assert len(ev["sans_reponse"]) == 2


def test_seul_un_admin_supprime_un_evenement(ctx):
    ev = _creer(ctx).json()
    url = f"/api/groupes/{ctx.id_grp}/evenements/{ev['id_event']}"
    ctx.client.put(f"{url}/participation", json={"reponse": "present"})
    _en(ctx, "Arthur")
    assert ctx.client.delete(url).status_code == 403
    _en(ctx, "Paul")
    assert ctx.client.delete(url).status_code == 204
    assert _liste(ctx) == []
    assert ctx.client.delete(url).status_code == 404


def test_migration_ajoute_participation_et_date_fin(ctx):
    from sqlalchemy import inspect, text

    from backend.migrations import mettre_a_jour_schema

    with ctx.engine.begin() as conn:
        conn.execute(text("DROP TABLE participation"))
        conn.execute(text("ALTER TABLE evenement DROP COLUMN date_fin_event"))
    mettre_a_jour_schema(ctx.engine)
    inspecteur = inspect(ctx.engine)
    assert "participation" in inspecteur.get_table_names()
    assert "date_fin_event" in {c["name"] for c in inspecteur.get_columns("evenement")}
    assert _creer(ctx, date_fin=_jour(2)).status_code == 201
