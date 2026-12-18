import time
from typing import Annotated

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, undefer

from backend.activite import noter
from backend.auth import CurrentUser, adresse_fiable
from backend.database import DbSession
from backend.equipements import supprimer_equipements_orphelins
from backend.evenements import oublier_membre, prochain_evenement, supprimer_evenements
from backend.fonctions import fonctions_du_groupe
from backend.models import (
    Groupe,
    GroupeEquipement,
    GroupeEvenement,
    GroupePhoto,
    Invitation,
    Repertoire,
    RepertoireMorceau,
    Utilisateur,
    UtilisateurGroupe,
)
from backend.permissions import (
    ADMIN,
    GROUPE_INTROUVABLE,
    MEMBRE,
    GestionnaireMembership,
    IdGroupe,
    Membership,
    get_membre,
    peut_retirer,
)
from backend.repertoires import supprimer_morceaux_orphelins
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


EN_ATTENTE = "en_attente"
ACCEPTEE = "acceptee"
REFUSEE = "refusee"


def _nb_membres(db: Session, id_grp: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(UtilisateurGroupe)
        .where(UtilisateurGroupe.id_grp == id_grp)
    )


def _groupe_out(db: Session, groupe: Groupe, role: str) -> GroupeOut:
    return GroupeOut(
        id_grp=groupe.id_grp,
        code_grp=groupe.code_grp,
        nom_grp=groupe.nom_grp,
        description_grp=groupe.description_grp,
        url_photo=groupe.url_photo,
        date_crea_grp=groupe.date_crea_grp,
        nb_membres=_nb_membres(db, groupe.id_grp),
        mon_role=role,
        prochain_evenement=prochain_evenement(db, groupe.id_grp),
    )


def _invitations_pour(user: Utilisateur):
    """Filtre des invitations en attente adressées à cet utilisateur.

    Par compte, ou par e-mail si son adresse est fiable (voir auth.adresse_fiable).
    """
    destinataire = Invitation.id_user == user.id_user
    if adresse_fiable(user):
        destinataire = or_(
            destinataire, Invitation.email_invit == user.email_user.lower()
        )
    return (Invitation.statut == EN_ATTENTE, destinataire)


def _get_invitation_recue(db: Session, id_invit: int, user: Utilisateur) -> Invitation:
    invitation = db.scalar(
        select(Invitation).where(
            Invitation.id_invit == id_invit, *_invitations_pour(user)
        )
    )
    if invitation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invitation introuvable.")
    return invitation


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


@router.get("/groupes/{code_grp}", response_model=GroupeOut)
def detail_groupe(id_grp: IdGroupe, membership: Membership, db: DbSession) -> GroupeOut:
    return _groupe_out(db, db.get(Groupe, id_grp), membership.role)


@router.patch("/groupes/{code_grp}", response_model=GroupeOut)
def modifier_groupe(
    id_grp: IdGroupe, data: GroupeIn, membership: GestionnaireMembership, db: DbSession
) -> GroupeOut:
    groupe = db.get(Groupe, id_grp)
    groupe.nom_grp = data.nom
    groupe.description_grp = data.description
    noter(db, id_grp, membership.id_user, "groupe_modifie", data.nom)
    db.commit()
    return _groupe_out(db, groupe, membership.role)


def supprimer_donnees_groupe(db: Session, id_grp: int) -> None:
    """Supprime le groupe et ce qui n'appartenait qu'à lui.

    La base supprime en cascade les lignes liées au groupe. Les évènements, morceaux et
    équipements peuvent être partagés : on supprime ensuite ceux qui ne servent plus.
    """
    ids_event = db.scalars(
        select(GroupeEvenement.id_event).where(GroupeEvenement.id_grp == id_grp)
    ).all()
    ids_song = db.scalars(
        select(RepertoireMorceau.id_song)
        .join(Repertoire, Repertoire.id_rep == RepertoireMorceau.id_rep)
        .where(Repertoire.id_grp == id_grp)
    ).all()
    ids_equipement = db.scalars(
        select(GroupeEquipement.id_equipement).where(GroupeEquipement.id_grp == id_grp)
    ).all()

    db.execute(delete(Groupe).where(Groupe.id_grp == id_grp))

    partages = set(
        db.scalars(
            select(GroupeEvenement.id_event).where(
                GroupeEvenement.id_event.in_(ids_event)
            )
        )
    )
    supprimer_evenements(db, set(ids_event) - partages)
    supprimer_morceaux_orphelins(db, ids_song)
    supprimer_equipements_orphelins(db, ids_equipement)


@router.delete("/groupes/{code_grp}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_groupe(
    id_grp: IdGroupe, _membership: GestionnaireMembership, db: DbSession
) -> Response:
    """Supprime définitivement le groupe (réservé aux admins)."""
    supprimer_donnees_groupe(db, id_grp)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/groupes/{code_grp}/quitter", status_code=status.HTTP_204_NO_CONTENT)
