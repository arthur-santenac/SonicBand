"""Rappels automatiques avant les évènements.

Une tâche de fond passe tous les quarts d'heure (un seul worker, comme le temps réel) :
- trois jours avant au plus tôt : les musiciens qui n'ont pas encore répondu ;
- la veille : ceux qui viennent.
Chaque rappel est enregistré une seule fois, même si l'application redémarre.
"""

import asyncio
import logging
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import Engine, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend import courriel
from backend.horloge import maintenant_local
from backend.models import (
    Evenement,
    Groupe,
    GroupeEvenement,
    Notification,
    Participation,
    Utilisateur,
    UtilisateurGroupe,
)
from backend.temps_reel import destinataires_du_groupe, diffuseur

journal = logging.getLogger(__name__)

SANS_REPONSE = "sans_reponse"
VEILLE = "veille"
RELANCE = "relance"

INTERVALLE = 15 * 60
JOURS_SANS_REPONSE = 3
HEURES_D_ENVOI = range(9, 21)  # pas de rappel la nuit
NB_MAX_EMAILS_PAR_JOUR = 10  # au-delà, le rappel reste dans la boîte de réception
DELAI_ENTRE_RELANCES = timedelta(hours=12)


@dataclass(frozen=True)
class Message:
    destinataire: str
    sujet: str
    texte: str


def _concernes():
    """Chaque membre des groupes de chaque évènement, avec sa réponse s'il en a une."""
    return (
        select(UtilisateurGroupe.id_user, Evenement.id_event, Groupe.id_grp)
        .select_from(Evenement)
        .join(GroupeEvenement, GroupeEvenement.id_event == Evenement.id_event)
        .join(Groupe, Groupe.id_grp == GroupeEvenement.id_grp)
        .join(UtilisateurGroupe, UtilisateurGroupe.id_grp == Groupe.id_grp)
        .outerjoin(
            Participation,
            (Participation.id_event == Evenement.id_event)
            & (Participation.id_user == UtilisateurGroupe.id_user),
        )
    )


def _enregistrer(
    db: Session, type_notif: str, concernes: Iterable[tuple[int, int, int]]
) -> list[tuple[int, int, int]]:
    """Crée les notifications qui n'existent pas encore, et renvoie celles-là."""
    nouvelles = []
    for id_user, id_event, id_grp in concernes:
        requete = insert(Notification).values(
            id_user=id_user, id_event=id_event, type_notif=type_notif
        )
        if type_notif == RELANCE:
            # Une relance plus ancienne est remplacée : elle redevient non lue.
            requete = requete.on_conflict_do_update(
                index_elements=["id_user", "id_event", "type_notif"],
                set_={"lue": False, "date_notif": func.now()},
                where=Notification.date_notif < func.now() - DELAI_ENTRE_RELANCES,
            )
        else:
            requete = requete.on_conflict_do_nothing()
        if db.scalar(requete.returning(Notification.id_notif)) is not None:
            nouvelles.append((id_user, id_event, id_grp))
    return nouvelles


def _nb_recentes(db: Session, id_user: int) -> int:
    return db.scalar(
        select(func.count()).where(
            Notification.id_user == id_user,
            Notification.date_notif > func.now() - timedelta(days=1),
        )
    )


