"""Routes des groupes : création, liste, membres et invitations.

Règles (manuel §2 et §7) :
- le créateur d'un groupe en devient admin ;
- les admins invitent des musiciens par e-mail, avec ou sans compte ;
- l'invité accepte (il devient membre) ou supprime l'invitation depuis sa boîte de réception ;
- un admin peut nommer un membre admin, ou repasser un admin en membre ;
- un admin retire n'importe quel autre musicien ;
- un groupe garde toujours au moins un admin ;
- un membre peut quitter le groupe ; un admin ne peut le quitter que s'il reste
  au moins un autre admin ;
- un admin peut supprimer le groupe, avec tout son contenu (répertoires,
  évènements, matériel du groupe, invitations) ;
- un admin peut ajouter, changer ou retirer la photo du groupe. Les membres, et
  les musiciens invités, la voient.
"""

import time
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, undefer

from backend.auth import CurrentUser
from backend.database import get_db
from backend.evenements import oublier_membre, prochain_evenement, supprimer_evenements
from backend.models import (
    Equipement,
    EvenementEquipement,
    EvenementMorceau,
    Groupe,
    GroupeEquipement,
    GroupePhoto,
    GroupeEvenement,
    Invitation,
    Morceau,
    PieceJointe,
    Repertoire,
    RepertoireMorceau,
    Utilisateur,
    UtilisateurEquipement,
    UtilisateurGroupe,
    Vote,
)
from backend.permissions import (
    ADMIN,
    MEMBRE,
    GestionnaireMembership,
    Membership,
    peut_retirer,
)
from backend.schemas import (
    GroupeIn,
    GroupeOut,
    InvitationEnvoyeeOut,
    InvitationIn,
    InvitationRecueOut,
    MembreOut,
    MembresGroupeOut,
    RoleIn,
)

router = APIRouter(prefix="/api", tags=["groupes"])

DbSession = Annotated[Session, Depends(get_db)]

EN_ATTENTE = "en_attente"
ACCEPTEE = "acceptee"
REFUSEE = "refusee"


# --- Outils -------------------------------------------------------------------


def _nb_membres(db: Session, id_grp: int) -> int:
    return db.scalar(
        select(func.count()).select_from(UtilisateurGroupe).where(UtilisateurGroupe.id_grp == id_grp)
    )


def _groupe_out(db: Session, groupe: Groupe, role: str) -> GroupeOut:
    return GroupeOut(
        id_grp=groupe.id_grp,
        nom_grp=groupe.nom_grp,
        description_grp=groupe.description_grp,
        url_photo=groupe.url_photo,
        date_crea_grp=groupe.date_crea_grp,
        nb_membres=_nb_membres(db, groupe.id_grp),
        mon_role=role,
        prochain_evenement=prochain_evenement(db, groupe.id_grp),
    )


def _invitations_pour(user: Utilisateur):
    """Filtre des invitations en attente adressées à cet utilisateur (par compte ou par e-mail)."""
    return (
        Invitation.statut == EN_ATTENTE,
        or_(Invitation.id_user == user.id_user, Invitation.email_invit == user.email_user.lower()),
    )


def _get_invitation_recue(db: Session, id_invit: int, user: Utilisateur) -> Invitation:
    invitation = db.scalar(
        select(Invitation).where(Invitation.id_invit == id_invit, *_invitations_pour(user))
    )
    if invitation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invitation introuvable.")
    return invitation


# --- Groupes ------------------------------------------------------------------


@router.post("/groupes", response_model=GroupeOut, status_code=status.HTTP_201_CREATED)
def creer_groupe(data: GroupeIn, user: CurrentUser, db: DbSession) -> GroupeOut:
    groupe = Groupe(nom_grp=data.nom, description_grp=data.description)
    db.add(groupe)
    db.flush()
    db.add(UtilisateurGroupe(id_user=user.id_user, id_grp=groupe.id_grp, role=ADMIN))
    db.commit()
    db.refresh(groupe)
    return _groupe_out(db, groupe, ADMIN)


