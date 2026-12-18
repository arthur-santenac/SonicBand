"""Rôles de musicien dans un groupe (chant, batterie, technicien son…).

Ce sont de simples étiquettes : les droits dépendent seulement de admin / membre.
"""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.database import DbSession
from backend.models import MembreFonction
from backend.permissions import GESTIONNAIRES, IdGroupe, Membership, get_membre
from backend.schemas import FonctionsIn, FonctionsOut

router = APIRouter(prefix="/api/groupes/{code_grp}", tags=["groupes"])


def fonctions_du_groupe(db: Session, id_grp: int) -> dict[int, list[str]]:
    """Rôles de chaque membre, par id_user."""
    par_membre: dict[int, list[str]] = {}
    for fonction in db.scalars(
        select(MembreFonction)
        .where(MembreFonction.id_grp == id_grp)
        .order_by(MembreFonction.nom_fonction)
    ):
        par_membre.setdefault(fonction.id_user, []).append(fonction.nom_fonction)
    return par_membre


@router.put("/membres/{id_user}/fonctions", response_model=FonctionsOut)
def changer_fonctions(
    id_grp: IdGroupe,
    id_user: int,
    data: FonctionsIn,
    membership: Membership,
    db: DbSession,
) -> FonctionsOut:
    """Remplace les rôles d'un membre : chacun les siens, un admin ceux de tous."""
    get_membre(db, id_grp, id_user)
    if id_user != membership.id_user and membership.role not in GESTIONNAIRES:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Tu ne peux modifier que tes propres rôles."
        )
    db.execute(
        delete(MembreFonction).where(
            MembreFonction.id_grp == id_grp, MembreFonction.id_user == id_user
        )
    )
    db.add_all(
        MembreFonction(id_user=id_user, id_grp=id_grp, nom_fonction=nom)
        for nom in data.fonctions
    )
    db.commit()
    return FonctionsOut(fonctions=fonctions_du_groupe(db, id_grp).get(id_user, []))
