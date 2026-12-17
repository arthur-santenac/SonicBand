from collections.abc import Collection
from datetime import date, time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (
    Equipement,
    Evenement,
    EvenementEquipement,
    EvenementInfo,
    EvenementMorceau,
    Groupe,
    GroupeEquipement,
    GroupeEvenement,
    Morceau,
    Participation,
    Repertoire,
    RepertoireMorceau,
    Utilisateur,
    UtilisateurEquipement,
    UtilisateurGroupe,
)
from backend.permissions import GestionnaireMembership, Membership
from backend.schemas import (
    DEBUT_JOURNEE,
    FIN_JOURNEE,
    EvenementIn,
    EvenementOut,
    EvenementUpdate,
    InfoEvenementIn,
    InfoEvenementOut,
    MaterielAjoutIn,
    MaterielOut,
    MusicienOut,
    ParticipationIn,
    ProchainEvenementOut,
    ReponseOut,
    SetlistAjoutIn,
    SetlistMorceauOut,
    SetlistOrdreIn,
)

router = APIRouter(prefix="/api/groupes/{id_grp}", tags=["évènements"])

DbSession = Annotated[Session, Depends(get_db)]

REPETITION = "repetition"
CONCERT = "concert"
AUTRE = "autre"
LIBELLES = {REPETITION: "Répétition", CONCERT: "Concert"}


def titre_auto(type_event: str, lieu: str | None) -> str:
    """Titre d'une répétition ou d'un concert : « Concert à La Cave »."""
    libelle = LIBELLES.get(type_event, "Événement")
    return (f"{libelle} à {lieu}" if lieu else libelle)[:255]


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
    evenement = db.scalar(
        _requete_evenements(id_grp).where(_filtre_a_venir(date.today())).limit(1)
    )
    if evenement is None:
        return None
    return ProchainEvenementOut(
        id_event=evenement.id_event,
        type=evenement.type or REPETITION,
        titre=evenement.titre_event,
        date_debut=evenement.date_event,
    )


def _hhmm(valeur: time | None, defaut: time) -> str:
    return (valeur or defaut).strftime("%H:%M")


def _evenement_out(
    evenement: Evenement,
    membres: list[MusicienOut],
    reponses: dict[int, Participation],
    moi: int,
    nb_morceaux: int = 0,
    nb_equipements: int = 0,
    infos: list[InfoEvenementOut] | None = None,
) -> EvenementOut:

    def ont_repondu(reponse: str) -> list[ReponseOut]:
        return [
            ReponseOut(
                id_user=m.id_user, nom_user=m.nom_user, commentaire=p.commentaire
            )
            for m in membres
            if (p := reponses.get(m.id_user)) is not None and p.reponse == reponse
        ]

    la_mienne = reponses.get(moi)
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
        presents=ont_repondu("present"),
        peut_etre=ont_repondu("peut_etre"),
        absents=ont_repondu("absent"),
        sans_reponse=sans_reponse,
        ma_reponse=la_mienne.reponse if la_mienne else None,
        mon_commentaire=la_mienne.commentaire if la_mienne else None,
        heure_arrivee=(
            evenement.heure_arrivee.strftime("%H:%M")
            if evenement.heure_arrivee
            else None
        ),
        infos=infos or [],
        nb_morceaux=nb_morceaux,
        nb_equipements=nb_equipements,
        id_serie=evenement.id_serie,
        etat=evenement.etat_event,
        duree_visee=evenement.duree_visee,
    )


def _membres(db: Session, id_grp: int) -> list[MusicienOut]:
    rows = db.execute(
        select(Utilisateur.id_user, Utilisateur.nom_user)
        .join(UtilisateurGroupe, UtilisateurGroupe.id_user == Utilisateur.id_user)
        .where(UtilisateurGroupe.id_grp == id_grp)
        .order_by(Utilisateur.nom_user, Utilisateur.id_user)
    ).all()
    return [MusicienOut(id_user=i, nom_user=n) for i, n in rows]


