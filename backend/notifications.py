"""Notifications de la boîte de réception, et relance des musiciens par un admin."""

from datetime import date

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from sqlalchemy import func, select, update

from backend.auth import CurrentUser
from backend.database import DbSession
from backend.evenements import IdEvenement, fin_evenement, get_evenement
from backend.horloge import aujourd_hui
from backend.models import (
    Evenement,
    Groupe,
    GroupeEvenement,
    Notification,
    Participation,
    UtilisateurGroupe,
)
from backend.permissions import GestionnaireMembership, IdGroupe
from backend.rappels import VEILLE, envoyer_messages, relancer
from backend.schemas import NotificationOut, RelanceOut

router = APIRouter(prefix="/api", tags=["notifications"])


@router.get("/notifications", response_model=list[NotificationOut])
def mes_notifications(user: CurrentUser, db: DbSession) -> list[NotificationOut]:
    """Rappels encore utiles : évènement à venir d'un de mes groupes et, pour ceux qui
    demandent une réponse, tant que je n'ai pas répondu."""
    jour: date = aujourd_hui()
    lignes = db.execute(
        select(Notification, Evenement, Groupe)
        .join(Evenement, Evenement.id_event == Notification.id_event)
        .join(GroupeEvenement, GroupeEvenement.id_event == Evenement.id_event)
        .join(Groupe, Groupe.id_grp == GroupeEvenement.id_grp)
        .join(
            UtilisateurGroupe,
            (UtilisateurGroupe.id_grp == Groupe.id_grp)
            & (UtilisateurGroupe.id_user == Notification.id_user),
        )
        .outerjoin(
            Participation,
            (Participation.id_event == Evenement.id_event)
            & (Participation.id_user == Notification.id_user),
        )
        .where(
            Notification.id_user == user.id_user,
            func.coalesce(Evenement.date_fin_event, Evenement.date_event) >= jour,
            (Notification.type_notif == VEILLE) | Participation.reponse.is_(None),
        )
        .order_by(Notification.date_notif.desc(), Notification.id_notif.desc())
    ).all()
    # Un évènement partagé par deux de mes groupes ne donne qu'un rappel.
    uniques = {n.id_notif: (n, e, g) for n, e, g in reversed(lignes)}
    return [
        NotificationOut(
            id_notif=n.id_notif,
            type=n.type_notif,
            lue=n.lue,
            id_event=e.id_event,
            code_event=e.code_event,
            titre=e.titre_event,
            date_debut=e.date_event,
            id_grp=g.id_grp,
            code_grp=g.code_grp,
            nom_grp=g.nom_grp,
        )
        for n, e, g in reversed(uniques.values())
    ]


@router.post("/notifications/lues", status_code=status.HTTP_204_NO_CONTENT)
def marquer_lues(user: CurrentUser, db: DbSession) -> None:
    db.execute(
        update(Notification)
        .where(Notification.id_user == user.id_user, Notification.lue.is_(False))
        .values(lue=True)
    )
    db.commit()


@router.post(
    "/groupes/{code_grp}/evenements/{code_event}/relance", response_model=RelanceOut
)
def relancer_sans_reponse(
    id_grp: IdGroupe,
    id_event: IdEvenement,
    membership: GestionnaireMembership,
    db: DbSession,
    taches: BackgroundTasks,
) -> RelanceOut:
    """Relance ceux qui n'ont pas répondu, au plus une fois toutes les 12 heures."""
    if fin_evenement(get_evenement(db, id_grp, id_event)) < aujourd_hui():
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet évènement est déjà passé.")
    nb, messages = relancer(db, id_grp, id_event, sauf=membership.id_user)
    taches.add_task(envoyer_messages, messages)
    return RelanceOut(nb_relances=nb)
