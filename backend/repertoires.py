from collections.abc import Collection
from typing import Annotated
from urllib.parse import quote

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload, undefer

from backend.activite import noter
from backend.database import DbSession
from backend.models import (
    Morceau,
    PieceJointe,
    Repertoire,
    RepertoireMorceau,
)
from backend.permissions import IdGroupe, Membership
from backend.schemas import (
    MorceauIn,
    MorceauOut,
    MorceauUpdate,
    PieceJointeOut,
    RepertoireIn,
    RepertoireOut,
)

TAILLE_MAX_PJ = 10 * 1024 * 1024
NB_MAX_PJ = 10

router = APIRouter(prefix="/api/groupes/{code_grp}", tags=["répertoires"])


def get_repertoire(db: Session, id_grp: int, id_rep: int) -> Repertoire:
    repertoire = db.scalar(
        select(Repertoire).where(
            Repertoire.id_rep == id_rep,
            Repertoire.id_grp == id_grp,
        )
    )
    if repertoire is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Répertoire introuvable.")
    return repertoire


def est_dans_le_groupe(db: Session, id_grp: int, id_song: int) -> bool:
    """Le morceau est-il dans au moins un répertoire du groupe ?"""
    return (
        db.scalar(
            select(RepertoireMorceau.id_song)
            .join(Repertoire, Repertoire.id_rep == RepertoireMorceau.id_rep)
            .where(Repertoire.id_grp == id_grp, RepertoireMorceau.id_song == id_song)
            .limit(1)
        )
        is not None
    )


def _repertoire_out(db: Session, repertoire: Repertoire) -> RepertoireOut:
    rows = db.execute(
        select(RepertoireMorceau, Morceau)
        .join(Morceau, Morceau.id_song == RepertoireMorceau.id_song)
        .options(selectinload(Morceau.pieces_jointes))
        .where(RepertoireMorceau.id_rep == repertoire.id_rep)
        .order_by(
            RepertoireMorceau.position.is_(None),
            RepertoireMorceau.position,
            Morceau.titre_song,
        )
    ).all()
    return RepertoireOut(
        id_rep=repertoire.id_rep,
        nom_rep=repertoire.nom_rep,
        morceaux=[
            _morceau_out(morceau, association.position) for association, morceau in rows
        ],
    )


def _morceau_out(morceau: Morceau, position: int | None) -> MorceauOut:
    return MorceauOut(
        id_song=morceau.id_song,
        titre_song=morceau.titre_song,
        compositeur=morceau.compositeur,
        lien_youtube=morceau.lien_youtube,
        lien_spotify=morceau.lien_spotify,
        lien_apple=morceau.lien_apple,
        url_img=morceau.url_img,
        duree=morceau.duree_song,
        position=position,
        pieces_jointes=[
            PieceJointeOut.model_validate(pj) for pj in morceau.pieces_jointes
        ],
    )


def _get_morceau(db: Session, id_grp: int, id_rep: int, id_song: int) -> Morceau:
    """Morceau présent dans un répertoire du groupe, sinon 404."""
    repertoire = get_repertoire(db, id_grp, id_rep)
    if db.get(RepertoireMorceau, (repertoire.id_rep, id_song)) is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Morceau introuvable dans ce répertoire."
        )
    return db.get(Morceau, id_song)


def supprimer_morceaux_orphelins(db: Session, ids_song: Collection[int]) -> None:
    """Supprime, parmi ces morceaux, ceux qui ne sont plus dans aucun répertoire."""
    db.execute(
        delete(Morceau).where(
            Morceau.id_song.in_(ids_song),
            Morceau.id_song.not_in(select(RepertoireMorceau.id_song)),
        )
    )


def _get_piece_jointe(
    db: Session,
    id_grp: int,
    id_rep: int,
    id_song: int,
    id_pj: int,
    *,
    avec_contenu: bool = False,
) -> PieceJointe:
    _get_morceau(db, id_grp, id_rep, id_song)
    requete = select(PieceJointe).where(
        PieceJointe.id_pj == id_pj, PieceJointe.id_song == id_song
    )
    if avec_contenu:
        requete = requete.options(undefer(PieceJointe.contenu))
    piece = db.scalar(requete)
    if piece is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pièce jointe introuvable.")
    return piece


@router.get("/repertoires", response_model=list[RepertoireOut])
def lister_repertoires(
    id_grp: IdGroupe, _membership: Membership, db: DbSession
) -> list[RepertoireOut]:
    repertoires = db.scalars(
        select(Repertoire)
        .where(Repertoire.id_grp == id_grp)
        .order_by(Repertoire.id_rep)
    ).all()
    return [_repertoire_out(db, repertoire) for repertoire in repertoires]