def _reponses(db: Session, ids_event: list[int]) -> dict[int, dict[int, Participation]]:
    par_event: dict[int, dict[int, Participation]] = {i: {} for i in ids_event}
    if ids_event:
        for p in db.scalars(
            select(Participation).where(Participation.id_event.in_(ids_event))
        ):
            par_event[p.id_event][p.id_user] = p
    return par_event


def _compter_par_event(db: Session, colonne, ids_event: list[int]) -> dict[int, int]:
    if not ids_event:
        return {}
    rows = db.execute(
        select(colonne, func.count()).where(colonne.in_(ids_event)).group_by(colonne)
    ).all()
    return dict(rows)


def _infos(db: Session, ids_event: list[int]) -> dict[int, list[InfoEvenementOut]]:
    par_event: dict[int, list[InfoEvenementOut]] = {}
    if ids_event:
        for info in db.scalars(
            select(EvenementInfo)
            .where(EvenementInfo.id_event.in_(ids_event))
            .order_by(EvenementInfo.id_info)
        ):
            par_event.setdefault(info.id_event, []).append(
                InfoEvenementOut(
                    id_info=info.id_info,
                    titre=info.titre_info,
                    description=info.description_info,
                )
            )
    return par_event


def _sortie(
    db: Session, id_grp: int, evenements: list[Evenement], moi: int
) -> list[EvenementOut]:
    membres = _membres(db, id_grp)
    ids_membres = {m.id_user for m in membres}
    ids_event = [e.id_event for e in evenements]
    reponses = _reponses(db, ids_event)
    nb_morceaux = _compter_par_event(db, EvenementMorceau.id_event, ids_event)
    nb_equipements = _compter_par_event(db, EvenementEquipement.id_event, ids_event)
    infos = _infos(db, ids_event)
    return [
        _evenement_out(
            e,
            membres,
            {u: r for u, r in reponses[e.id_event].items() if u in ids_membres},
            moi,
            nb_morceaux.get(e.id_event, 0),
            nb_equipements.get(e.id_event, 0),
            infos.get(e.id_event, []),
        )
        for e in evenements
    ]


def _get_evenement(db: Session, id_grp: int, id_event: int) -> Evenement:
    evenement = db.scalar(
        _requete_evenements(id_grp).where(Evenement.id_event == id_event)
    )
    if evenement is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Évènement introuvable.")
    return evenement


def supprimer_evenements(db: Session, ids_event: Collection[int]) -> None:
    """Supprime des évènements ; la base supprime en cascade tout ce qui en dépend."""
    if ids_event:
        db.execute(delete(Evenement).where(Evenement.id_event.in_(ids_event)))


def oublier_membre(db: Session, id_user: int, id_grp: int) -> None:
    """Un musicien quitte le groupe (ou en est retiré).

    On efface ses réponses aux évènements du groupe, et son matériel personnel des
    listes de matériel de ces évènements (sauf s'il appartient aussi au groupe).
    """
    ids_event = select(GroupeEvenement.id_event).where(GroupeEvenement.id_grp == id_grp)
    db.execute(
        Participation.__table__.delete().where(
            Participation.id_user == id_user, Participation.id_event.in_(ids_event)
        )
    )
    ses_equipements = select(UtilisateurEquipement.id_equipement).where(
        UtilisateurEquipement.id_user == id_user
    )
    du_groupe = select(GroupeEquipement.id_equipement).where(
        GroupeEquipement.id_grp == id_grp
    )
    db.execute(
        EvenementEquipement.__table__.delete().where(
            EvenementEquipement.id_event.in_(ids_event),
            EvenementEquipement.id_equipement.in_(ses_equipements),
            EvenementEquipement.id_equipement.not_in(du_groupe),
        )
    )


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


