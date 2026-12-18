"""Mot de passe oublié, double authentification et réglages (connexion et inscription : auth.py)."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

import backend.database
from backend import courriel
from backend.auth import CurrentUser, find_by_email, marquer_verifie, ouvrir_session
from backend.codes import (
    ACTIVATION,
    CODE_REFUSE,
    RAPPELS,
    REINITIALISATION,
    TROP_D_ENVOIS,
    VERIFICATION,
    creer_code,
    envoyer_code,
    verifier_code,
)
from backend.database import DbSession
from backend.equipements import supprimer_equipements_orphelins
from backend.evenements import oublier_membre
from backend.google import verifier_jeton_google
from backend.groupes import supprimer_donnees_groupe
from backend.models import (
    EvenementEquipement,
    Groupe,
    GroupeEquipement,
    Utilisateur,
    UtilisateurEquipement,
    UtilisateurGroupe,
)
from backend.permissions import ADMIN
from backend.schemas import (
    AuthOut,
    ChangementMotDePasseIn,
    CodeIn,
    CompteOut,
    DoubleAuthIn,
    NomIn,
    OubliIn,
    PlateformeIn,
    RappelsIn,
    ReinitialisationIn,
    SuppressionCompteIn,
)
from backend.security import hash_password, verify_password
from backend.tentatives import compter_essai, oublier_essais

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _envoyer_code_oubli(email: str) -> None:
    with Session(backend.database.engine) as db:
        user = find_by_email(db, email)
        code = user and creer_code(db, user.id_user, REINITIALISATION)
        if not code:
            return
        destinataire = user.email_user
    courriel.envoyer(
        destinataire,
        "Ton code pour changer de mot de passe",
        f"Ton code : {code}\n\n"
        "Il est valable 10 minutes. Si tu n'as rien demandé, ignore ce message : "
        "ton mot de passe ne change pas.",
    )


@router.post("/mot-de-passe/oubli", status_code=status.HTTP_204_NO_CONTENT)
def mot_de_passe_oublie(data: OubliIn, taches: BackgroundTasks) -> Response:
    """Envoie un code si le compte existe.

    Tout se fait après la réponse : ni son contenu ni sa durée ne disent si l'e-mail
    a un compte.
    """
    courriel.exiger_courriel()
    taches.add_task(_envoyer_code_oubli, data.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT, background=taches)


@router.post("/mot-de-passe/reinitialiser", status_code=status.HTTP_204_NO_CONTENT)
def reinitialiser(data: ReinitialisationIn, db: DbSession) -> Response:
    user = find_by_email(db, data.email)
    if user is None or not verifier_code(db, user.id_user, REINITIALISATION, data.code):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            CODE_REFUSE,
        )
    if user.mdp_hash is not None:
        # Le compte a pu être ouvert, puis relié à Google, par quelqu'un d'autre : seul le
        # code reçu par e-mail prouve à qui est l'adresse.
        user.google_sub = None
    user.mdp_hash = hash_password(data.mot_de_passe)
    user.calendrier_hash = None  # même raison : le lien a pu être créé par un autre
    user.version_session += 1  # ferme les sessions ouvertes avec l'ancien mot de passe
    marquer_verifie(db, user)
    db.commit()
    oublier_essais(db, data.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _verifier_mot_de_passe(db: Session, user: Utilisateur, mot_de_passe: str) -> None:
    """Mot de passe redemandé : une session volée ne doit pas suffire. Essais limités."""
    compter_essai(db, user.email_user)
    if not verify_password(mot_de_passe, user.mdp_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mot de passe incorrect.")
    oublier_essais(db, user.email_user)


@router.put("/mot-de-passe", response_model=AuthOut)
def changer_mot_de_passe(
    data: ChangementMotDePasseIn, user: CurrentUser, db: DbSession
) -> AuthOut:
    """Ferme les autres sessions, et renvoie un jeton pour garder celle-ci ouverte."""
    if user.mdp_hash is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Ton compte n'a pas de mot de passe : utilise « Mot de passe oublié ».",
        )
    _verifier_mot_de_passe(db, user, data.actuel)
    user.mdp_hash = hash_password(data.nouveau)
    # Le lien a pu être créé avec une session volée : il ne doit pas lui survivre.
    user.calendrier_hash = None
    # Calculé par la base : deux changements simultanés donnent deux versions.
    user.version_session = Utilisateur.version_session + 1
    db.commit()
    db.refresh(user)
    return ouvrir_session(user)


DELAI_JETON_GOOGLE = timedelta(minutes=5)


def _jeton_google_frais(jeton: str, user: Utilisateur) -> bool:
    """Jeton du compte Google relié, obtenu à l'instant (pas un ancien jeton réutilisé)."""
    contenu = verifier_jeton_google(jeton)
    emis = datetime.fromtimestamp(contenu["iat"], UTC)
    return (
        contenu["sub"] == user.google_sub
        and datetime.now(UTC) - emis <= DELAI_JETON_GOOGLE
    )


def _groupes_sans_autre_admin(db: Session, id_user: int) -> list[str]:
    """Groupes que l'utilisateur laisserait sans admin, alors qu'il y reste des membres."""
    autres = UtilisateurGroupe.__table__.alias("autres")
    nb_admins = (
        select(func.count())
        .where(autres.c.id_grp == UtilisateurGroupe.id_grp, autres.c.role == ADMIN)
        .scalar_subquery()
    )
    nb_membres = (
        select(func.count())
        .where(autres.c.id_grp == UtilisateurGroupe.id_grp)
        .scalar_subquery()
    )
    return list(
        db.scalars(
            select(Groupe.nom_grp)
            .join(UtilisateurGroupe, UtilisateurGroupe.id_grp == Groupe.id_grp)
            .where(
                UtilisateurGroupe.id_user == id_user,
                UtilisateurGroupe.role == ADMIN,
                nb_admins == 1,
                nb_membres > 1,
            )
            .order_by(Groupe.nom_grp)
        )
    )