def quitter_groupe(id_grp: IdGroupe, membership: Membership, db: DbSession) -> Response:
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
    noter(db, id_grp, membership.id_user, "membre_parti")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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


@router.put("/groupes/{code_grp}/photo", response_model=GroupeOut)
async def changer_photo(
    id_grp: IdGroupe,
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
    groupe.url_photo = (
        f"/api/groupes/{groupe.code_grp}/photo?v={time.time_ns() // 1_000_000}"
    )
    noter(db, id_grp, membership.id_user, "photo_modifiee")
    db.commit()
    db.refresh(groupe)
    return _groupe_out(db, groupe, membership.role)


@router.delete("/groupes/{code_grp}/photo", response_model=GroupeOut)
def retirer_photo(
    id_grp: IdGroupe, membership: GestionnaireMembership, db: DbSession
) -> GroupeOut:
    """Retire la photo : la pastille affiche de nouveau l'initiale du groupe."""
    db.execute(delete(GroupePhoto).where(GroupePhoto.id_grp == id_grp))
    groupe = db.get(Groupe, id_grp)
    groupe.url_photo = None
    noter(db, id_grp, membership.id_user, "photo_retiree")
    db.commit()
    db.refresh(groupe)
    return _groupe_out(db, groupe, membership.role)


@router.get("/groupes/{code_grp}/photo")
def voir_photo(id_grp: IdGroupe, user: CurrentUser, db: DbSession) -> Response:
    """Renvoie la photo aux membres du groupe et aux musiciens invités à le rejoindre."""
    autorise = db.get(UtilisateurGroupe, (user.id_user, id_grp)) is not None
    if not autorise:
        utilisateur = db.get(Utilisateur, user.id_user)
        autorise = (
            utilisateur is not None
            and db.scalar(
                select(Invitation.id_invit)
                .where(Invitation.id_grp == id_grp, *_invitations_pour(utilisateur))
                .limit(1)
            )
            is not None
        )
    if not autorise:
        raise HTTPException(status.HTTP_404_NOT_FOUND, GROUPE_INTROUVABLE)
    photo = db.scalar(
        select(GroupePhoto)
        .where(GroupePhoto.id_grp == id_grp)
        .options(undefer(GroupePhoto.contenu))
    )
    if photo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo introuvable.")
    return Response(
        content=photo.contenu,
        media_type=photo.type_mime,
        headers={
            "Cache-Control": "private, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/groupes/{code_grp}/membres", response_model=MembresGroupeOut)
def membres_groupe(
    id_grp: IdGroupe, _membership: Membership, db: DbSession
) -> MembresGroupeOut:
    ordre_role = {ADMIN: 0, MEMBRE: 1}
    fonctions = fonctions_du_groupe(db, id_grp)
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
                fonctions=fonctions.get(u.id_user, []),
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


@router.delete(
    "/groupes/{code_grp}/membres/{id_user}", status_code=status.HTTP_204_NO_CONTENT
)
def retirer_membre(
    id_grp: IdGroupe, id_user: int, membership: GestionnaireMembership, db: DbSession
) -> Response:
    cible = get_membre(db, id_grp, id_user)
    if cible.id_user == membership.id_user:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Pour partir du groupe, utilise « Quitter le groupe ».",
        )
    if not peut_retirer(membership.role, cible.role or MEMBRE):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Tu ne peux pas retirer ce musicien."
        )
    oublier_membre(db, cible.id_user, id_grp)
    db.delete(cible)
    noter(db, id_grp, membership.id_user, "membre_retire", _nom(db, cible.id_user))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _nom(db: Session, id_user: int) -> str:
    return db.get(Utilisateur, id_user).nom_user


def _nb_admins(db: Session, id_grp: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(UtilisateurGroupe)
        .where(UtilisateurGroupe.id_grp == id_grp, UtilisateurGroupe.role == ADMIN)
    )


@router.patch("/groupes/{code_grp}/membres/{id_user}", response_model=MembreOut)
def changer_role(
    id_grp: IdGroupe,
    id_user: int,
    data: RoleIn,
    membership: GestionnaireMembership,
    db: DbSession,
) -> MembreOut:
    """Nomme un membre admin, ou repasse un admin en simple membre."""
    cible = get_membre(db, id_grp, id_user)
    if (
        (cible.role or MEMBRE) == ADMIN
        and data.role == MEMBRE
        and _nb_admins(db, id_grp) <= 1
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Le groupe doit garder au moins un admin : nomme d'abord un autre admin.",
        )
    cible.role = data.role
    noter(
        db,
        id_grp,
        membership.id_user,
        "admin_nomme" if data.role == ADMIN else "admin_retire",
        _nom(db, id_user),
    )
    db.commit()
    utilisateur = db.get(Utilisateur, id_user)
    return MembreOut(
        id_user=utilisateur.id_user,
        nom_user=utilisateur.nom_user,
        email_user=utilisateur.email_user,
        role=cible.role,
        date_rejoint=cible.date_rejoint,
        fonctions=fonctions_du_groupe(db, id_grp).get(id_user, []),
    )