@router.post(
    "/evenements", response_model=EvenementOut, status_code=status.HTTP_201_CREATED
)
def creer_evenement(
    id_grp: int, data: EvenementIn, membership: GestionnaireMembership, db: DbSession
) -> EvenementOut:
    if (data.date_fin or data.date_debut) < date.today():
        raise HTTPException(422, "Cette date est déjà passée.")
    titre = (
        data.titre
        if data.type == AUTRE
        else (data.titre or titre_auto(data.type, data.lieu))
    )
    dates = [
        Evenement(
            titre_event=titre[:255],
            type=data.type,
            date_event=data.date_debut + decalage,
            date_fin_event=data.date_fin and data.date_fin + decalage,
            heure_debut_event=data.heure_debut,
            heure_fin_event=data.heure_fin,
            lieu_event=data.lieu,
        )
        for decalage in data.decalages()
    ]
    db.add_all(dates)
    db.flush()
    for evenement in dates:
        db.add(GroupeEvenement(id_grp=id_grp, id_event=evenement.id_event))
        if len(dates) > 1:
            evenement.id_serie = dates[0].id_event
    db.commit()
    return _sortie(db, id_grp, dates[:1], membership.id_user)[0]


@router.get("/evenements/{id_event}", response_model=EvenementOut)
def detail_evenement(
    id_grp: int, id_event: int, membership: Membership, db: DbSession
) -> EvenementOut:
    evenement = _get_evenement(db, id_grp, id_event)
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]


@router.patch("/evenements/{id_event}", response_model=EvenementOut)
def modifier_evenement(
    id_grp: int,
    id_event: int,
    data: EvenementUpdate,
    membership: GestionnaireMembership,
    db: DbSession,
) -> EvenementOut:
    """Modifie une seule date : horaires, heure d'arrivée, lieu ou nom (évènement « autre »)."""
    evenement = _get_evenement(db, id_grp, id_event)
    envoyes = data.model_fields_set

    if "heure_arrivee" in envoyes:
        evenement.heure_arrivee = data.heure_arrivee

    if "etat" in envoyes:
        if evenement.type != CONCERT:
            raise HTTPException(422, "Seul un concert a un état d'avancement.")
        evenement.etat_event = data.etat

    if "duree_visee" in envoyes:
        evenement.duree_visee = data.duree_visee

    if "lieu" in envoyes:
        evenement.lieu_event = data.lieu
    if (evenement.type or REPETITION) == AUTRE:
        if "titre" in envoyes:
            if not data.titre:
                raise HTTPException(422, "Donne un nom à l'événement.")
            evenement.titre_event = data.titre
    elif "lieu" in envoyes:
        evenement.titre_event = titre_auto(
            evenement.type or REPETITION, evenement.lieu_event
        )

    if data.toute_journee:
        evenement.heure_debut_event, evenement.heure_fin_event = (
            DEBUT_JOURNEE,
            FIN_JOURNEE,
        )
    else:
        if "heure_debut" in envoyes:
            evenement.heure_debut_event = data.heure_debut
        if "heure_fin" in envoyes:
            evenement.heure_fin_event = data.heure_fin
        debut = evenement.heure_debut_event or DEBUT_JOURNEE
        fin = evenement.heure_fin_event or FIN_JOURNEE
        if (
            data.toute_journee is False
            and debut == DEBUT_JOURNEE
            and fin == FIN_JOURNEE
        ):
            raise HTTPException(422, "Choisis l'heure de début et de fin.")
        un_seul_jour = _fin(evenement) == evenement.date_event
        if un_seul_jour and fin <= debut:
            raise HTTPException(422, "L'heure de fin doit être après l'heure de début.")

    db.commit()
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]


