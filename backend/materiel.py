"""Matériel à emporter à un évènement : liste, qui l'apporte, ce qui est chargé."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.activite import noter
from backend.database import get_db
from backend.evenements import get_evenement
from backend.models import (
    Equipement,
    EvenementEquipement,
    Groupe,
    GroupeEquipement,
    Utilisateur,
    UtilisateurEquipement,
    UtilisateurGroupe,
)
from backend.permissions import GESTIONNAIRES, GestionnaireMembership, Membership
from backend.schemas import MaterielAjoutIn, MaterielOut, MaterielUpdate, MusicienOut

router = APIRouter(prefix="/api/groupes/{id_grp}", tags=["évènements"])

DbSession = Annotated[Session, Depends(get_db)]


def _materiel(db: Session, id_grp: int, id_event: int) -> list[MaterielOut]:
    groupe = db.get(Groupe, id_grp)
    lignes = db.execute(
        select(Equipement, EvenementEquipement, Utilisateur.nom_user)
        .join(
            EvenementEquipement,
            EvenementEquipement.id_equipement == Equipement.id_equipement,
        )
        .outerjoin(Utilisateur, Utilisateur.id_user == EvenementEquipement.apporte_par)
        .where(EvenementEquipement.id_event == id_event)
    ).all()
    ids = [e.id_equipement for e, _, _ in lignes]
    du_groupe = set(
        db.scalars(
            select(GroupeEquipement.id_equipement).where(
                GroupeEquipement.id_grp == id_grp,
                GroupeEquipement.id_equipement.in_(ids),
            )
        )
    )
    proprietaires: dict[int, list[str]] = {i: [] for i in ids}
    for id_equipement, nom in db.execute(
        select(UtilisateurEquipement.id_equipement, Utilisateur.nom_user)
        .join(Utilisateur, Utilisateur.id_user == UtilisateurEquipement.id_user)
        .where(UtilisateurEquipement.id_equipement.in_(ids))
        .order_by(Utilisateur.nom_user)
    ):
        proprietaires[id_equipement].append(nom)
    sortie = [
        MaterielOut(
            id_equipement=e.id_equipement,
            nom_equipement=e.nom_equipement,
            proprietaire=(
                f"{groupe.nom_grp} (groupe)"
                if e.id_equipement in du_groupe
                else ", ".join(proprietaires[e.id_equipement]) or None
            ),
            est_equipement_groupe=e.id_equipement in du_groupe,
            charge=ligne.charge,
            apporte_par=(
                MusicienOut(id_user=ligne.apporte_par, nom_user=nom) if nom else None
            ),
        )
        for e, ligne, nom in lignes
    ]
    return sorted(
        sortie,
        key=lambda m: (
            m.est_equipement_groupe,
            (m.proprietaire or "").lower(),
            m.nom_equipement.lower(),
        ),
    )


def _equipement_disponible(db: Session, id_grp: int, id_equipement: int) -> bool:
    """Matériel du groupe, ou matériel personnel d'un membre du groupe."""
    du_groupe = db.get(GroupeEquipement, (id_grp, id_equipement)) is not None
    if du_groupe:
        return True
    return (
        db.scalar(
            select(UtilisateurEquipement.id_equipement)
            .join(
                UtilisateurGroupe,
                UtilisateurGroupe.id_user == UtilisateurEquipement.id_user,
            )
            .where(
                UtilisateurGroupe.id_grp == id_grp,
                UtilisateurEquipement.id_equipement == id_equipement,
            )
            .limit(1)
        )
        is not None
    )


@router.get("/evenements/{id_event}/materiel", response_model=list[MaterielOut])
def lire_materiel(
    id_grp: int, id_event: int, _membership: Membership, db: DbSession
) -> list[MaterielOut]:
    get_evenement(db, id_grp, id_event)
    return _materiel(db, id_grp, id_event)


@router.post(
    "/evenements/{id_event}/materiel",
    response_model=list[MaterielOut],
    status_code=status.HTTP_201_CREATED,
)
def ajouter_materiel(
    id_grp: int,
    id_event: int,
    data: MaterielAjoutIn,
    membership: GestionnaireMembership,
    db: DbSession,
) -> list[MaterielOut]:
    evenement = get_evenement(db, id_grp, id_event)
    if not _equipement_disponible(db, id_grp, data.id_equipement):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Cet équipement n'appartient ni au groupe ni à l'un de ses membres.",
        )
    if db.get(EvenementEquipement, (id_event, data.id_equipement)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ce matériel est déjà prévu.")
    db.add(EvenementEquipement(id_event=id_event, id_equipement=data.id_equipement))
    noter(db, id_grp, membership.id_user, "materiel_modifie", evenement.titre_event)
    db.commit()
    return _materiel(db, id_grp, id_event)


def _get_ligne(db: Session, id_event: int, id_equipement: int) -> EvenementEquipement:
    ligne = db.scalar(
        select(EvenementEquipement)
        .where(
            EvenementEquipement.id_event == id_event,
            EvenementEquipement.id_equipement == id_equipement,
        )
        .with_for_update()
    )
    if ligne is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ce matériel n'est pas prévu.")
    return ligne


@router.patch(
    "/evenements/{id_event}/materiel/{id_equipement}", response_model=list[MaterielOut]
)
def cocher_materiel(
    id_grp: int,
    id_event: int,
    id_equipement: int,
    data: MaterielUpdate,
    membership: Membership,
    db: DbSession,
) -> list[MaterielOut]:
    """Coche « chargé » (tout membre) ou dit qui apporte le matériel.

    Un membre ne peut que se proposer ou se retirer ; un admin désigne n'importe qui.
    """
    evenement = get_evenement(db, id_grp, id_event)
    ligne = _get_ligne(db, id_event, id_equipement)
    if "apporte_par" in data.model_fields_set:
        if membership.role not in GESTIONNAIRES and not (
            {data.apporte_par, ligne.apporte_par} <= {None, membership.id_user}
        ):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "Seul un admin peut changer ce que les autres apportent.",
            )
        if (
            data.apporte_par is not None
            and db.get(UtilisateurGroupe, (data.apporte_par, id_grp)) is None
        ):
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, "Ce musicien ne fait pas partie du groupe."
            )
        ligne.apporte_par = data.apporte_par
    if data.charge is not None:
        ligne.charge = data.charge
    noter(db, id_grp, membership.id_user, "materiel_modifie", evenement.titre_event)
    db.commit()
    return _materiel(db, id_grp, id_event)


@router.delete(
    "/evenements/{id_event}/materiel/{id_equipement}", response_model=list[MaterielOut]
)
def retirer_materiel(
    id_grp: int,
    id_event: int,
    id_equipement: int,
    membership: GestionnaireMembership,
    db: DbSession,
) -> list[MaterielOut]:
    evenement = get_evenement(db, id_grp, id_event)
    db.delete(_get_ligne(db, id_event, id_equipement))
    noter(db, id_grp, membership.id_user, "materiel_modifie", evenement.titre_event)
    db.commit()
    return _materiel(db, id_grp, id_event)
