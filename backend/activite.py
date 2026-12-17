"""Journal d'activité d'un groupe : qui a fait quoi, et quand.

Les routes appellent `noter` dans la même transaction que la modification. Les
disponibilités et les réponses aux évènements, plus personnelles, n'y sont pas.
"""

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Activite, Utilisateur
from backend.permissions import Membership
from backend.schemas import ActiviteOut

router = APIRouter(prefix="/api/groupes/{id_grp}", tags=["activité"])
DbSession = Annotated[Session, Depends(get_db)]

# La même action sur le même élément, par la même personne, ne fait qu'une ligne.
REGROUPEMENT = timedelta(minutes=30)
CONSERVATION = timedelta(days=90)


def noter(
    db: Session, id_grp: int, id_user: int, action: str, cible: str | None = None
) -> None:
    cible = cible[:255] if cible else None
    maintenant = db.scalar(select(func.now()))
    recente = db.scalar(
        select(Activite)
        .where(
            Activite.id_grp == id_grp,
            Activite.id_user == id_user,
            Activite.action == action,
            Activite.cible.is_not_distinct_from(cible),
            Activite.date_activite > maintenant - REGROUPEMENT,
        )
        .limit(1)
    )
    if recente is not None:
        recente.date_activite = maintenant
    else:
        db.add(Activite(id_grp=id_grp, id_user=id_user, action=action, cible=cible))
    db.execute(
        delete(Activite).where(
            Activite.id_grp == id_grp,
            Activite.date_activite < maintenant - CONSERVATION,
        )
    )


@router.get("/activites", response_model=list[ActiviteOut])
def lister_activites(
    id_grp: int,
    _membership: Membership,
    db: DbSession,
    decalage: Annotated[int, Query(ge=0)] = 0,
    limite: Annotated[int, Query(ge=1, le=100)] = 30,
) -> list[ActiviteOut]:
    lignes = db.execute(
        select(Activite, Utilisateur.nom_user)
        .outerjoin(Utilisateur, Utilisateur.id_user == Activite.id_user)
        .where(Activite.id_grp == id_grp)
        .order_by(Activite.date_activite.desc(), Activite.id_activite.desc())
        .offset(decalage)
        .limit(limite)
    ).all()
    return [
        ActiviteOut(
            id_activite=a.id_activite,
            action=a.action,
            cible=a.cible,
            auteur=nom,
            date=a.date_activite,
        )
        for a, nom in lignes
    ]