@router.delete("/evenements/{id_event}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_evenement(
    id_grp: int,
    id_event: int,
    _membership: GestionnaireMembership,
    db: DbSession,
    suivants: Annotated[
        bool, Query(description="Supprimer aussi les dates suivantes de la série")
    ] = False,
) -> Response:
    evenement = _get_evenement(db, id_grp, id_event)
    ids = {id_event}
    if suivants and evenement.id_serie is not None:
        ids.update(
            e.id_event
            for e in db.scalars(
                _requete_evenements(id_grp).where(
                    Evenement.id_serie == evenement.id_serie,
                    Evenement.date_event >= evenement.date_event,
                )
            )
        )
    db.execute(
        delete(GroupeEvenement).where(
            GroupeEvenement.id_event.in_(ids), GroupeEvenement.id_grp == id_grp
        )
    )
    # Un évènement partagé avec un autre groupe y reste.
    partages = set(
        db.scalars(
            select(GroupeEvenement.id_event).where(GroupeEvenement.id_event.in_(ids))
        )
    )
    supprimer_evenements(db, ids - partages)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/evenements/{id_event}/participation", response_model=EvenementOut)
def repondre(
    id_grp: int,
    id_event: int,
    data: ParticipationIn,
    membership: Membership,
    db: DbSession,
) -> EvenementOut:
    evenement = _get_evenement(db, id_grp, id_event)
    participation = db.get(Participation, (membership.id_user, id_event))
    if participation is None:
        participation = Participation(id_user=membership.id_user, id_event=id_event)
        db.add(participation)
    # Le commentaire explique une réponse : il ne survit pas à un changement de réponse.
    if "commentaire" in data.model_fields_set or participation.reponse != data.reponse:
        participation.commentaire = data.commentaire
    participation.reponse = data.reponse
    db.commit()
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]


def _get_info(db: Session, id_event: int, id_info: int) -> EvenementInfo:
    info = db.get(EvenementInfo, id_info)
    if info is None or info.id_event != id_event:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Info introuvable.")
    return info


@router.post(
    "/evenements/{id_event}/infos",
    response_model=EvenementOut,
    status_code=status.HTTP_201_CREATED,
)
def ajouter_info(
    id_grp: int,
    id_event: int,
    data: InfoEvenementIn,
    membership: GestionnaireMembership,
    db: DbSession,
) -> EvenementOut:
    """Ajoute une info pratique : un titre (ex. « Logement ») et une description."""
    evenement = _get_evenement(db, id_grp, id_event)
    db.add(
        EvenementInfo(
            id_event=id_event, titre_info=data.titre, description_info=data.description
        )
    )
    db.commit()
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]


@router.put("/evenements/{id_event}/infos/{id_info}", response_model=EvenementOut)
def modifier_info(
    id_grp: int,
    id_event: int,
    id_info: int,
    data: InfoEvenementIn,
    membership: GestionnaireMembership,
    db: DbSession,
) -> EvenementOut:
    evenement = _get_evenement(db, id_grp, id_event)
    info = _get_info(db, id_event, id_info)
    info.titre_info, info.description_info = data.titre, data.description
    db.commit()
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]


@router.delete("/evenements/{id_event}/infos/{id_info}", response_model=EvenementOut)
def supprimer_info(
    id_grp: int,
    id_event: int,
    id_info: int,
    membership: GestionnaireMembership,
    db: DbSession,
) -> EvenementOut:
    evenement = _get_evenement(db, id_grp, id_event)
    db.delete(_get_info(db, id_event, id_info))
    db.commit()
    return _sortie(db, id_grp, [evenement], membership.id_user)[0]


def _setlist(db: Session, id_grp: int, id_event: int) -> list[SetlistMorceauOut]:
    rows = db.execute(
        select(EvenementMorceau.position, Morceau)
        .join(Morceau, Morceau.id_song == EvenementMorceau.id_song)
        .where(EvenementMorceau.id_event == id_event)
        .order_by(EvenementMorceau.position, Morceau.id_song)
    ).all()
    ids_song = [m.id_song for _, m in rows]
    repertoires: dict[int, list[str]] = {i: [] for i in ids_song}
    if ids_song:
        for id_song, nom in db.execute(
            select(RepertoireMorceau.id_song, Repertoire.nom_rep)
            .join(Repertoire, Repertoire.id_rep == RepertoireMorceau.id_rep)
            .where(Repertoire.id_grp == id_grp, RepertoireMorceau.id_song.in_(ids_song))
            .order_by(Repertoire.nom_rep)
        ):
            repertoires[id_song].append(nom)
    return [
        SetlistMorceauOut(
            id_song=m.id_song,
            titre_song=m.titre_song,
            compositeur=m.compositeur,
            duree=m.duree_song,
            position=i,
            repertoires=repertoires[m.id_song],
        )
        for i, (_, m) in enumerate(rows, start=1)
    ]


