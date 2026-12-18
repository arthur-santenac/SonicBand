"""Connexion Google, avec une fausse clé de signature (aucun appel à Google)."""

import re
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from aide import MOT_DE_PASSE, compte_en_base, entetes, inscrire
from backend import google
from backend.config import get_settings
from backend.models import Utilisateur
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import update
from sqlalchemy.orm import Session

CLIENT = "sonicband.apps.googleusercontent.com"


@pytest.fixture(scope="module")
def cle():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def jeton(cle, monkeypatch):
    """Fabrique un jeton de Google ; les arguments remplacent ou ajoutent des champs."""
    monkeypatch.setattr(get_settings(), "google_client_id", CLIENT)
    monkeypatch.setattr(
        google,
        "_cles",
        lambda: SimpleNamespace(get_signing_key_from_jwt=lambda _: cle.public_key()),
    )

    def fabriquer(signature=cle, **champs):
        maintenant = datetime.now(UTC)
        contenu = {
            "iss": "https://accounts.google.com",
            "aud": CLIENT,
            "sub": "1234",
            "email": "Paul@gmail.com",
            "email_verified": True,
            "name": "Paul",
            "iat": maintenant,
            "exp": maintenant + timedelta(hours=1),
            **champs,
        }
        return jwt.encode(contenu, signature, algorithm="RS256")

    return fabriquer


def session_paul(client, boite, email="paul@gmail.com") -> dict[str, str]:
    return entetes(inscrire(client, boite, "Paul", email).json())


def google_connecte(client, credential):
    return client.post("/api/auth/google", json={"credential": credential})


def test_cree_le_compte_puis_le_retrouve(client_reel, jeton):
    r = google_connecte(client_reel, jeton())
    assert r.status_code == 200
    compte = r.json()["utilisateur"]
    assert compte["email_user"] == "paul@gmail.com"
    assert (compte["google_lie"], compte["a_mot_de_passe"]) == (True, False)
    # Même compte Google, même si son adresse a changé.
    r = google_connecte(client_reel, jeton(email="autre@gmail.com"))
    assert r.json()["utilisateur"]["id_user"] == compte["id_user"]
    # Pas de mot de passe : la connexion classique est refusée comme pour un inconnu.
    r = client_reel.post(
        "/api/auth/login", json={"email": "paul@gmail.com", "mot_de_passe": "x"}
    )
    assert r.status_code == 401


def test_jetons_refuses(client_reel, jeton):
    passe = datetime.now(UTC) - timedelta(hours=1)
    intrus = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for mauvais in (
        jeton(aud="une-autre-application"),
        jeton(iss="https://exemple.fr"),
        jeton(exp=passe),
        jeton(email_verified=False),
        jeton(signature=intrus),
        jwt.encode({"sub": "1234", "aud": CLIENT}, "x" * 32, algorithm="HS256"),
        "n'importe quoi",
    ):
        assert google_connecte(client_reel, mauvais).status_code == 400


def test_compte_existant_jamais_relie_d_office(client_reel, jeton, boite):
    session = session_paul(client_reel, boite)
    assert google_connecte(client_reel, jeton()).status_code == 409

    def lier(mot_de_passe):
        return client_reel.post(
            "/api/auth/google/lier",
            json={"credential": jeton(), "mot_de_passe": mot_de_passe},
            headers=session,
        )

    assert lier("mauvais").status_code == 400
    assert lier(MOT_DE_PASSE).json()["google_lie"] is True
    assert google_connecte(client_reel, jeton()).status_code == 200

    # Un compte Google ne se relie qu'à un seul compte.
    autre = session_paul(client_reel, boite, "arthur@gmail.com")
    r = client_reel.post(
        "/api/auth/google/lier",
        json={"credential": jeton(), "mot_de_passe": MOT_DE_PASSE},
        headers=autre,
    )
    assert r.status_code == 409

    assert client_reel.delete("/api/auth/google", headers=session).status_code == 204
    assert google_connecte(client_reel, jeton()).status_code == 409


def test_ne_delie_pas_un_compte_sans_mot_de_passe(client_reel, jeton):
    session = google_connecte(client_reel, jeton()).json()["access_token"]
    r = client_reel.delete(
        "/api/auth/google", headers={"Authorization": f"Bearer {session}"}
    )
    assert r.status_code == 409


def test_options_et_google_non_configure(client_reel):
    assert client_reel.get("/api/auth/options").json() == {
        "courriel": False,
        "google_client_id": None,
    }
    assert google_connecte(client_reel, "x").status_code == 503


def test_mot_de_passe_oublie_ferme_un_acces_google_inconnu(
    client_reel, jeton, boite, engine
):
    """Avant l'inscription par code, quelqu'un a créé le compte avec mon adresse et
    l'a relié à son propre Google."""
    intrus = compte_en_base(engine, "Paul", "paul@gmail.com")
    le_sien = jeton(sub="intrus", email="intrus@gmail.com")
    client_reel.post(
        "/api/auth/google/lier",
        json={"credential": le_sien, "mot_de_passe": MOT_DE_PASSE},
        headers=intrus,
    )
    assert google_connecte(client_reel, le_sien).status_code == 200

    client_reel.post("/api/auth/mot-de-passe/oubli", json={"email": "paul@gmail.com"})
    r = client_reel.post(
        "/api/auth/mot-de-passe/reinitialiser",
        json={
            "email": "paul@gmail.com",
            "code": re.search(r"\b\d{6}\b", boite[-1].get_content()).group(),
            "mot_de_passe": "un-nouveau-mot-de-passe",
        },
    )
    assert r.status_code == 204
    r = google_connecte(client_reel, le_sien)
    assert r.json()["utilisateur"]["email_user"] == "intrus@gmail.com"


def test_supprimer_un_compte_google_sans_mot_de_passe(client_reel, jeton):
    session = {
        "Authorization": f"Bearer {google_connecte(client_reel, jeton()).json()['access_token']}"
    }
    url = "/api/auth/compte/supprimer"
    assert client_reel.post(url, json={}, headers=session).status_code == 400
    for faux in (
        jeton(sub="9999"),
        jeton(iat=datetime.now(UTC) - timedelta(minutes=10)),
    ):
        r = client_reel.post(url, json={"credential": faux}, headers=session)
        assert r.status_code == 400
    r = client_reel.post(url, json={"credential": jeton()}, headers=session)
    assert r.status_code == 204
    assert client_reel.get("/api/auth/me", headers=session).status_code == 401


def test_la_double_authentification_vaut_aussi_avec_google(
    client_reel, jeton, boite, engine
):
    google_connecte(client_reel, jeton())
    with Session(engine) as db:
        db.execute(update(Utilisateur).values(double_auth=True))
        db.commit()
    r = google_connecte(client_reel, jeton())
    assert r.status_code == 200
    assert "access_token" not in r.json()
    assert boite[-1]["To"] == "paul@gmail.com"
    r = client_reel.post(
        "/api/auth/login/code",
        json={
            "jeton_code": r.json()["jeton_code"],
            "code": re.search(r"\b\d{6}\b", boite[-1].get_content()).group(),
        },
    )
    assert r.status_code == 200
    assert r.json()["utilisateur"]["email_user"] == "paul@gmail.com"
