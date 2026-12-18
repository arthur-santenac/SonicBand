"""Aides communes aux tests de l'API."""

import re

from backend.models import Utilisateur
from backend.security import create_access_token, hash_password
from sqlalchemy.orm import Session

MOT_DE_PASSE = "motdepasse-de-test"


def code_recu(boite) -> str:
    """Code à 6 chiffres du dernier e-mail envoyé."""
    return re.search(r"\b\d{6}\b", boite[-1].get_content()).group()


def inscrire(client, boite, nom: str, email: str, mot_de_passe: str = MOT_DE_PASSE):
    """Inscription complète : demande, code lu dans l'e-mail, puis validation.

    Renvoie la réponse de la validation (201 et la session si tout va bien).
    """
    r = client.post(
        "/api/auth/register",
        json={"nom": nom, "email": email, "mot_de_passe": mot_de_passe},
    )
    assert r.status_code == 202, r.text
    assert boite[-1]["To"] == email.lower()
    return client.post(
        "/api/auth/register/code",
        json={
            "email": email,
            "code": code_recu(boite),
            "jeton_demande": r.json()["jeton_demande"],
        },
    )


def entetes(session: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {session['access_token']}"}


def compte_en_base(engine, nom: str, email: str, mot_de_passe: str = MOT_DE_PASSE):
    """Compte créé directement en base, comme avant l'inscription par code : son
    adresse n'est pas vérifiée. Renvoie les en-têtes de sa session."""
    with Session(engine) as db:
        user = Utilisateur(
            nom_user=nom, email_user=email, mdp_hash=hash_password(mot_de_passe)
        )
        db.add(user)
        db.commit()
        jeton = create_access_token(user.id_user, user.version_session)
    return {"Authorization": f"Bearer {jeton}"}
