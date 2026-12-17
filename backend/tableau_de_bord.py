"""Tableau de bord de l'accueil : mes prochaines dates, tous groupes confondus."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth import CurrentUser
from backend.database import get_db
from backend.evenements import REPETITION, filtre_a_venir, fin_evenement
from backend.models import (
    Equipement,
    Evenement,
    EvenementEquipement,
    Groupe,
    GroupeEvenement,
    Participation,
    UtilisateurGroupe,
)
from backend.schemas import (
    DEBUT_JOURNEE,
    FIN_JOURNEE,
    DateTableauOut,
    MaterielTableauOut,
    TableauDeBordOut,
)

router = APIRouter(prefix="/api", tags=["tableau de bord"])
DbSession = Annotated[Session, Depends(get_db)]

NB_PROCHAINES = 5
NB_A_REPONDRE = 10


def _date_out(evenement: Evenement, groupe: Groupe, reponse: str | None):
    debut = evenement.heure_debut_event or DEBUT_JOURNEE
    fin = evenement.heure_fin_event or FIN_JOURNEE
    return DateTableauOut(
        id_grp=groupe.id_grp,
        nom_grp=groupe.nom_grp,
        id_event=evenement.id_event,
        titre=evenement.titre_event,
        type=evenement.type or REPETITION,
        date_debut=evenement.date_event,
        date_fin=fin_evenement(evenement),
        heure_debut=debut.strftime("%H:%M"),
        heure_fin=fin.strftime("%H:%M"),
        toute_journee=debut == DEBUT_JOURNEE and fin == FIN_JOURNEE,
        lieu=evenement.lieu_event,
        ma_reponse=reponse,
    )


@router.get("/tableau-de-bord", response_model=TableauDeBordOut)
def tableau_de_bord(user: CurrentUser, db: DbSession) -> TableauDeBordOut:
    mes_groupes = select(UtilisateurGroupe.id_grp).where(
        UtilisateurGroupe.id_user == user.id_user
    )
    lignes = db.execute(
        select(Evenement, Groupe)
        .join(GroupeEvenement, GroupeEvenement.id_event == Evenement.id_event)
        .join(Groupe, Groupe.id_grp == GroupeEvenement.id_grp)
        .where(GroupeEvenement.id_grp.in_(mes_groupes), filtre_a_venir())
        .order_by(
            Evenement.date_event,
            Evenement.heure_debut_event,
            Evenement.id_event,
            Groupe.nom_grp,
        )
    ).all()
    # Un évènement partagé entre deux de mes groupes n'apparaît qu'une fois.
    evenements: dict[int, tuple[Evenement, Groupe]] = {}
    for evenement, groupe in lignes:
        evenements.setdefault(evenement.id_event, (evenement, groupe))
    reponses = dict(
        db.execute(
            select(Participation.id_event, Participation.reponse).where(
                Participation.id_user == user.id_user,
                Participation.id_event.in_(list(evenements)),
            )
        ).all()
    )
    dates = [_date_out(e, g, reponses.get(e.id_event)) for e, g in evenements.values()]

    a_apporter = []
    for equipement, ligne in db.execute(
        select(Equipement, EvenementEquipement)
        .join(
            EvenementEquipement,
            EvenementEquipement.id_equipement == Equipement.id_equipement,
        )
        .where(
            EvenementEquipement.apporte_par == user.id_user,
            EvenementEquipement.id_event.in_(list(evenements)),
        )
        .order_by(Equipement.nom_equipement)
    ):
        evenement, groupe = evenements[ligne.id_event]
        a_apporter.append(
            MaterielTableauOut(
                id_equipement=equipement.id_equipement,
                nom_equipement=equipement.nom_equipement,
                charge=ligne.charge,
                evenement=_date_out(evenement, groupe, reponses.get(ligne.id_event)),
            )
        )
    a_apporter.sort(key=lambda m: (m.evenement.date_debut, m.evenement.heure_debut))

    return TableauDeBordOut(
        prochaines=dates[:NB_PROCHAINES],
        a_repondre=[d for d in dates if d.ma_reponse is None][:NB_A_REPONDRE],
        a_apporter=a_apporter,
    )
