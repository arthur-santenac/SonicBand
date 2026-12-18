from typing import Annotated

from fastapi import Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth import CurrentUser
from backend.database import DbSession
from backend.models import UtilisateurGroupe

ADMIN = "admin"
MEMBRE = "membre"

ROLES = (ADMIN, MEMBRE)

GESTIONNAIRES = {ADMIN}


def get_membership(
    id_grp: Annotated[int, Path()],
    user: CurrentUser,
    db: DbSession,
) -> UtilisateurGroupe:
    membership = db.scalar(
        select(UtilisateurGroupe).where(
            UtilisateurGroupe.id_grp == id_grp,
            UtilisateurGroupe.id_user == user.id_user,
        )
    )
    if membership is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Groupe introuvable.")
    return membership


Membership = Annotated[UtilisateurGroupe, Depends(get_membership)]


def require_gestionnaire(membership: Membership) -> UtilisateurGroupe:
    if membership.role not in GESTIONNAIRES:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Seuls les admins du groupe peuvent faire cette action.",
        )
    return membership


GestionnaireMembership = Annotated[UtilisateurGroupe, Depends(require_gestionnaire)]


def get_membre(db: Session, id_grp: int, id_user: int) -> UtilisateurGroupe:
    """Adhésion d'un autre musicien du groupe, ou 404 s'il n'en fait pas partie."""
    membre = db.get(UtilisateurGroupe, (id_user, id_grp))
    if membre is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Ce musicien ne fait pas partie du groupe."
        )
    return membre


def peut_retirer(acteur: str, cible: str) -> bool:
    """Un admin retire n'importe quel autre musicien du groupe (admin ou membre)."""
    return acteur in GESTIONNAIRES and cible in ROLES
