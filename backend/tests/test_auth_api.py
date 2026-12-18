"""Connexion et compte, avec la vraie authentification."""

import re
from datetime import timedelta

import pytest
from backend import courriel
from backend.auth import utilisateur_du_jeton
from backend.codes import DELAI_ENTRE_ENVOIS, NB_MAX_ESSAIS_CODE
from backend.models import CodeVerification, TentativeConnexion, Utilisateur
from backend.tentatives import DUREE_BLOCAGE, NB_MAX_ESSAIS
from sqlalchemy import func, update
from sqlalchemy.orm import Session

MOT_DE_PASSE = "motdepasse-de-test"


@pytest.fixture
def paul(client_reel):
    """Compte de Paul, créé par l'API ; renvoie la session ouverte."""
    r = client_reel.post(
        "/api/auth/register",
        json={
            "nom": "Paul",
            "email": "paul@example.com",
            "mot_de_passe": MOT_DE_PASSE,
        },
    )
    return r.json()


def connexion(client, mot_de_passe, email="paul@example.com"):
    return client.post(
        "/api/auth/login", json={"email": email, "mot_de_passe": mot_de_passe}
    )


@pytest.mark.parametrize("email", ["paul@example.com", "inconnu@example.com"])
def test_bloque_apres_cinq_echecs(client_reel, paul, email):
    for _ in range(NB_MAX_ESSAIS):
        r = connexion(client_reel, "mauvais", email)
        assert (r.status_code, r.json()["detail"]) == (
            401,
            "E-mail ou mot de passe incorrect.",
        )
    r = connexion(client_reel, MOT_DE_PASSE, email.upper())
    assert r.status_code == 429
    assert r.json()["detail"] == "Trop d'essais de connexion. Réessaie dans 60 min."
    # Les autres comptes ne sont pas touchés.
    assert connexion(client_reel, "mauvais", "autre@example.com").status_code == 401


def test_debloque_apres_une_heure(client_reel, paul, engine):
    for _ in range(NB_MAX_ESSAIS):
        connexion(client_reel, "mauvais")
    assert connexion(client_reel, MOT_DE_PASSE).status_code == 429
    with Session(engine) as db:
        db.execute(
            update(TentativeConnexion).values(
                dernier_essai=TentativeConnexion.dernier_essai
                - DUREE_BLOCAGE
                - timedelta(seconds=1)
            )
        )
        db.commit()
    assert connexion(client_reel, MOT_DE_PASSE).status_code == 200


def test_une_connexion_reussie_remet_le_compteur_a_zero(client_reel, paul):
    for _ in range(2):
        for _ in range(NB_MAX_ESSAIS - 1):
            assert connexion(client_reel, "mauvais").status_code == 401
        assert connexion(client_reel, MOT_DE_PASSE).status_code == 200


def code_recu(boite) -> str:
    """Code à 6 chiffres du dernier e-mail envoyé."""
    return re.search(r"\b\d{6}\b", boite[-1].get_content()).group()


def reinitialiser(client, code, nouveau="nouveau-mot-de-passe"):
    return client.post(
        "/api/auth/mot-de-passe/reinitialiser",
        json={"email": ADRESSE, "code": code, "mot_de_passe": nouveau},
    )


ADRESSE = "paul@sonicband.fr"


@pytest.fixture
def paul_joignable(client_reel, paul, engine):
    """Paul avec une adresse à laquelle on peut écrire."""
    with Session(engine) as db:
        db.execute(update(Utilisateur).values(email_user=ADRESSE))
        db.commit()
    return paul


def test_mot_de_passe_oublie(client_reel, paul_joignable, boite):
    ancien = {"Authorization": f"Bearer {paul_joignable['access_token']}"}
    lien = client_reel.post("/api/auth/calendrier", headers=ancien).json()["chemin"]
    for _ in range(NB_MAX_ESSAIS):
        connexion(client_reel, "mauvais", ADRESSE)
    r = client_reel.post("/api/auth/mot-de-passe/oubli", json={"email": ADRESSE})
    assert r.status_code == 204
    assert boite[-1]["To"] == ADRESSE
    code = code_recu(boite)

    assert reinitialiser(client_reel, code).status_code == 204
    # Le compte est débloqué, l'ancien mot de passe et les anciennes sessions sont refusés.
    assert connexion(client_reel, MOT_DE_PASSE, ADRESSE).status_code == 401
    assert connexion(client_reel, "nouveau-mot-de-passe", ADRESSE).status_code == 200
    assert client_reel.get("/api/auth/me", headers=ancien).status_code == 401
    assert client_reel.get(lien).status_code == 404
    # Un code ne sert qu'une fois.
    assert reinitialiser(client_reel, code, "encore-un-autre").status_code == 400


def test_oubli_ne_revele_pas_les_comptes(client_reel, paul_joignable, boite):
    reponses = [
        client_reel.post("/api/auth/mot-de-passe/oubli", json={"email": e})
        for e in (ADRESSE, "inconnu@sonicband.fr")
    ]
    assert [r.status_code for r in reponses] == [204, 204]
    assert reponses[0].content == reponses[1].content
    assert len(boite) == 1


def test_code_refuse_apres_cinq_essais_ou_dix_minutes(
    client_reel, paul_joignable, boite, engine
):
    client_reel.post("/api/auth/mot-de-passe/oubli", json={"email": ADRESSE})
    code = code_recu(boite)
    faux = "000000" if code != "000000" else "111111"
    for _ in range(NB_MAX_ESSAIS_CODE):
        assert reinitialiser(client_reel, faux).status_code == 400
    assert reinitialiser(client_reel, code).status_code == 400

    with Session(engine) as db:
        db.execute(update(CodeVerification).values(nb_essais=0, expire_le=func.now()))
        db.commit()
    assert reinitialiser(client_reel, code).status_code == 400