def _renumeroter(db: Session, id_event: int, ordre: list[int]) -> None:
    lignes = {
        em.id_song: em
        for em in db.scalars(
            select(EvenementMorceau).where(EvenementMorceau.id_event == id_event)
        )
    }
    for position, id_song in enumerate(ordre, start=1):
        lignes[id_song].position = position


@router.get("/evenements/{id_event}/setlist", response_model=list[SetlistMorceauOut])
def lire_setlist(
    id_grp: int, id_event: int, _membership: Membership, db: DbSession
) -> list[SetlistMorceauOut]:
    _get_evenement(db, id_grp, id_event)
    return _setlist(db, id_grp, id_event)


@router.post(
    "/evenements/{id_event}/setlist",
    response_model=list[SetlistMorceauOut],
    status_code=status.HTTP_201_CREATED,
)
def ajouter_a_la_setlist(
    id_grp: int,
    id_event: int,
    data: SetlistAjoutIn,
    _membership: GestionnaireMembership,
    db: DbSession,
) -> list[SetlistMorceauOut]:
    _get_evenement(db, id_grp, id_event)
    dans_un_repertoire = db.scalar(
        select(RepertoireMorceau.id_song)
        .join(Repertoire, Repertoire.id_rep == RepertoireMorceau.id_rep)
        .where(Repertoire.id_grp == id_grp, RepertoireMorceau.id_song == data.id_song)
        .limit(1)
    )
    if dans_un_repertoire is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Ce morceau n'est dans aucun répertoire du groupe.",
        )
    if db.get(EvenementMorceau, (id_event, data.id_song)) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ce morceau est déjà dans la setlist."
        )
    derniere = db.scalar(
        select(func.max(EvenementMorceau.position)).where(
            EvenementMorceau.id_event == id_event
        )
    )
    db.add(
        EvenementMorceau(
            id_event=id_event, id_song=data.id_song, position=(derniere or 0) + 1
        )
    )
    db.commit()
    return _setlist(db, id_grp, id_event)


@router.post(
    "/evenements/{id_event}/setlist/repertoires/{id_rep}",
    response_model=list[SetlistMorceauOut],
    status_code=status.HTTP_201_CREATED,
)
def ajouter_un_repertoire(
    id_grp: int,
    id_event: int,
    id_rep: int,
    _membership: GestionnaireMembership,
    db: DbSession,
) -> list[SetlistMorceauOut]:
    """Ajoute d'un coup tous les morceaux d'un répertoire, à la fin de la setlist.

    Les morceaux déjà présents restent à leur place (pas de doublon).
    """
    _get_evenement(db, id_grp, id_event)
    repertoire = db.scalar(
        select(Repertoire).where(
            Repertoire.id_rep == id_rep, Repertoire.id_grp == id_grp
        )
    )
    if repertoire is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Répertoire introuvable.")
    morceaux = db.scalars(
        select(RepertoireMorceau.id_song)
        .where(RepertoireMorceau.id_rep == id_rep)
        .order_by(RepertoireMorceau.position, RepertoireMorceau.id_song)
    ).all()
    deja = set(
        db.scalars(
            select(EvenementMorceau.id_song).where(
                EvenementMorceau.id_event == id_event
            )
        )
    )
    position = (
        db.scalar(
            select(func.max(EvenementMorceau.position)).where(
                EvenementMorceau.id_event == id_event
            )
        )
        or 0
    )
    for id_song in morceaux:
        if id_song in deja:
            continue
        position += 1
        deja.add(id_song)
        db.add(EvenementMorceau(id_event=id_event, id_song=id_song, position=position))
    db.commit()
    return _setlist(db, id_grp, id_event)


