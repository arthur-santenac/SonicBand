"""Export calendrier (.ics) : téléchargement, et lien d'abonnement propre à chacun.

Les agendas (Google, Apple…) ne savent pas s'identifier : le lien contient donc un jeton.
Il ne donne accès qu'à ce calendrier, en lecture. Il est stocké haché, remplaçable à tout
moment et masqué dans les journaux.
"""

import hashlib
import logging
import re
import secrets
from datetime import UTC, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from backend.auth import CurrentUser
from backend.database import get_db
from backend.evenements import fin_evenement
from backend.horloge import FUSEAU, aujourd_hui
from backend.models import (
    Evenement,
    Groupe,
    GroupeEvenement,
    Participation,
    Utilisateur,
    UtilisateurGroupe,
)
from backend.schemas import DEBUT_JOURNEE, FIN_JOURNEE, LienCalendrierOut

router = APIRouter(prefix="/api", tags=["calendrier"])

DbSession = Annotated[Session, Depends(get_db)]

JOURS_PASSES = 90
REPONSES = {"present": "présent", "peut_etre": "peut-être", None: "pas encore donnée"}
JETON_DANS_CHEMIN = re.compile(r"(/api/calendrier/)[^\s?]+")


class MasquerJeton(logging.Filter):
    """Retire le jeton du lien d'abonnement des journaux d'uvicorn."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                JETON_DANS_CHEMIN.sub(r"\1***", a) if isinstance(a, str) else a
                for a in record.args
            )
        return True


logging.getLogger("uvicorn.access").addFilter(MasquerJeton())


def _hacher(jeton: str) -> str:
    # Le jeton est long et aléatoire : un simple SHA-256 suffit, sans bcrypt.
    return hashlib.sha256(jeton.encode()).hexdigest()


def _evenements(db: Session, id_user: int) -> list[tuple[Evenement, str, str | None]]:
    """Évènements de mes groupes (90 derniers jours et à venir), sauf ceux refusés."""
    lignes = db.execute(
        select(Evenement, Groupe.nom_grp, Participation.reponse)
        .join(GroupeEvenement, GroupeEvenement.id_event == Evenement.id_event)
        .join(Groupe, Groupe.id_grp == GroupeEvenement.id_grp)
        .join(UtilisateurGroupe, UtilisateurGroupe.id_grp == Groupe.id_grp)
        .outerjoin(
            Participation,
            (Participation.id_event == Evenement.id_event)
            & (Participation.id_user == id_user),
        )
        .where(
            UtilisateurGroupe.id_user == id_user,
            or_(Participation.reponse.is_(None), Participation.reponse != "absent"),
            func.coalesce(Evenement.date_fin_event, Evenement.date_event)
            >= aujourd_hui() - timedelta(days=JOURS_PASSES),
        )
        .order_by(Evenement.date_event, Evenement.id_event, Groupe.nom_grp)
    ).all()
    # Un évènement partagé par deux de mes groupes n'apparaît qu'une fois.
    uniques: dict[int, tuple[Evenement, str, str | None]] = {}
    for evenement, nom_grp, reponse in lignes:
        uniques.setdefault(evenement.id_event, (evenement, nom_grp, reponse))
    return list(uniques.values())


def _horaires(evenement: Evenement) -> tuple:
    """Début et fin : des dates si l'évènement dure toute la journée, sinon en UTC."""
    debut = evenement.heure_debut_event or DEBUT_JOURNEE
    fin = evenement.heure_fin_event or FIN_JOURNEE
    lendemain = fin_evenement(evenement) + timedelta(days=1)
    if debut == DEBUT_JOURNEE and fin == FIN_JOURNEE:
        return evenement.date_event, lendemain
    # 23:59 signifie minuit.
    fin_complete = (
        datetime.combine(lendemain, time())
        if fin == FIN_JOURNEE
        else datetime.combine(fin_evenement(evenement), fin)
    )
    return tuple(
        moment.replace(tzinfo=FUSEAU).astimezone(UTC)
        for moment in (datetime.combine(evenement.date_event, debut), fin_complete)
    )


def _fichier_ics(db: Session, id_user: int) -> Response:
    from icalendar import Calendar, Event

    calendrier = Calendar()
    calendrier.add("prodid", "-//SonicBand//FR")
    calendrier.add("version", "2.0")
    calendrier.add("x-wr-calname", "SonicBand")
    for evenement, nom_grp, reponse in _evenements(db, id_user):
        debut, fin = _horaires(evenement)
        details = [f"Ta réponse : {REPONSES[reponse]}"]
        if evenement.heure_arrivee:
            details.insert(0, f"Arrivée : {evenement.heure_arrivee:%Hh%M}")
        element = Event()
        element.add("uid", f"evenement-{evenement.id_event}@sonicband")
        element.add("dtstamp", datetime.now(UTC))
        element.add("dtstart", debut)
        element.add("dtend", fin)
        element.add("summary", f"{evenement.titre_event} ({nom_grp})")
        element.add("description", "\n".join(details))
        element.add("status", "CONFIRMED" if reponse == "present" else "TENTATIVE")
        if evenement.lieu_event:
            element.add("location", evenement.lieu_event)
        calendrier.add_component(element)
    return Response(
        calendrier.to_ical(),
        media_type="text/calendar",
        headers={
            "Content-Disposition": 'attachment; filename="sonicband.ics"',
            "Cache-Control": "private, no-store",
        },
    )


@router.get("/auth/calendrier.ics")
def telecharger(user: CurrentUser, db: DbSession) -> Response:
    return _fichier_ics(db, user.id_user)


@router.post("/auth/calendrier", response_model=LienCalendrierOut)
def creer_lien(user: CurrentUser, db: DbSession) -> LienCalendrierOut:
    """Nouveau lien d'abonnement ; l'ancien ne marche plus. Il n'est montré qu'ici."""
    jeton = secrets.token_urlsafe(32)
    _enregistrer(db, user.id_user, _hacher(jeton))
    return LienCalendrierOut(chemin=f"/api/calendrier/{jeton}.ics")


@router.delete("/auth/calendrier", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_lien(user: CurrentUser, db: DbSession) -> None:
    _enregistrer(db, user.id_user, None)


def _enregistrer(db: Session, id_user: int, jeton_hash: str | None) -> None:
    db.execute(
        update(Utilisateur)
        .where(Utilisateur.id_user == id_user)
        .values(calendrier_hash=jeton_hash)
    )
    db.commit()


@router.get("/calendrier/{jeton}.ics")
def abonnement(jeton: str, db: DbSession) -> Response:
    id_user = db.scalar(
        select(Utilisateur.id_user).where(Utilisateur.calendrier_hash == _hacher(jeton))
    )
    if id_user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Calendrier introuvable.")
    return _fichier_ics(db, id_user)
