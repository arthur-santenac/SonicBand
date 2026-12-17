"""Mot de passe oublié. La connexion et l'inscription sont dans auth.py."""

from fastapi import APIRouter, BackgroundTasks, HTTPException, Response, status
from sqlalchemy.orm import Session

import backend.database
from backend import courriel
from backend.auth import DbSession, find_by_email
from backend.codes import REINITIALISATION, creer_code, verifier_code
from backend.schemas import OubliIn, ReinitialisationIn
from backend.security import hash_password
from backend.tentatives import oublier_essais

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _envoyer_code_oubli(email: str) -> None:
    with Session(backend.database.engine) as db:
        user = find_by_email(db, email)
        code = user and creer_code(db, user.id_user, REINITIALISATION)
        if not code:
            return
        destinataire = user.email_user
    courriel.envoyer(
        destinataire,
        "Ton code pour changer de mot de passe",
        f"Ton code : {code}\n\n"
        "Il est valable 10 minutes. Si tu n'as rien demandé, ignore ce message : "
        "ton mot de passe ne change pas.",
    )


@router.post("/mot-de-passe/oubli", status_code=status.HTTP_204_NO_CONTENT)
def mot_de_passe_oublie(data: OubliIn, taches: BackgroundTasks) -> Response:
    """Envoie un code si le compte existe.

    Tout se fait après la réponse : ni son contenu ni sa durée ne disent si l'e-mail
    a un compte.
    """
    courriel.exiger_courriel()
    taches.add_task(_envoyer_code_oubli, data.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT, background=taches)


@router.post("/mot-de-passe/reinitialiser", status_code=status.HTTP_204_NO_CONTENT)
def reinitialiser(data: ReinitialisationIn, db: DbSession) -> Response:
    user = find_by_email(db, data.email)
    if user is None or not verifier_code(db, user.id_user, REINITIALISATION, data.code):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Code incorrect ou expiré. Demande un autre code.",
        )
    user.mdp_hash = hash_password(data.mot_de_passe)
    user.version_session += 1  # ferme les sessions ouvertes avec l'ancien mot de passe
    db.commit()
    oublier_essais(db, data.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