@router.get("/groupes", response_model=list[GroupeOut])
def mes_groupes(user: CurrentUser, db: DbSession) -> list[GroupeOut]:
    rows = db.execute(
        select(Groupe, UtilisateurGroupe.role)
        .join(UtilisateurGroupe, UtilisateurGroupe.id_grp == Groupe.id_grp)
        .where(UtilisateurGroupe.id_user == user.id_user)
        .order_by(Groupe.date_crea_grp, Groupe.id_grp)
    ).all()
    return [_groupe_out(db, groupe, role) for groupe, role in rows]


@router.get("/groupes/{id_grp}", response_model=GroupeOut)
def detail_groupe(id_grp: int, membership: Membership, db: DbSession) -> GroupeOut:
    return _groupe_out(db, db.get(Groupe, id_grp), membership.role)


def _supprimer_contenu_groupe(db: Session, id_grp: int) -> None:
    """Supprime tout ce qui appartient au groupe.

    On n'attend pas les ON DELETE CASCADE : SQLite ne les applique pas par défaut.
    Ce qui est partagé avec un autre groupe (évènement, morceau, équipement) est gardé.
    """
    # Évènements : ceux du groupe seul sont supprimés, les autres seulement détachés.
    ids_event = list(db.scalars(select(GroupeEvenement.id_event).where(GroupeEvenement.id_grp == id_grp)))
    partages = set(
        db.scalars(
            select(GroupeEvenement.id_event).where(
                GroupeEvenement.id_event.in_(ids_event), GroupeEvenement.id_grp != id_grp
            )
        )
    )
    db.execute(GroupeEvenement.__table__.delete().where(GroupeEvenement.id_grp == id_grp))
    supprimer_evenements(db, [i for i in ids_event if i not in partages])

    # Répertoires, puis les morceaux qui ne sont plus dans aucun répertoire.
    ids_rep = list(db.scalars(select(Repertoire.id_rep).where(Repertoire.id_grp == id_grp)))
    if ids_rep:
        ids_song = set(
            db.scalars(select(RepertoireMorceau.id_song).where(RepertoireMorceau.id_rep.in_(ids_rep)))
        )
        db.execute(RepertoireMorceau.__table__.delete().where(RepertoireMorceau.id_rep.in_(ids_rep)))
        db.execute(Repertoire.__table__.delete().where(Repertoire.id_rep.in_(ids_rep)))
        encore_utilises = set(
            db.scalars(select(RepertoireMorceau.id_song).where(RepertoireMorceau.id_song.in_(ids_song)))
        )
        orphelins = list(ids_song - encore_utilises)
        if orphelins:
            db.execute(
                EvenementMorceau.__table__.delete().where(EvenementMorceau.id_song.in_(orphelins))
            )
            db.execute(PieceJointe.__table__.delete().where(PieceJointe.id_song.in_(orphelins)))
            db.execute(Vote.__table__.delete().where(Vote.id_song.in_(orphelins)))
            db.execute(Morceau.__table__.delete().where(Morceau.id_song.in_(orphelins)))

    # Matériel du groupe : supprimé s'il n'est plus utilisé ailleurs.
    ids_equipement = list(
        db.scalars(select(GroupeEquipement.id_equipement).where(GroupeEquipement.id_grp == id_grp))
    )
    db.execute(GroupeEquipement.__table__.delete().where(GroupeEquipement.id_grp == id_grp))
    for id_equipement in ids_equipement:
        utilise = any(
            db.scalar(select(table.id_equipement).where(table.id_equipement == id_equipement).limit(1))
            is not None
            for table in (UtilisateurEquipement, GroupeEquipement, EvenementEquipement)
        )
        if not utilise:
            db.execute(Equipement.__table__.delete().where(Equipement.id_equipement == id_equipement))

    db.execute(Invitation.__table__.delete().where(Invitation.id_grp == id_grp))
    db.execute(GroupePhoto.__table__.delete().where(GroupePhoto.id_grp == id_grp))
    db.execute(UtilisateurGroupe.__table__.delete().where(UtilisateurGroupe.id_grp == id_grp))
    db.execute(Groupe.__table__.delete().where(Groupe.id_grp == id_grp))


