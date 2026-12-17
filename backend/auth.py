from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Invitation, Utilisateur
from backend.schemas import AuthOut, LoginIn, RegisterIn, UtilisateurOut
from backend.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from backend.tentatives import compter_essai, oublier_essais

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def find_by_email(db: Session, email: str) -> Utilisateur | None:
    return db.scalar(
        select(Utilisateur).where(func.lower(Utilisateur.email_user) == email.lower())
    )


def utilisateur_du_jeton(db: Session, jeton: str) -> Utilisateur | None:
    """Utilisateur d'un jeton valide, dont la session n'a pas été fermée depuis."""
    contenu = decode_access_token(jeton)
    if contenu is None:
        return None
    id_user, version = contenu
    user = db.get(Utilisateur, id_user)
    return user if user is not None and user.version_session == version else None


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Utilisateur:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    user = utilisateur_du_jeton(db, credentials.credentials)
    if user is None:
        raise unauthorized
    return user


CurrentUser = Annotated[Utilisateur, Depends(get_current_user)]


@router.post("/register", response_model=AuthOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, db: DbSession) -> AuthOut:
    email = data.email.lower()
    if find_by_email(db, email) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Un compte existe déjà avec cet e-mail."
        )

    user = Utilisateur(
        nom_user=data.nom,
        email_user=email,
        mdp_hash=hash_password(data.mot_de_passe),
    )
    db.add(user)
    try:
        db.flush()
        db.execute(
            update(Invitation)
            .where(Invitation.email_invit == email, Invitation.id_user.is_(None))
            .values(id_user=user.id_user)
        )
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Un compte existe déjà avec cet e-mail."
        ) from err
    db.refresh(user)
    return AuthOut(
        access_token=create_access_token(user.id_user, user.version_session),
        utilisateur=UtilisateurOut.model_validate(user),
    )


@router.post("/login", response_model=AuthOut)
def login(data: LoginIn, db: DbSession) -> AuthOut:
    compter_essai(db, data.email)
    user = find_by_email(db, data.email)
    if user is None or not verify_password(data.mot_de_passe, user.mdp_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "E-mail ou mot de passe incorrect."
        )
    oublier_essais(db, data.email)
    return AuthOut(
        access_token=create_access_token(user.id_user, user.version_session),
        utilisateur=UtilisateurOut.model_validate(user),
    )


@router.get("/me", response_model=UtilisateurOut)
def me(user: CurrentUser) -> Utilisateur:
    return user
