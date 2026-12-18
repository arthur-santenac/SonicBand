"""Connexion avec Google (bouton Google Identity Services).

Le navigateur reçoit de Google un jeton signé ; tout est vérifié ici : signature,
destinataire (notre identifiant client), émetteur, expiration et e-mail vérifié.
"""

from functools import lru_cache

import jwt
from fastapi import APIRouter, BackgroundTasks, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.auth import (
    CurrentUser,
    creer_compte,
    find_by_email,
    marquer_verifie,
    ouvrir_ou_demander_code,
)
from backend.config import get_settings
from backend.database import DbSession
from backend.models import Utilisateur
from backend.schemas import AuthOut, CodeRequisOut, CompteOut, GoogleIn, GoogleLierIn
from backend.security import verify_password
from backend.tentatives import compter_essai, oublier_essais

router = APIRouter(prefix="/api/auth/google", tags=["auth"])

CLES_GOOGLE = "https://www.googleapis.com/oauth2/v3/certs"
EMETTEURS = ("https://accounts.google.com", "accounts.google.com")


@lru_cache
def _cles() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(CLES_GOOGLE, timeout=5)


def verifier_jeton_google(jeton: str) -> dict:
    """Contenu du jeton de Google, ou une erreur HTTP s'il n'est pas sûr."""
    client_id = get_settings().google_client_id
    if not client_id:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "La connexion Google n'est pas configurée sur ce serveur.",
        )
    try:
        contenu = jwt.decode(
            jeton,
            _cles().get_signing_key_from_jwt(jeton),
            algorithms=["RS256"],
            audience=client_id,
            leeway=10,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.PyJWKClientConnectionError as err:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Google est injoignable. Réessaie."
        ) from err
    except jwt.PyJWTError as err:
        contenu = None
        cause = err
    else:
        cause = None
    if (
        contenu is None
        or contenu["iss"] not in EMETTEURS
        or contenu.get("email_verified") is not True
        or not contenu.get("email")
    ):
        # 400 et non 401 : la session en cours, s'il y en a une, reste valable.
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "La connexion avec Google a échoué."
        ) from cause
    return contenu


def _par_google(db: Session, sub: str) -> Utilisateur | None:
    return db.scalar(select(Utilisateur).where(Utilisateur.google_sub == sub))


@router.post("", response_model=AuthOut | CodeRequisOut)
def connexion_google(
    data: GoogleIn, db: DbSession, taches: BackgroundTasks
) -> AuthOut | CodeRequisOut:
    """Comme la connexion par mot de passe, le code est demandé en double authentification."""
    contenu = verifier_jeton_google(data.credential)
    user = _par_google(db, contenu["sub"])
    if user is None:
        email = contenu["email"].lower()
        # Pas de liaison d'office : l'adresse d'un compte créé par mot de passe n'a jamais
        # été vérifiée, quelqu'un d'autre a pu s'en servir.
        if find_by_email(db, email) is not None:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Un compte existe déjà avec cet e-mail. Connecte-toi avec ton mot de "
                "passe, puis relie Google dans les paramètres.",
            )
        nom = (contenu.get("name") or email.split("@")[0]).strip()[:255]
        user = creer_compte(db, nom=nom, email=email, google_sub=contenu["sub"])
    elif contenu["email"].lower() == user.email_user.lower():
        # Google a vérifié cette adresse : c'est aussi celle du compte.
        marquer_verifie(db, user)
        db.commit()
    return ouvrir_ou_demander_code(db, taches, user)


@router.post("/lier", response_model=CompteOut)
def lier_google(data: GoogleLierIn, user: CurrentUser, db: DbSession) -> Utilisateur:
    """Relie Google à son compte.

    Le mot de passe est redemandé : une session volée ne doit pas suffire pour obtenir un
    accès permanent.
    """
    compter_essai(db, user.email_user)
    if not verify_password(data.mot_de_passe, user.mdp_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mot de passe incorrect.")
    oublier_essais(db, user.email_user)
    contenu = verifier_jeton_google(data.credential)
    user.google_sub = contenu["sub"]
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Ce compte Google est déjà relié à un autre compte.",
        ) from err
    return user


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delier_google(user: CurrentUser, db: DbSession) -> Response:
    if user.mdp_hash is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Choisis d'abord un mot de passe avec « Mot de passe oublié » : sinon tu ne "
            "pourrais plus te connecter.",
        )
    user.google_sub = None
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
