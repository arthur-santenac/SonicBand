"""Évènements d'un groupe : répétitions et concerts (manuel §3 et §4).

Règles :
- seuls les admins du groupe fixent une date (créent un évènement) ou la suppriment ;
- tous les membres voient les évènements à venir dans l'Aperçu et y répondent
  « Je viens » ou « Je ne peux pas ». Recliquer sur le même bouton ne retire pas
  la réponse : pour changer d'avis, on clique sur l'autre.
"""

from datetime import date, time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (
    Evenement,
    EvenementEquipement,
    GroupeEvenement,
    Participation,
    Utilisateur,
    UtilisateurGroupe,
)
from backend.permissions import GestionnaireMembership, Membership
from backend.schemas import (
    DEBUT_JOURNEE,
    FIN_JOURNEE,
    EvenementIn,
    EvenementOut,
    MusicienOut,
    ParticipationIn,
    ProchainEvenementOut,
)

router = APIRouter(prefix="/api/groupes/{id_grp}", tags=["évènements"])

DbSession = Annotated[Session, Depends(get_db)]

REPETITION = "repetition"
CONCERT = "concert"
LIBELLES = {REPETITION: "Répétition", CONCERT: "Concert"}


# --- Outils -------------------------------------------------------------------


def _fin(evenement: Evenement) -> date:
    return evenement.date_fin_event or evenement.date_event


def _filtre_a_venir(aujourd_hui: date):
    """Évènements qui ne sont pas encore terminés (ceux du jour restent affichés)."""
    return or_(
        Evenement.date_fin_event >= aujourd_hui,
        (Evenement.date_fin_event.is_(None)) & (Evenement.date_event >= aujourd_hui),
    )


def _requete_evenements(id_grp: int):
    return (
        select(Evenement)
        .join(GroupeEvenement, GroupeEvenement.id_event == Evenement.id_event)
        .where(GroupeEvenement.id_grp == id_grp)
        .order_by(Evenement.date_event, Evenement.heure_debut_event, Evenement.id_event)
    )


def prochain_evenement(db: Session, id_grp: int) -> ProchainEvenementOut | None:
    evenement = db.scalar(_requete_evenements(id_grp).where(_filtre_a_venir(date.today())).limit(1))
    if evenement is None:
        return None
    return ProchainEvenementOut(
        id_event=evenement.id_event, type=evenement.type or REPETITION, date_debut=evenement.date_event
    )


def _hhmm(valeur: time | None, defaut: time) -> str:
    return (valeur or defaut).strftime("%H:%M")


def _evenement_out(
    evenement: Evenement,
    membres: list[MusicienOut],
    reponses: dict[int, str],
    moi: int,
) -> EvenementOut:
    presents = [m for m in membres if reponses.get(m.id_user) == "present"]
    absents = [m for m in membres if reponses.get(m.id_user) == "absent"]
    sans_reponse = [m for m in membres if m.id_user not in reponses]
    debut = evenement.heure_debut_event or DEBUT_JOURNEE
    fin = evenement.heure_fin_event or FIN_JOURNEE
    return EvenementOut(
        id_event=evenement.id_event,
        titre=evenement.titre_event,
        type=evenement.type or REPETITION,
        date_debut=evenement.date_event,
        date_fin=_fin(evenement),
        heure_debut=_hhmm(debut, DEBUT_JOURNEE),
        heure_fin=_hhmm(fin, FIN_JOURNEE),
        toute_journee=debut == DEBUT_JOURNEE and fin == FIN_JOURNEE,
        lieu=evenement.lieu_event,
        presents=presents,
        absents=absents,
        sans_reponse=sans_reponse,
        ma_reponse=reponses.get(moi),
    )


def _membres(db: Session, id_grp: int) -> list[MusicienOut]:
    rows = db.execute(
        select(Utilisateur.id_user, Utilisateur.nom_user)
        .join(UtilisateurGroupe, UtilisateurGroupe.id_user == Utilisateur.id_user)
        .where(UtilisateurGroupe.id_grp == id_grp)
        .order_by(Utilisateur.nom_user, Utilisateur.id_user)
    ).all()
    return [MusicienOut(id_user=i, nom_user=n) for i, n in rows]


def _reponses(db: Session, ids_event: list[int]) -> dict[int, dict[int, str]]:
    par_event: dict[int, dict[int, str]] = {i: {} for i in ids_event}
    if ids_event:
        for p in db.scalars(select(Participation).where(Participation.id_event.in_(ids_event))):
            par_event[p.id_event][p.id_user] = p.reponse
    return par_event


