"""Mot de passe oublié, double authentification et réglages (connexion et inscription : auth.py)."""

from fastapi import APIRouter, BackgroundTasks, HTTPException, Response, status
from sqlalchemy.orm import Session

import backend.database
from backend import courriel
from backend.auth import CurrentUser, DbSession, find_by_email
from backend.codes import (
    ACTIVATION,
    CODE_REFUSE,
    RAPPELS,
    REINITIALISATION,
    TROP_D_ENVOIS,
    creer_code,
    envoyer_code,
    verifier_code,
)
from backend.models import Utilisateur
from backend.schemas import (
    CompteOut,
    DoubleAuthIn,
    NomIn,
    OubliIn,
    RappelsIn,
    ReinitialisationIn,
)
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
            CODE_REFUSE,
        )
    if user.mdp_hash is not None:
        # Le compte a pu être ouvert, puis relié à Google, par quelqu'un d'autre : seul le
        # code reçu par e-mail prouve à qui est l'adresse.
        user.google_sub = None
    user.mdp_hash = hash_password(data.mot_de_passe)
    user.calendrier_hash = None  # même raison : le lien a pu être créé par un autre
    user.version_session += 1  # ferme les sessions ouvertes avec l'ancien mot de passe
    db.commit()
    oublier_essais(db, data.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/nom", response_model=CompteOut)
def changer_nom(data: NomIn, user: CurrentUser, db: DbSession) -> Utilisateur:
    user.nom_user = data.nom
    db.commit()
    return user


def _demander_code(
    db: Session, taches: BackgroundTasks, user: Utilisateur, usage: str
) -> None:
    courriel.exiger_courriel()
    if courriel.est_reserve(user.email_user):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Ce compte a une adresse d'exemple : il ne peut pas recevoir d'e-mail.",
        )
    if not envoyer_code(db, taches, user, usage):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TROP_D_ENVOIS)


@router.post("/double-auth/code", status_code=status.HTTP_204_NO_CONTENT)
def demander_code_double_auth(
    user: CurrentUser, db: DbSession, taches: BackgroundTasks
) -> None:
    """Envoie le code à taper pour activer ou désactiver la double authentification."""
    _demander_code(db, taches, user, ACTIVATION)


@router.put("/double-auth", response_model=CompteOut)
def regler_double_auth(
    data: DoubleAuthIn, user: CurrentUser, db: DbSession
) -> Utilisateur:
    if not verifier_code(db, user.id_user, ACTIVATION, data.code):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODE_REFUSE)
    user.double_auth = data.active
    db.commit()
    return user


@router.post("/rappels/code", status_code=status.HTTP_204_NO_CONTENT)
def demander_code_rappels(
    user: CurrentUser, db: DbSession, taches: BackgroundTasks
) -> None:
    """Envoie le code à taper pour recevoir les rappels par e-mail."""
    _demander_code(db, taches, user, RAPPELS)


@router.put("/rappels", response_model=CompteOut)
def regler_rappels(data: RappelsIn, user: CurrentUser, db: DbSession) -> Utilisateur:
    """Recevoir aussi les rappels par e-mail, ou non.

    Le code prouve que l'adresse est bien à l'utilisateur : sinon, on pourrait s'inscrire
    avec celle d'un autre pour l'inonder de rappels. Arrêter ne demande rien.
    """
    if data.rappels_email and not (
        data.code and verifier_code(db, user.id_user, RAPPELS, data.code)
    ):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODE_REFUSE)
    user.rappels_email = data.rappels_email
    db.commit()
    return user