@router.post(
    "/repertoires", response_model=RepertoireOut, status_code=status.HTTP_201_CREATED
)
def creer_repertoire(
    id_grp: IdGroupe, data: RepertoireIn, membership: Membership, db: DbSession
) -> RepertoireOut:
    repertoire = Repertoire(nom_rep=data.nom_rep, id_grp=id_grp)
    db.add(repertoire)
    noter(db, id_grp, membership.id_user, "repertoire_cree", data.nom_rep)
    db.commit()
    db.refresh(repertoire)
    return _repertoire_out(db, repertoire)


@router.patch("/repertoires/{id_rep}", response_model=RepertoireOut)
def renommer_repertoire(
    id_grp: IdGroupe,
    id_rep: int,
    data: RepertoireIn,
    membership: Membership,
    db: DbSession,
) -> RepertoireOut:
    repertoire = get_repertoire(db, id_grp, id_rep)
    repertoire.nom_rep = data.nom_rep
    noter(db, id_grp, membership.id_user, "repertoire_renomme", data.nom_rep)
    db.commit()
    return _repertoire_out(db, repertoire)


@router.delete("/repertoires/{id_rep}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_repertoire(
    id_grp: IdGroupe, id_rep: int, membership: Membership, db: DbSession
) -> Response:
    """Supprime le répertoire et ses morceaux, sauf ceux d'un autre répertoire."""
    repertoire = get_repertoire(db, id_grp, id_rep)
    ids_song = db.scalars(
        select(RepertoireMorceau.id_song).where(RepertoireMorceau.id_rep == id_rep)
    ).all()
    db.execute(delete(Repertoire).where(Repertoire.id_rep == id_rep))
    supprimer_morceaux_orphelins(db, ids_song)
    noter(db, id_grp, membership.id_user, "repertoire_supprime", repertoire.nom_rep)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/repertoires/{id_rep}/morceaux",
    response_model=MorceauOut,
    status_code=status.HTTP_201_CREATED,
)
def ajouter_morceau(
    id_grp: IdGroupe,
    id_rep: int,
    data: MorceauIn,
    membership: Membership,
    db: DbSession,
) -> MorceauOut:
    repertoire = get_repertoire(db, id_grp, id_rep)
    morceau = Morceau(
        titre_song=data.titre_song,
        compositeur=data.compositeur,
        lien_youtube=data.lien_youtube,
        lien_spotify=data.lien_spotify,
        lien_apple=data.lien_apple,
        url_img=data.url_img,
        duree_song=data.duree,
    )
    db.add(morceau)
    db.flush()
    position = _ajouter_a_la_fin(db, repertoire.id_rep, morceau.id_song)
    noter(
        db,
        id_grp,
        membership.id_user,
        "morceau_ajoute",
        f"{morceau.titre_song} ({repertoire.nom_rep})",
    )
    db.commit()
    db.refresh(morceau)
    return _morceau_out(morceau, position)


def _ajouter_a_la_fin(db: Session, id_rep: int, id_song: int) -> int:
    position = (
        db.scalar(
            select(func.coalesce(func.max(RepertoireMorceau.position), 0)).where(
                RepertoireMorceau.id_rep == id_rep
            )
        )
        + 1
    )
    db.add(RepertoireMorceau(id_rep=id_rep, id_song=id_song, position=position))
    return position


@router.post(
    "/repertoires/{id_rep}/morceaux/{id_song}",
    response_model=MorceauOut,
    status_code=status.HTTP_201_CREATED,
)
def reutiliser_morceau(
    id_grp: IdGroupe, id_rep: int, id_song: int, membership: Membership, db: DbSession
) -> MorceauOut:
    """Ajoute un morceau déjà présent dans un autre répertoire du groupe (sans copie)."""
    repertoire = get_repertoire(db, id_grp, id_rep)
    if not est_dans_le_groupe(db, id_grp, id_song):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Morceau introuvable.")
    if db.get(RepertoireMorceau, (repertoire.id_rep, id_song)) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ce morceau est déjà dans ce répertoire."
        )
    position = _ajouter_a_la_fin(db, repertoire.id_rep, id_song)
    noter(
        db,
        id_grp,
        membership.id_user,
        "morceau_ajoute",
        f"{db.get(Morceau, id_song).titre_song} ({repertoire.nom_rep})",
    )
    db.commit()
    return _morceau_out(db.get(Morceau, id_song), position)