@router.post("/compte/supprimer", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_compte(
    data: SuppressionCompteIn, user: CurrentUser, db: DbSession
) -> Response:
    """Supprime le compte, ses groupes sans autre membre et ce qui n'était qu'à lui."""
    if user.mdp_hash is not None:
        _verifier_mot_de_passe(db, user, data.mot_de_passe or "")
    elif not data.credential or not _jeton_google_frais(data.credential, user):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Confirme avec le compte Google relié."
        )

    # Verrou sur ses groupes : un autre admin qui part en même temps, ou un nouveau
    # membre qui arrive, attend la fin de cette suppression.
    ids_grp = db.scalars(
        select(UtilisateurGroupe.id_grp).where(
            UtilisateurGroupe.id_user == user.id_user
        )
    ).all()
    db.execute(
        select(Groupe.id_grp)
        .where(Groupe.id_grp.in_(ids_grp))
        .order_by(Groupe.id_grp)
        .with_for_update()
    )

    bloquants = _groupes_sans_autre_admin(db, user.id_user)
    if bloquants:
        noms = ", ".join(f"« {nom} »" for nom in bloquants)
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Tu es le seul admin de {noms} : nomme d'abord un autre admin, "
            "ou supprime le groupe.",
        )

    for id_grp in ids_grp:
        nb_membres = db.scalar(
            select(func.count()).where(UtilisateurGroupe.id_grp == id_grp)
        )
        if nb_membres == 1:
            supprimer_donnees_groupe(db, id_grp)
        else:
            oublier_membre(db, user.id_user, id_grp)
    ids_equipement = db.scalars(
        select(UtilisateurEquipement.id_equipement).where(
            UtilisateurEquipement.id_user == user.id_user
        )
    ).all()
    # Son matériel n'est plus apporté nulle part, même dans un évènement partagé.
    db.execute(
        delete(EvenementEquipement).where(
            EvenementEquipement.id_equipement.in_(ids_equipement),
            EvenementEquipement.id_equipement.not_in(
                select(GroupeEquipement.id_equipement)
            ),
        )
    )
    db.delete(user)
    db.flush()
    supprimer_equipements_orphelins(db, ids_equipement)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/plateforme", response_model=CompteOut)
def choisir_plateforme(
    data: PlateformeIn, user: CurrentUser, db: DbSession
) -> Utilisateur:
    user.plateforme_musique = data.plateforme
    db.commit()
    return user


@router.put("/nom", response_model=CompteOut)
def changer_nom(data: NomIn, user: CurrentUser, db: DbSession) -> Utilisateur:
    user.nom_user = data.nom
    db.commit()
    return user


def _demander_code(
    db: Session, taches: BackgroundTasks, user: Utilisateur, usage: str
) -> None:
    courriel.exiger_courriel()
    if courriel.est_reserve(user.email_user):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Ce compte a une adresse d'exemple : il ne peut pas recevoir d'e-mail.",
        )
    if not envoyer_code(db, taches, user, usage):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TROP_D_ENVOIS)


@router.post("/double-auth/code", status_code=status.HTTP_204_NO_CONTENT)
def demander_code_double_auth(
    user: CurrentUser, db: DbSession, taches: BackgroundTasks
) -> None:
    """Envoie le code à taper pour activer ou désactiver la double authentification."""
    _demander_code(db, taches, user, ACTIVATION)


@router.put("/double-auth", response_model=CompteOut)
def regler_double_auth(
    data: DoubleAuthIn, user: CurrentUser, db: DbSession
) -> Utilisateur:
    if not verifier_code(db, user.id_user, ACTIVATION, data.code):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODE_REFUSE)
    user.double_auth = data.active
    marquer_verifie(db, user)
    db.commit()
    return user


@router.post("/rappels/code", status_code=status.HTTP_204_NO_CONTENT)
def demander_code_rappels(
    user: CurrentUser, db: DbSession, taches: BackgroundTasks
) -> None:
    """Envoie le code à taper pour recevoir les rappels par e-mail."""
    _demander_code(db, taches, user, RAPPELS)


@router.put("/rappels", response_model=CompteOut)
def regler_rappels(data: RappelsIn, user: CurrentUser, db: DbSession) -> Utilisateur:
    """Recevoir aussi les rappels par e-mail, ou non.

    Le code prouve que l'adresse est bien à l'utilisateur : sinon, on pourrait s'inscrire
    avec celle d'un autre pour l'inonder de rappels. Arrêter ne demande rien.
    """
    if data.rappels_email and not (
        data.code and verifier_code(db, user.id_user, RAPPELS, data.code)
    ):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODE_REFUSE)
    if data.rappels_email:
        marquer_verifie(db, user)
    user.rappels_email = data.rappels_email
    db.commit()
    return user


@router.post("/verification/code", status_code=status.HTTP_204_NO_CONTENT)
def demander_code_verification(
    user: CurrentUser, db: DbSession, taches: BackgroundTasks
) -> None:
    """Envoie le code qui prouve que l'adresse du compte est bien la sienne."""
    _demander_code(db, taches, user, VERIFICATION)


@router.put("/verification", response_model=CompteOut)
def verifier_adresse(data: CodeIn, user: CurrentUser, db: DbSession) -> Utilisateur:
    """Adresse prouvée : les invitations envoyées à cet e-mail deviennent visibles."""
    if not verifier_code(db, user.id_user, VERIFICATION, data.code):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODE_REFUSE)
    marquer_verifie(db, user)
    db.commit()
    return user