@router.delete("/groupes/{id_grp}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_groupe(id_grp: int, _membership: GestionnaireMembership, db: DbSession) -> Response:
    """Supprime définitivement le groupe (réservé aux admins)."""
    _supprimer_contenu_groupe(db, id_grp)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/groupes/{id_grp}/quitter", status_code=status.HTTP_204_NO_CONTENT)
def quitter_groupe(id_grp: int, membership: Membership, db: DbSession) -> Response:
    """Le musicien connecté quitte le groupe.

    Un admin ne peut partir que s'il reste au moins un autre admin.
    """
    if (membership.role or MEMBRE) == ADMIN and _nb_admins(db, id_grp) <= 1:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Tu es le seul admin du groupe : nomme d'abord un autre admin, "
            "ou supprime le groupe.",
        )
    oublier_membre(db, membership.id_user, id_grp)
    db.delete(membership)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Photo du groupe -----------------------------------------------------------

# Taille maximale de la photo envoyée. Le frontend la réduit avant l'envoi
# (512 px de côté), elle pèse donc en pratique quelques dizaines de Ko.
TAILLE_MAX_PHOTO = 5 * 1024 * 1024


def _type_image(contenu: bytes) -> str | None:
    """Type MIME d'après les premiers octets du fichier (on ne croit pas le navigateur)."""
    if contenu.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if contenu.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if contenu[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if contenu[:4] == b"RIFF" and contenu[8:12] == b"WEBP":
        return "image/webp"
    return None


@router.put("/groupes/{id_grp}/photo", response_model=GroupeOut)
async def changer_photo(
    id_grp: int,
    membership: GestionnaireMembership,
    db: DbSession,
    photo: Annotated[UploadFile, File(description="Image JPEG, PNG, WebP ou GIF")],
) -> GroupeOut:
    """Ajoute ou remplace la photo du groupe (réservé aux admins)."""
    contenu = await photo.read(TAILLE_MAX_PHOTO + 1)
    if len(contenu) > TAILLE_MAX_PHOTO:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"La photo dépasse la taille maximale de {TAILLE_MAX_PHOTO // (1024 * 1024)} Mo.",
        )
    type_mime = _type_image(contenu)
    if type_mime is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Choisis une image au format JPEG, PNG, WebP ou GIF.",
        )

    groupe = db.get(Groupe, id_grp)
    existante = db.get(GroupePhoto, id_grp)
    if existante is None:
        db.add(GroupePhoto(id_grp=id_grp, type_mime=type_mime, contenu=contenu))
    else:
        existante.type_mime = type_mime
        existante.contenu = contenu
        existante.date_maj = func.now()
    # Nouvelle adresse à chaque changement : les navigateurs ne gardent pas l'ancienne photo.
    groupe.url_photo = f"/api/groupes/{id_grp}/photo?v={time.time_ns() // 1_000_000}"
    db.commit()
    db.refresh(groupe)
    return _groupe_out(db, groupe, membership.role)


@router.delete("/groupes/{id_grp}/photo", response_model=GroupeOut)
def retirer_photo(id_grp: int, membership: GestionnaireMembership, db: DbSession) -> GroupeOut:
    """Retire la photo : la pastille affiche de nouveau l'initiale du groupe."""
    db.execute(GroupePhoto.__table__.delete().where(GroupePhoto.id_grp == id_grp))
    groupe = db.get(Groupe, id_grp)
    groupe.url_photo = None
    db.commit()
    db.refresh(groupe)
    return _groupe_out(db, groupe, membership.role)


@router.get("/groupes/{id_grp}/photo")
def voir_photo(id_grp: int, user: CurrentUser, db: DbSession) -> Response:
    """Renvoie la photo aux membres du groupe et aux musiciens invités à le rejoindre."""
    autorise = db.get(UtilisateurGroupe, (user.id_user, id_grp)) is not None
    if not autorise:
        utilisateur = db.get(Utilisateur, user.id_user)
        autorise = utilisateur is not None and db.scalar(
            select(Invitation.id_invit)
            .where(Invitation.id_grp == id_grp, *_invitations_pour(utilisateur))
            .limit(1)
        ) is not None
    photo = (
        db.scalar(
            select(GroupePhoto)
            .where(GroupePhoto.id_grp == id_grp)
            .options(undefer(GroupePhoto.contenu))
        )
        if autorise
        else None
    )
    if photo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo introuvable.")
    return Response(
        content=photo.contenu,
        media_type=photo.type_mime,
        headers={
            # L'adresse change à chaque nouvelle photo : on peut la garder longtemps.
            "Cache-Control": "private, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
        },
    )


