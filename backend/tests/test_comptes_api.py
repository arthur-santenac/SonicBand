"""Changer son mot de passe et supprimer son compte, avec la vraie authentification."""

import pytest
from aide import MOT_DE_PASSE, entetes, id_evenement, id_groupe, inscrire
from backend.config import LONGUEUR_MIN_SECRET, Settings, verifier_secret
from backend.models import (
    Equipement,
    Evenement,
    EvenementEquipement,
    Groupe,
    GroupeEvenement,
    Participation,
    Utilisateur,
    UtilisateurGroupe,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session


@pytest.fixture
def nouveau_compte(client_reel, boite):
    """Inscrit quelqu'un par l'API et renvoie les en-têtes de sa session."""

    def creer(nom):
        email = f"{nom.lower()}@sonicband.fr"
        return entetes(inscrire(client_reel, boite, nom, email).json())

    return creer


def test_changer_son_mot_de_passe_ferme_les_autres_sessions(
    client_reel, nouveau_compte
):
    autre_session = nouveau_compte("Paul")
    r = client_reel.post(
        "/api/auth/login",
        json={"email": "paul@sonicband.fr", "mot_de_passe": MOT_DE_PASSE},
    )
    session = {"Authorization": f"Bearer {r.json()['access_token']}"}
    url = "/api/auth/mot-de-passe"
    nouveau = {"actuel": MOT_DE_PASSE, "nouveau": "nouveau-mot-de-passe"}

    mauvais = {**nouveau, "actuel": "mauvais"}
    assert client_reel.put(url, json=mauvais, headers=session).status_code == 400
    court = {**nouveau, "nouveau": "court"}
    assert client_reel.put(url, json=court, headers=session).status_code == 422
    r = client_reel.put(url, json=nouveau, headers=session)
    assert r.status_code == 200
    gardee = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client_reel.get("/api/auth/me", headers=gardee).status_code == 200
    for fermee in (session, autre_session):
        assert client_reel.get("/api/auth/me", headers=fermee).status_code == 401
    r = client_reel.post(
        "/api/auth/login",
        json={"email": "paul@sonicband.fr", "mot_de_passe": "nouveau-mot-de-passe"},
    )
    assert r.status_code == 200
    assert client_reel.put(url, json=nouveau).status_code == 401


def test_les_essais_de_mot_de_passe_sont_limites(client_reel, nouveau_compte):
    session = nouveau_compte("Paul")
    mauvais = {"actuel": "mauvais", "nouveau": "nouveau-mot-de-passe"}
    for _ in range(5):
        r = client_reel.put("/api/auth/mot-de-passe", json=mauvais, headers=session)
        assert r.status_code == 400
    r = client_reel.put(
        "/api/auth/mot-de-passe",
        json={"actuel": MOT_DE_PASSE, "nouveau": "nouveau-mot-de-passe"},
        headers=session,
    )
    assert r.status_code == 429


def _supprimer(client, session, mot_de_passe=MOT_DE_PASSE):
    return client.post(
        "/api/auth/compte/supprimer",
        json={"mot_de_passe": mot_de_passe},
        headers=session,
    )


def test_supprimer_son_compte(client_reel, engine, nouveau_compte):
    paul, arthur = nouveau_compte("Paul"), nouveau_compte("Arthur")
    seul = client_reel.post("/api/groupes", json={"nom": "Solo"}, headers=paul).json()
    partage = client_reel.post(
        "/api/groupes", json={"nom": "Duo"}, headers=arthur
    ).json()
    with Session(engine) as db:
        id_paul = db.scalar(
            select(Utilisateur.id_user).where(Utilisateur.nom_user == "Paul")
        )
        db.add(
            UtilisateurGroupe(
                id_user=id_paul,
                id_grp=id_groupe(engine, partage["code_grp"]),
                role="membre",
            )
        )
        db.commit()
    duo = f"/api/groupes/{partage['code_grp']}"
    ev = client_reel.post(
        f"{duo}/evenements",
        json={"type": "concert", "date_debut": "2090-01-05", "toute_journee": True},
        headers=arthur,
    ).json()
    client_reel.put(
        f"{duo}/evenements/{ev['code_event']}/participation",
        json={"reponse": "present"},
        headers=paul,
    )
    ampli = client_reel.post(
        "/api/equipements/personnels", json={"nom_equipement": "Ampli"}, headers=paul
    ).json()
    # Évènement du groupe Solo partagé avec Duo : le matériel de Paul n'y reste pas.
    solo = f"/api/groupes/{seul['code_grp']}"
    ev_solo = client_reel.post(
        f"{solo}/evenements",
        json={"type": "concert", "date_debut": "2090-01-06", "toute_journee": True},
        headers=paul,
    ).json()
    client_reel.post(
        f"{solo}/evenements/{ev_solo['code_event']}/materiel",
        json={"id_equipement": ampli["id_equipement"]},
        headers=paul,
    )
    with Session(engine) as db:
        db.add(
            GroupeEvenement(
                id_grp=id_groupe(engine, partage["code_grp"]),
                id_event=id_evenement(engine, ev_solo["code_event"]),
            )
        )
        db.commit()

    id_seul = id_groupe(engine, seul["code_grp"])
    id_ev, id_ev_solo = (id_evenement(engine, e["code_event"]) for e in (ev, ev_solo))
    assert _supprimer(client_reel, paul, "mauvais").status_code == 400
    assert _supprimer(client_reel, paul).status_code == 204
    assert client_reel.get("/api/auth/me", headers=paul).status_code == 401
    with Session(engine) as db:
        assert db.get(Utilisateur, id_paul) is None
        assert db.get(Groupe, id_seul) is None
        assert id_groupe(engine, partage["code_grp"]) is not None
        assert db.get(Evenement, id_ev) is not None
        assert db.get(Evenement, id_ev_solo) is not None
        assert db.scalar(select(func.count()).select_from(EvenementEquipement)) == 0
        assert db.scalar(select(func.count()).select_from(Participation)) == 0
        assert db.get(Equipement, ampli["id_equipement"]) is None


def test_le_seul_admin_d_un_groupe_avec_des_membres_ne_peut_pas_partir(
    client_reel, engine, nouveau_compte
):
    paul, arthur = nouveau_compte("Paul"), nouveau_compte("Arthur")
    groupe = client_reel.post("/api/groupes", json={"nom": "Duo"}, headers=paul).json()
    with Session(engine) as db:
        id_arthur = db.scalar(
            select(Utilisateur.id_user).where(Utilisateur.nom_user == "Arthur")
        )
        db.add(
            UtilisateurGroupe(
                id_user=id_arthur,
                id_grp=id_groupe(engine, groupe["code_grp"]),
                role="membre",
            )
        )
        db.commit()
    r = _supprimer(client_reel, paul)
    assert r.status_code == 409
    assert "« Duo »" in r.json()["detail"]
    assert client_reel.get("/api/auth/me", headers=paul).status_code == 200

    client_reel.patch(
        f"/api/groupes/{groupe['code_grp']}/membres/{id_arthur}",
        json={"role": "admin"},
        headers=paul,
    )
    assert _supprimer(client_reel, paul).status_code == 204
    groupes = client_reel.get("/api/groupes", headers=arthur).json()
    assert [g["nb_membres"] for g in groupes] == [1]


def test_changer_son_mot_de_passe_coupe_le_lien_du_calendrier(
    client_reel, nouveau_compte
):
    session = nouveau_compte("Paul")
    lien = client_reel.post("/api/auth/calendrier", headers=session).json()["chemin"]
    assert client_reel.get(lien).status_code == 200
    r = client_reel.put(
        "/api/auth/mot-de-passe",
        json={"actuel": MOT_DE_PASSE, "nouveau": "nouveau-mot-de-passe"},
        headers=session,
    )
    assert r.status_code == 200
    assert r.json()["utilisateur"]["calendrier_lie"] is False
    assert client_reel.get(lien).status_code == 404


def test_l_api_refuse_une_cle_trop_courte():
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        verifier_secret(Settings(jwt_secret="trop-courte"))
    verifier_secret(Settings(jwt_secret="x" * LONGUEUR_MIN_SECRET))