@router.post(
    "/groupes/{code_grp}/invitations",
    response_model=InvitationEnvoyeeOut,
    status_code=status.HTTP_201_CREATED,
)
def inviter(
    id_grp: IdGroupe,
    data: InvitationIn,
    membership: GestionnaireMembership,
    db: DbSession,
) -> InvitationEnvoyeeOut:
    email = data.email.lower()
    invite = db.scalar(
        select(Utilisateur).where(func.lower(Utilisateur.email_user) == email)
    )

    if (
        invite is not None
        and db.get(UtilisateurGroupe, (invite.id_user, id_grp)) is not None
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ce musicien fait déjà partie du groupe."
        )

    deja_invite = db.scalar(
        select(Invitation).where(
            Invitation.id_grp == id_grp,
            Invitation.email_invit == email,
            Invitation.statut == EN_ATTENTE,
        )
    )
    if deja_invite is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Une invitation est déjà en attente pour cet e-mail.",
        )

    # Un compte dont l'adresse n'est pas prouvée n'est peut-être pas celui de l'invité :
    # l'invitation reste alors adressée à l'e-mail seulement.
    destinataire = invite if invite is not None and adresse_fiable(invite) else None
    invitation = Invitation(
        id_grp=id_grp,
        email_invit=email,
        id_user=destinataire.id_user if destinataire else None,
        invite_par=membership.id_user,
        statut=EN_ATTENTE,
    )
    db.add(invitation)
    noter(db, id_grp, membership.id_user, "membre_invite", email)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Une invitation est déjà en attente pour cet e-mail.",
        ) from err
    db.refresh(invitation)
    return InvitationEnvoyeeOut(
        id_invit=invitation.id_invit,
        email_invit=invitation.email_invit,
        nom_user=destinataire.nom_user if destinataire else None,
        date_invit=invitation.date_invit,
    )


@router.delete(
    "/groupes/{code_grp}/invitations/{id_invit}", status_code=status.HTTP_204_NO_CONTENT
)
def annuler_invitation(
    id_grp: IdGroupe, id_invit: int, membership: GestionnaireMembership, db: DbSession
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
    noter(db, id_grp, membership.id_user, "invitation_annulee", invitation.email_invit)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/invitations", response_model=list[InvitationRecueOut])
def mes_invitations(user: CurrentUser, db: DbSession) -> list[InvitationRecueOut]:
    rows = db.execute(
        select(Invitation, Groupe, Utilisateur.nom_user)
        .join(Groupe, Groupe.id_grp == Invitation.id_grp)
        .outerjoin(Utilisateur, Utilisateur.id_user == Invitation.invite_par)
        .where(*_invitations_pour(user))
        .order_by(Invitation.date_invit.desc(), Invitation.id_invit.desc())
    ).all()
    return [
        InvitationRecueOut(
            id_invit=inv.id_invit,
            id_grp=inv.id_grp,
            code_grp=groupe.code_grp,
            nom_grp=groupe.nom_grp,
            url_photo=groupe.url_photo,
            invite_par=nom_inviteur,
            date_invit=inv.date_invit,
        )
        for inv, groupe, nom_inviteur in rows
    ]


@router.post("/invitations/{id_invit}/accepter", response_model=GroupeOut)
def accepter_invitation(id_invit: int, user: CurrentUser, db: DbSession) -> GroupeOut:
    invitation = _get_invitation_recue(db, id_invit, user)
    invitation.statut = ACCEPTEE
    invitation.id_user = user.id_user

    membership = db.get(UtilisateurGroupe, (user.id_user, invitation.id_grp))
    if membership is None:
        membership = UtilisateurGroupe(
            id_user=user.id_user, id_grp=invitation.id_grp, role=MEMBRE
        )
        db.add(membership)
    noter(db, invitation.id_grp, user.id_user, "membre_rejoint")
    db.commit()
    return _groupe_out(db, db.get(Groupe, invitation.id_grp), membership.role or MEMBRE)


@router.post("/invitations/{id_invit}/refuser", status_code=status.HTTP_204_NO_CONTENT)
def refuser_invitation(id_invit: int, user: CurrentUser, db: DbSession) -> Response:
    invitation = _get_invitation_recue(db, id_invit, user)
    invitation.statut = REFUSEE
    invitation.id_user = user.id_user
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
