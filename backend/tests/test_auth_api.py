"""Connexion et compte, avec la vraie authentification."""

from datetime import timedelta

import pytest
from backend.models import TentativeConnexion
from backend.tentatives import DUREE_BLOCAGE, NB_MAX_ESSAIS
from sqlalchemy import update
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