def _sortie(db: Session, id_grp: int, evenements: list[Evenement], moi: int) -> list[EvenementOut]:
    membres = _membres(db, id_grp)
    ids_membres = {m.id_user for m in membres}
    reponses = _reponses(db, [e.id_event for e in evenements])
    return [
        _evenement_out(
            e,
            membres,
            # Les réponses d'un ancien membre ne comptent plus.
            {u: r for u, r in reponses[e.id_event].items() if u in ids_membres},
            moi,
        )
        for e in evenements
    ]


def _get_evenement(db: Session, id_grp: int, id_event: int) -> Evenement:
    evenement = db.scalar(_requete_evenements(id_grp).where(Evenement.id_event == id_event))
    if evenement is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Évènement introuvable.")
    return evenement


def supprimer_evenements(db: Session, ids_event: list[int]) -> None:
    """Supprime des évènements et tout ce qui en dépend (même sans ON DELETE CASCADE)."""
    if not ids_event:
        return
    db.execute(Participation.__table__.delete().where(Participation.id_event.in_(ids_event)))
    db.execute(
        EvenementEquipement.__table__.delete().where(EvenementEquipement.id_event.in_(ids_event))
    )
    db.execute(GroupeEvenement.__table__.delete().where(GroupeEvenement.id_event.in_(ids_event)))
    db.execute(Evenement.__table__.delete().where(Evenement.id_event.in_(ids_event)))


def oublier_reponses(db: Session, id_user: int, id_grp: int) -> None:
    """Retire les réponses d'un musicien aux évènements d'un groupe qu'il quitte."""
    ids = select(GroupeEvenement.id_event).where(GroupeEvenement.id_grp == id_grp)
    db.execute(
        Participation.__table__.delete().where(
            Participation.id_user == id_user, Participation.id_event.in_(ids)
        )
    )


# --- Routes -------------------------------------------------------------------


@router.get("/evenements", response_model=list[EvenementOut])
def lister_evenements(
    id_grp: int,
    membership: Membership,
    db: DbSession,
    tous: Annotated[bool, Query(description="Inclure les évènements passés")] = False,
) -> list[EvenementOut]:
    requete = _requete_evenements(id_grp)
    if not tous:
        requete = requete.where(_filtre_a_venir(date.today()))
    evenements = list(db.scalars(requete))
    return _sortie(db, id_grp, evenements, membership.id_user)


@router.post("/evenements", response_model=EvenementOut, status_code=status.HTTP_201_CREATED)
def creer_evenement(
    id_grp: int, data: EvenementIn, membership: GestionnaireMembership, db: DbSession
) -> EvenementOut:
    if (data.date_fin or data.date_debut) < date.today():
        raise HTTPException(
            422, "Cette date est déjà passée."
        )
    titre = data.titre or (
        f"{LIBELLES[data.type]} à {data.lieu}" if data.lieu else LIBELLES[data.type]
    )
    evenement = Evenement(
        titre_event=titre[:255],
        type=data.type,
        date_event=data.date_debut,
        date_fin_event=data.date_fin,
        heure_debut_event=data.heure_debut,
        heure_fin_event=data.heure_fin,
        lieu_event=data.lieu,
    )
    db.add(evenement)
    db.flush()
    db.add(GroupeEvenement(id_grp=id_grp, id_event=evenement.id_event))
    db.commit()
    db.refresh(evenement)
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]


@router.delete("/evenements/{id_event}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_evenement(
    id_grp: int, id_event: int, _membership: GestionnaireMembership, db: DbSession
) -> Response:
    evenement = _get_evenement(db, id_grp, id_event)
    autres_groupes = db.scalar(
        select(func.count())
        .select_from(GroupeEvenement)
        .where(GroupeEvenement.id_event == id_event, GroupeEvenement.id_grp != id_grp)
    )
    if autres_groupes:
        # Évènement partagé avec un autre groupe : on le retire seulement de celui-ci.
        db.execute(
            GroupeEvenement.__table__.delete().where(
                GroupeEvenement.id_event == id_event, GroupeEvenement.id_grp == id_grp
            )
        )
    else:
        supprimer_evenements(db, [evenement.id_event])
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/evenements/{id_event}/participation", response_model=EvenementOut)
def repondre(
    id_grp: int, id_event: int, data: ParticipationIn, membership: Membership, db: DbSession
) -> EvenementOut:
    evenement = _get_evenement(db, id_grp, id_event)
    participation = db.get(Participation, (membership.id_user, id_event))
    if participation is None:
        db.add(Participation(id_user=membership.id_user, id_event=id_event, reponse=data.reponse))
    else:
        participation.reponse = data.reponse
    db.commit()
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]