@router.delete("/evenements/{id_event}/setlist", response_model=list[SetlistMorceauOut])
def vider_setlist(
    id_grp: int, id_event: int, _membership: GestionnaireMembership, db: DbSession
) -> list[SetlistMorceauOut]:
    """Retire tous les morceaux de la setlist."""
    _get_evenement(db, id_grp, id_event)
    db.execute(
        EvenementMorceau.__table__.delete().where(EvenementMorceau.id_event == id_event)
    )
    db.commit()
    return []


@router.put("/evenements/{id_event}/setlist", response_model=list[SetlistMorceauOut])
def ordonner_setlist(
    id_grp: int,
    id_event: int,
    data: SetlistOrdreIn,
    _membership: GestionnaireMembership,
    db: DbSession,
) -> list[SetlistMorceauOut]:
    _get_evenement(db, id_grp, id_event)
    actuels = set(
        db.scalars(
            select(EvenementMorceau.id_song).where(
                EvenementMorceau.id_event == id_event
            )
        )
    )
    if len(data.ordre) != len(set(data.ordre)) or set(data.ordre) != actuels:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "La setlist a changé entre-temps : vérifie l'ordre et recommence.",
        )
    _renumeroter(db, id_event, data.ordre)
    db.commit()
    return _setlist(db, id_grp, id_event)


@router.delete(
    "/evenements/{id_event}/setlist/{id_song}", response_model=list[SetlistMorceauOut]
)
def retirer_de_la_setlist(
    id_grp: int,
    id_event: int,
    id_song: int,
    _membership: GestionnaireMembership,
    db: DbSession,
) -> list[SetlistMorceauOut]:
    _get_evenement(db, id_grp, id_event)
    ligne = db.get(EvenementMorceau, (id_event, id_song))
    if ligne is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Ce morceau n'est pas dans la setlist."
        )
    db.delete(ligne)
    db.flush()
    restants = db.scalars(
        select(EvenementMorceau.id_song)
        .where(EvenementMorceau.id_event == id_event)
        .order_by(EvenementMorceau.position)
    ).all()
    _renumeroter(db, id_event, list(restants))
    db.commit()
    return _setlist(db, id_grp, id_event)


def _materiel(db: Session, id_grp: int, id_event: int) -> list[MaterielOut]:
    groupe = db.get(Groupe, id_grp)
    equipements = db.scalars(
        select(Equipement)
        .join(
            EvenementEquipement,
            EvenementEquipement.id_equipement == Equipement.id_equipement,
        )
        .where(EvenementEquipement.id_event == id_event)
    ).all()
    ids = [e.id_equipement for e in equipements]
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
        )
        for e in equipements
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
    _get_evenement(db, id_grp, id_event)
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
    _membership: GestionnaireMembership,
    db: DbSession,
) -> list[MaterielOut]:
    _get_evenement(db, id_grp, id_event)
    if not _equipement_disponible(db, id_grp, data.id_equipement):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Cet équipement n'appartient ni au groupe ni à l'un de ses membres.",
        )
    if db.get(EvenementEquipement, (id_event, data.id_equipement)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ce matériel est déjà prévu.")
    db.add(EvenementEquipement(id_event=id_event, id_equipement=data.id_equipement))
    db.commit()
    return _materiel(db, id_grp, id_event)


@router.delete(
    "/evenements/{id_event}/materiel/{id_equipement}", response_model=list[MaterielOut]
)
def retirer_materiel(
    id_grp: int,
    id_event: int,
    id_equipement: int,
    _membership: GestionnaireMembership,
    db: DbSession,
) -> list[MaterielOut]:
    _get_evenement(db, id_grp, id_event)
    ligne = db.get(EvenementEquipement, (id_event, id_equipement))
    if ligne is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ce matériel n'est pas prévu.")
    db.delete(ligne)
    db.commit()
    return _materiel(db, id_grp, id_event)