def _messages(
    db: Session, type_notif: str, nouvelles: list[tuple[int, int, int]]
) -> list[Message]:
    """E-mails pour les musiciens qui ont demandé à en recevoir."""
    messages = []
    nouvelles_par_user = Counter(id_user for id_user, _, _ in nouvelles)
    restants = {
        id_user: NB_MAX_EMAILS_PAR_JOUR - (_nb_recentes(db, id_user) - nb)
        for id_user, nb in nouvelles_par_user.items()
    }
    for id_user, id_event, id_grp in nouvelles:
        user = db.get(Utilisateur, id_user)
        if not user.rappels_email or restants[id_user] <= 0:
            continue
        restants[id_user] -= 1
        evenement, groupe = db.get(Evenement, id_event), db.get(Groupe, id_grp)
        quoi = f"{evenement.titre_event} ({groupe.nom_grp})"
        quand = f"le {evenement.date_event:%d/%m/%Y}"
        if evenement.heure_debut_event:
            quand += f" à {evenement.heure_debut_event:%Hh%M}"
        if type_notif == VEILLE:
            sujet, suite = f"Demain : {quoi}", "À demain !"
        else:
            sujet = f"Tu viens ? {quoi}"
            suite = (
                "Tu n'as pas encore répondu : ouvre SonicBand pour dire si tu viens."
            )
        lieu = f"\nLieu : {evenement.lieu_event}" if evenement.lieu_event else ""
        # Un retour à la ligne est interdit dans le sujet d'un e-mail.
        sujet = " ".join(sujet.split())
        messages.append(
            Message(
                user.email_user,
                sujet,
                f"{quoi}, {quand}.{lieu}\n\n{suite}\n\n"
                "Pour ne plus recevoir ces e-mails, va dans les paramètres.",
            )
        )
    return messages


def envoyer_messages(messages: list[Message]) -> None:
    for message in messages:
        courriel.envoyer(message.destinataire, message.sujet, message.texte)


def creer_rappels(engine: Engine) -> set[str]:
    """Crée et envoie les rappels du moment. Renvoie le code des groupes concernés."""
    maintenant = maintenant_local()
    if maintenant.hour not in HEURES_D_ENVOI:
        return set()
    aujourd_hui = maintenant.date()
    demain = aujourd_hui + timedelta(days=1)
    with Session(engine, expire_on_commit=False) as db:
        _oublier_le_passe(db, aujourd_hui)
        a_relancer = _concernes().where(
            Evenement.date_event.between(
                demain, aujourd_hui + timedelta(days=JOURS_SANS_REPONSE)
            ),
            Participation.reponse.is_(None),
        )
        attendus = _concernes().where(
            Evenement.date_event == demain,
            Participation.reponse == "present",
        )
        ids_grp: set[int] = set()
        messages = []
        for type_notif, requete in ((SANS_REPONSE, a_relancer), (VEILLE, attendus)):
            nouvelles = _enregistrer(db, type_notif, db.execute(requete).all())
            ids_grp.update(id_grp for _, _, id_grp in nouvelles)
            messages += _messages(db, type_notif, nouvelles)
        db.commit()
        groupes = set(
            db.scalars(select(Groupe.code_grp).where(Groupe.id_grp.in_(ids_grp)))
        )
    # Après l'enregistrement : un e-mail n'est jamais envoyé deux fois.
    envoyer_messages(messages)
    return groupes


def _oublier_le_passe(db: Session, aujourd_hui: date) -> None:
    db.execute(
        delete(Notification).where(
            Notification.id_event.in_(
                select(Evenement.id_event).where(
                    func.coalesce(Evenement.date_fin_event, Evenement.date_event)
                    < aujourd_hui
                )
            )
        )
    )


def relancer(
    db: Session, id_grp: int, id_event: int, sauf: int
) -> tuple[int, list[Message]]:
    """Relance les membres qui n'ont pas répondu. Renvoie leur nombre et les e-mails."""
    sans_reponse = _concernes().where(
        Evenement.id_event == id_event,
        Groupe.id_grp == id_grp,
        Participation.reponse.is_(None),
        UtilisateurGroupe.id_user != sauf,
    )
    nouvelles = _enregistrer(db, RELANCE, db.execute(sans_reponse).all())
    messages = _messages(db, RELANCE, nouvelles)
    db.commit()
    return len(nouvelles), messages


async def tache_de_fond(engine: Engine) -> None:
    while True:
        try:
            for code_grp in await asyncio.to_thread(creer_rappels, engine):
                destinataires = await asyncio.to_thread(
                    destinataires_du_groupe, code_grp
                )
                await diffuseur.diffuser(
                    {"type": "maj", "code_grp": code_grp}, destinataires=destinataires
                )
        except Exception:
            # Base indisponible, par exemple : on réessaie au prochain passage.
            journal.exception("Les rappels n'ont pas pu être créés.")
        await asyncio.sleep(INTERVALLE)