# --- Membres ------------------------------------------------------------------


@router.get("/groupes/{id_grp}/membres", response_model=MembresGroupeOut)
def membres_groupe(id_grp: int, membership: Membership, db: DbSession) -> MembresGroupeOut:
    ordre_role = {ADMIN: 0, MEMBRE: 1}
    rows = db.execute(
        select(UtilisateurGroupe, Utilisateur)
        .join(Utilisateur, Utilisateur.id_user == UtilisateurGroupe.id_user)
        .where(UtilisateurGroupe.id_grp == id_grp)
        .order_by(UtilisateurGroupe.date_rejoint, Utilisateur.id_user)
    ).all()
    membres = sorted(
        (
            MembreOut(
                id_user=u.id_user,
                nom_user=u.nom_user,
                email_user=u.email_user,
                role=ug.role or MEMBRE,
                date_rejoint=ug.date_rejoint,
            )
            for ug, u in rows
        ),
        key=lambda m: ordre_role.get(m.role, 2),
    )

    invitations = db.execute(
        select(Invitation, Utilisateur.nom_user)
        .outerjoin(Utilisateur, Utilisateur.id_user == Invitation.id_user)
        .where(Invitation.id_grp == id_grp, Invitation.statut == EN_ATTENTE)
        .order_by(Invitation.date_invit, Invitation.id_invit)
    ).all()
    return MembresGroupeOut(
        membres=membres,
        invitations=[
            InvitationEnvoyeeOut(
                id_invit=inv.id_invit,
                email_invit=inv.email_invit,
                nom_user=nom,
                date_invit=inv.date_invit,
            )
            for inv, nom in invitations
        ],
    )


@router.delete("/groupes/{id_grp}/membres/{id_user}", status_code=status.HTTP_204_NO_CONTENT)
def retirer_membre(
    id_grp: int, id_user: int, membership: GestionnaireMembership, db: DbSession
) -> Response:
    cible = db.get(UtilisateurGroupe, (id_user, id_grp))
    if cible is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ce musicien ne fait pas partie du groupe.")
    if cible.id_user == membership.id_user:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Pour partir du groupe, utilise « Quitter le groupe ».",
        )
    if not peut_retirer(membership.role, cible.role or MEMBRE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Tu ne peux pas retirer ce musicien.")
    oublier_membre(db, cible.id_user, id_grp)
    db.delete(cible)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _nb_admins(db: Session, id_grp: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(UtilisateurGroupe)
        .where(UtilisateurGroupe.id_grp == id_grp, UtilisateurGroupe.role == ADMIN)
    )


@router.patch("/groupes/{id_grp}/membres/{id_user}", response_model=MembreOut)
def changer_role(
    id_grp: int,
    id_user: int,
    data: RoleIn,
    membership: GestionnaireMembership,
    db: DbSession,
) -> MembreOut:
    """Nomme un membre admin, ou repasse un admin en simple membre."""
    cible = db.get(UtilisateurGroupe, (id_user, id_grp))
    if cible is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ce musicien ne fait pas partie du groupe.")
    if (cible.role or MEMBRE) == ADMIN and data.role == MEMBRE and _nb_admins(db, id_grp) <= 1:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Le groupe doit garder au moins un admin : nomme d'abord un autre admin.",
        )
    cible.role = data.role
    db.commit()
    utilisateur = db.get(Utilisateur, id_user)
    return MembreOut(
        id_user=utilisateur.id_user,
        nom_user=utilisateur.nom_user,
        email_user=utilisateur.email_user,
        role=cible.role,
        date_rejoint=cible.date_rejoint,
    )