def test_un_seul_envoi_par_minute(client_reel, paul_joignable, boite):
    for _ in range(3):
        client_reel.post("/api/auth/mot-de-passe/oubli", json={"email": ADRESSE})
    assert len(boite) == 1


def test_sans_serveur_smtp(client_reel, paul):
    r = client_reel.post("/api/auth/mot-de-passe/oubli", json={"email": ADRESSE})
    assert r.status_code == 503
    assert courriel.envoyer(ADRESSE, "x", "x") is False


def test_jamais_d_envoi_aux_comptes_de_demo(boite):
    for adresse in ("brian.may@example.com", "a@b.test", "a@EXAMPLE.org"):
        assert courriel.envoyer(adresse, "x", "x") is False
    assert boite == []


def entetes(jeton: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {jeton}"}


def permettre_un_autre_envoi(engine):
    with Session(engine) as db:
        db.execute(
            update(CodeVerification).values(
                expire_le=CodeVerification.expire_le - DELAI_ENTRE_ENVOIS
            )
        )
        db.commit()


def test_double_authentification(client_reel, paul_joignable, boite, engine):
    session = entetes(paul_joignable["access_token"])
    assert (
        client_reel.post("/api/auth/double-auth/code", headers=session).status_code
        == 204
    )
    r = client_reel.put(
        "/api/auth/double-auth",
        json={"active": True, "code": code_recu(boite)},
        headers=session,
    )
    assert r.json()["double_auth"] is True

    r = connexion(client_reel, MOT_DE_PASSE, ADRESSE).json()
    assert set(r) == {"jeton_code"}
    jeton = r["jeton_code"]
    # Le jeton temporaire ne donne accès à rien, temps réel compris.
    assert client_reel.get("/api/auth/me", headers=entetes(jeton)).status_code == 401
    with Session(engine) as db:
        assert utilisateur_du_jeton(db, jeton) is None
    # Et un jeton de session ne remplace pas le jeton temporaire.
    r = client_reel.post(
        "/api/auth/login/code",
        json={"jeton_code": paul_joignable["access_token"], "code": code_recu(boite)},
    )
    assert r.status_code == 400

    r = client_reel.post("/api/auth/login/code/renvoyer", json={"jeton_code": jeton})
    assert r.status_code == 429
    permettre_un_autre_envoi(engine)
    r = client_reel.post("/api/auth/login/code/renvoyer", json={"jeton_code": jeton})
    assert r.status_code == 204

    envoi = {"jeton_code": jeton, "code": code_recu(boite)}
    r = client_reel.post("/api/auth/login/code", json=envoi)
    assert r.status_code == 200
    nouvelle = entetes(r.json()["access_token"])
    assert client_reel.get("/api/auth/me", headers=nouvelle).status_code == 200
    assert client_reel.post("/api/auth/login/code", json=envoi).status_code == 400

    # La désactivation demande aussi un code.
    r = client_reel.put(
        "/api/auth/double-auth",
        json={"active": False, "code": "000000"},
        headers=nouvelle,
    )
    assert r.status_code == 400
    client_reel.post("/api/auth/double-auth/code", headers=nouvelle)
    r = client_reel.put(
        "/api/auth/double-auth",
        json={"active": False, "code": code_recu(boite)},
        headers=nouvelle,
    )
    assert r.json()["double_auth"] is False
    assert "access_token" in connexion(client_reel, MOT_DE_PASSE, ADRESSE).json()


def test_double_auth_impossible_sans_adresse_joignable(client_reel, paul, boite):
    r = client_reel.post(
        "/api/auth/double-auth/code", headers=entetes(paul["access_token"])
    )
    assert r.status_code == 400
    assert boite == []


def test_rappels_par_e_mail_seulement_avec_un_code(client_reel, paul_joignable, boite):
    entetes = {"Authorization": f"Bearer {paul_joignable['access_token']}"}

    def regler(**corps):
        return client_reel.put("/api/auth/rappels", json=corps, headers=entetes)

    assert regler(rappels_email=True).status_code == 400
    r = client_reel.post("/api/auth/rappels/code", headers=entetes)
    assert r.status_code == 204
    r = regler(rappels_email=True, code=code_recu(boite))
    assert r.json()["rappels_email"] is True
    assert regler(rappels_email=False).json()["rappels_email"] is False


def test_changer_son_nom_affiche(client_reel, paul):
    entetes = {"Authorization": f"Bearer {paul['access_token']}"}

    def changer(nom, **options):
        return client_reel.put("/api/auth/nom", json={"nom": nom}, **options)

    with client_reel.websocket_connect("/api/temps-reel") as ws:
        ws.send_json({"token": paul["access_token"], "client": "autre-onglet"})
        assert ws.receive_json() == {"type": "pret"}
        assert changer("  Polo ", headers=entetes).json()["nom_user"] == "Polo"
        assert ws.receive_json() == {"type": "maj", "code_grp": None}
    moi = client_reel.get("/api/auth/me", headers=entetes).json()
    assert moi["nom_user"] == "Polo"
    for refuse in ("", "   ", "x" * 256):
        assert changer(refuse, headers=entetes).status_code == 422
    assert changer("Intrus").status_code == 401
