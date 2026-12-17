"""Suggestion de dates : les créneaux où le plus de musiciens du groupe sont libres."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.disponibilites import (
    MINUTES_JOUR,
    jours_occupes,
    libres_par_jour,
    lundi,
    soustraire,
)
from backend.horloge import maintenant_local
from backend.models import Evenement, GroupeEvenement, Utilisateur, UtilisateurGroupe
from backend.permissions import Membership
from backend.schemas import MusicienOut, SuggestionOut

router = APIRouter(prefix="/api/groupes/{id_grp}", tags=["disponibilités"])

NB_JOURS = 28
NB_SUGGESTIONS = 3
# Aucune proposition la nuit. À nombre égal, l'heure la plus proche de 19h est choisie.
DEBUT_PROPOSE = 8 * 60
HEURE_PREFEREE = 19 * 60

Plages = list[tuple[int, int]]


def _fusionner(plages: Plages) -> Plages:
    """Réunit les plages qui se touchent : 18h-20h et 20h-22h font 18h-22h."""
    reunies: Plages = []
    for debut, fin in sorted(plages):
        if reunies and debut <= reunies[-1][1]:
            reunies[-1] = (reunies[-1][0], max(fin, reunies[-1][1]))
        else:
            reunies.append((debut, fin))
    return reunies


def meilleur_creneau(
    libres: dict[int, Plages], duree: int
) -> tuple[int, list[int]] | None:
    """Début (en minutes) du créneau qui convient au plus de membres, et ces membres."""
    plages = {
        membre: [p for p in _fusionner(liste) if p[1] - p[0] >= duree]
        for membre, liste in libres.items()
    }
    debuts = {HEURE_PREFEREE}
    for liste in plages.values():
        for debut, fin in liste:
            debuts.update((debut, fin - duree))
    choix = [
        (
            debut,
            sorted(m for m, liste in plages.items() if _contient(liste, debut, duree)),
        )
        for debut in debuts
    ]
    choix = [c for c in choix if c[1]]
    if not choix:
        return None
    return min(choix, key=lambda c: (-len(c[1]), abs(c[0] - HEURE_PREFEREE), c[0]))


def _contient(plages: Plages, debut: int, duree: int) -> bool:
    return any(a <= debut and debut + duree <= b for a, b in plages)


def _occupe_par_le_groupe(
    db: Session, id_grp: int, debut: date, fin: date
) -> dict[date, Plages]:
    evenements = db.scalars(
        select(Evenement)
        .join(GroupeEvenement, GroupeEvenement.id_event == Evenement.id_event)
        .where(
            GroupeEvenement.id_grp == id_grp,
            Evenement.date_event <= fin,
            func.coalesce(Evenement.date_fin_event, Evenement.date_event) >= debut,
        )
    )
    occupe: dict[date, Plages] = {}
    for evenement in evenements:
        for jour, a, b in jours_occupes(evenement, debut, fin):
            occupe.setdefault(jour, []).append((a, b))
    return occupe


def _hhmm(minutes: int) -> str:
    minutes = min(minutes, MINUTES_JOUR - 1)  # minuit s'écrit 23:59
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


@router.get("/disponibilites/suggestions", response_model=list[SuggestionOut])
def suggerer_dates(
    id_grp: int,
    _membership: Membership,
    db: Annotated[Session, Depends(get_db)],
    duree: Annotated[int, Query(ge=30, le=720, description="En minutes")] = 180,
) -> list[SuggestionOut]:
    """Trois créneaux des quatre prochaines semaines, chacun un jour différent."""
    membres = {
        id_user: MusicienOut(id_user=id_user, nom_user=nom)
        for id_user, nom in db.execute(
            select(Utilisateur.id_user, Utilisateur.nom_user)
            .join(UtilisateurGroupe, UtilisateurGroupe.id_user == Utilisateur.id_user)
            .where(UtilisateurGroupe.id_grp == id_grp)
        )
    }
    maintenant = maintenant_local()
    premier = maintenant.date()
    dernier = premier + timedelta(days=NB_JOURS - 1)
    occupe = _occupe_par_le_groupe(db, id_grp, premier, dernier)
    # Le reste de la journée d'aujourd'hui, arrondi au quart d'heure suivant.
    passe = (maintenant.hour * 60 + maintenant.minute) // 15 * 15 + 15
    occupe.setdefault(premier, []).append((0, passe))

    trouves = []
    semaine = lundi(premier)
    while semaine <= dernier:
        for jour, libres in libres_par_jour(db, list(membres), semaine).items():
            if not premier <= jour <= dernier:
                continue
            exclus = [(0, DEBUT_PROPOSE), *occupe.get(jour, [])]
            choix = meilleur_creneau(
                {m: soustraire(_fusionner(p), exclus) for m, p in libres.items()}, duree
            )
            if choix is not None:
                trouves.append((jour, *choix))
        semaine += timedelta(days=7)

    trouves.sort(key=lambda t: (-len(t[2]), t[0]))
    return [
        SuggestionOut(
            date=jour,
            heure_debut=_hhmm(debut),
            heure_fin=_hhmm(debut + duree),
            disponibles=[membres[i] for i in ids],
            nb_membres=len(membres),
        )
        for jour, debut, ids in trouves[:NB_SUGGESTIONS]
    ]