# --- Invitations (côté groupe) -----------------------------------------------


@router.post(
    "/groupes/{id_grp}/invitations",
    response_model=InvitationEnvoyeeOut,
    status_code=status.HTTP_201_CREATED,
)
def inviter(
    id_grp: int,
    data: InvitationIn,
    membership: GestionnaireMembership,
    db: DbSession,
) -> InvitationEnvoyeeOut:
    email = data.email.lower()
    invite = db.scalar(select(Utilisateur).where(func.lower(Utilisateur.email_user) == email))

    if invite is not None and db.get(UtilisateurGroupe, (invite.id_user, id_grp)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ce musicien fait déjà partie du groupe.")

    deja_invite = db.scalar(
        select(Invitation).where(
            Invitation.id_grp == id_grp,
            Invitation.email_invit == email,
            Invitation.statut == EN_ATTENTE,
        )
    )
    if deja_invite is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Une invitation est déjà en attente pour cet e-mail.")

    invitation = Invitation(
        id_grp=id_grp,
        email_invit=email,
        id_user=invite.id_user if invite else None,
        invite_par=membership.id_user,
        statut=EN_ATTENTE,
    )
    db.add(invitation)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Une invitation est déjà en attente pour cet e-mail.")
    db.refresh(invitation)
    return InvitationEnvoyeeOut(
        id_invit=invitation.id_invit,
        email_invit=invitation.email_invit,
        nom_user=invite.nom_user if invite else None,
        date_invit=invitation.date_invit,
    )


@router.delete(
    "/groupes/{id_grp}/invitations/{id_invit}", status_code=status.HTTP_204_NO_CONTENT
)
def annuler_invitation(
    id_grp: int, id_invit: int, membership: GestionnaireMembership, db: DbSession
) -> Response:
    invitation = db.scalar(
        select(Invitation).where(
            Invitation.id_invit == id_invit,
            Invitation.id_grp == id_grp,
            Invitation.statut == EN_ATTENTE,
        )
    )
    if invitation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invitation introuvable.")
    db.delete(invitation)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Invitations (boîte de réception de l'invité) ----------------------------


@router.get("/invitations", response_model=list[InvitationRecueOut])
def mes_invitations(user: CurrentUser, db: DbSession) -> list[InvitationRecueOut]:
    rows = db.execute(
        select(Invitation, Groupe.nom_grp, Groupe.url_photo, Utilisateur.nom_user)
        .join(Groupe, Groupe.id_grp == Invitation.id_grp)
        .outerjoin(Utilisateur, Utilisateur.id_user == Invitation.invite_par)
        .where(*_invitations_pour(user))
        .order_by(Invitation.date_invit.desc(), Invitation.id_invit.desc())
    ).all()
    return [
        InvitationRecueOut(
            id_invit=inv.id_invit,
            id_grp=inv.id_grp,
            nom_grp=nom_grp,
            url_photo=url_photo,
            invite_par=nom_inviteur,
            date_invit=inv.date_invit,
        )
        for inv, nom_grp, url_photo, nom_inviteur in rows
    ]


@router.post("/invitations/{id_invit}/accepter", response_model=GroupeOut)
def accepter_invitation(id_invit: int, user: CurrentUser, db: DbSession) -> GroupeOut:
    invitation = _get_invitation_recue(db, id_invit, user)
    invitation.statut = ACCEPTEE
    invitation.id_user = user.id_user

    membership = db.get(UtilisateurGroupe, (user.id_user, invitation.id_grp))
    if membership is None:
        membership = UtilisateurGroupe(id_user=user.id_user, id_grp=invitation.id_grp, role=MEMBRE)
        db.add(membership)
    db.commit()
    return _groupe_out(db, db.get(Groupe, invitation.id_grp), membership.role or MEMBRE)


@router.post("/invitations/{id_invit}/refuser", status_code=status.HTTP_204_NO_CONTENT)
def refuser_invitation(id_invit: int, user: CurrentUser, db: DbSession) -> Response:
    invitation = _get_invitation_recue(db, id_invit, user)
    invitation.statut = REFUSEE
    invitation.id_user = user.id_user
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)