@router.patch("/repertoires/{id_rep}/morceaux/{id_song}", response_model=MorceauOut)
def modifier_morceau(
    id_grp: IdGroupe,
    id_rep: int,
    id_song: int,
    data: MorceauUpdate,
    membership: Membership,
    db: DbSession,
) -> MorceauOut:
    morceau = _get_morceau(db, id_grp, id_rep, id_song)
    for champ in data.model_fields_set:
        setattr(
            morceau, "duree_song" if champ == "duree" else champ, getattr(data, champ)
        )
    noter(db, id_grp, membership.id_user, "morceau_modifie", morceau.titre_song)
    db.commit()
    position = db.get(RepertoireMorceau, (id_rep, id_song)).position
    return _morceau_out(morceau, position)


@router.delete(
    "/repertoires/{id_rep}/morceaux/{id_song}", status_code=status.HTTP_204_NO_CONTENT
)
def retirer_morceau(
    id_grp: IdGroupe, id_rep: int, id_song: int, membership: Membership, db: DbSession
) -> Response:
    repertoire = get_repertoire(db, id_grp, id_rep)
    association = db.get(RepertoireMorceau, (repertoire.id_rep, id_song))
    if association is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Morceau introuvable dans ce répertoire."
        )
    noter(
        db,
        id_grp,
        membership.id_user,
        "morceau_retire",
        f"{db.get(Morceau, id_song).titre_song} ({repertoire.nom_rep})",
    )
    db.delete(association)
    db.flush()
    supprimer_morceaux_orphelins(db, [id_song])
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/repertoires/{id_rep}/morceaux/{id_song}/pieces-jointes",
    response_model=list[PieceJointeOut],
    status_code=status.HTTP_201_CREATED,
)
async def ajouter_pieces_jointes(
    id_grp: IdGroupe,
    id_rep: int,
    id_song: int,
    membership: Membership,
    db: DbSession,
    fichiers: Annotated[list[UploadFile], File(description="Un ou plusieurs fichiers")],
) -> list[PieceJointeOut]:
    morceau = _get_morceau(db, id_grp, id_rep, id_song)
    deja = len(morceau.pieces_jointes)
    if deja + len(fichiers) > NB_MAX_PJ:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Un morceau peut avoir au plus {NB_MAX_PJ} pièces jointes.",
        )

    pieces = []
    for fichier in fichiers:
        nom = (
            (fichier.filename or "fichier")
            .replace("\\", "/")
            .rsplit("/", 1)[-1]
            .strip()[:255]
        )
        contenu = await fichier.read(TAILLE_MAX_PJ + 1)
        if len(contenu) > TAILLE_MAX_PJ:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE,
                f"« {nom} » dépasse la taille maximale de {TAILLE_MAX_PJ // (1024 * 1024)} Mo.",
            )
        if not contenu:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"« {nom} » est vide.")
        pieces.append(
            PieceJointe(
                id_song=morceau.id_song,
                nom_fichier=nom or "fichier",
                type_mime=(fichier.content_type or "application/octet-stream")[:255],
                taille=len(contenu),
                contenu=contenu,
            )
        )
    db.add_all(pieces)
    noter(db, id_grp, membership.id_user, "fichiers_modifies", morceau.titre_song)
    db.commit()
    return [PieceJointeOut.model_validate(piece) for piece in pieces]


@router.get("/repertoires/{id_rep}/morceaux/{id_song}/pieces-jointes/{id_pj}")
def telecharger_piece_jointe(
    id_grp: IdGroupe,
    id_rep: int,
    id_song: int,
    id_pj: int,
    _membership: Membership,
    db: DbSession,
) -> Response:
    piece = _get_piece_jointe(db, id_grp, id_rep, id_song, id_pj, avec_contenu=True)
    return Response(
        content=piece.contenu,
        media_type=piece.type_mime,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(piece.nom_fichier)}",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete(
    "/repertoires/{id_rep}/morceaux/{id_song}/pieces-jointes/{id_pj}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def supprimer_piece_jointe(
    id_grp: IdGroupe,
    id_rep: int,
    id_song: int,
    id_pj: int,
    membership: Membership,
    db: DbSession,
) -> Response:
    piece = _get_piece_jointe(db, id_grp, id_rep, id_song, id_pj)
    noter(db, id_grp, membership.id_user, "fichiers_modifies", piece.morceau.titre_song)
    db.delete(piece)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
