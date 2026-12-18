from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Response,
    status,
)
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import backend.database
from backend import courriel
from backend.codes import (
    CODE_REFUSE,
    CONNEXION,
    TROP_D_ENVOIS,
    demander_inscription,
    envoyer_code,
    envoyer_code_inscription,
    renouveler_inscription,
    valider_inscription,
    verifier_code,
)
from backend.config import get_settings
from backend.database import DbSession
from backend.models import Invitation, Utilisateur
from backend.schemas import (
    AuthOut,
    CodeRequisOut,
    CompteOut,
    ConnexionCodeIn,
    InscriptionCodeIn,
    InscriptionJetonIn,
    InscriptionOut,
    JetonCodeIn,
    LoginIn,
    OptionsOut,
    RegisterIn,
)
from backend.security import (
    create_access_token,
    creer_jeton_code,
    decode_access_token,
    depenser_temps,
    lire_jeton_code,
    verify_password,
)
from backend.tentatives import compter_essai, oublier_essais

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)

COMPTE_EXISTANT = "Un compte existe déjà avec cet e-mail."


def find_by_email(db: Session, email: str) -> Utilisateur | None:
    return db.scalar(
        select(Utilisateur).where(func.lower(Utilisateur.email_user) == email.lower())
    )


def utilisateur_du_jeton(db: Session, jeton: str) -> Utilisateur | None:
    """Utilisateur d'un jeton valide, dont la session n'a pas été fermée depuis."""
    return _utilisateur(db, decode_access_token(jeton))


def _utilisateur(db: Session, contenu: tuple[int, int] | None) -> Utilisateur | None:
    if contenu is None:
        return None
    id_user, version = contenu
    user = db.get(Utilisateur, id_user)
    return user if user is not None and user.version_session == version else None


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Utilisateur:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    user = utilisateur_du_jeton(db, credentials.credentials)
    if user is None:
        raise unauthorized
    return user


CurrentUser = Annotated[Utilisateur, Depends(get_current_user)]


def ouvrir_session(user: Utilisateur) -> AuthOut:
    return AuthOut(
        access_token=create_access_token(user.id_user, user.version_session),
        utilisateur=CompteOut.model_validate(user),
    )


def adresse_fiable(user: Utilisateur) -> bool:
    """Peut-on donner à ce compte ce qui est envoyé à son adresse (les invitations) ?

    Il faut que l'adresse ait été prouvée : sinon, n'importe qui pourrait s'inscrire avec
    l'adresse d'un invité et prendre sa place. Sans envoi d'e-mail configuré, aucune
    adresse ne peut l'être : on fait alors confiance à l'adresse saisie.
    """
    return user.email_verifie or not get_settings().courriel_configure


def rattacher_invitations(db: Session, user: Utilisateur) -> None:
    """Rattache au compte les invitations envoyées à son adresse, si elle est fiable."""
    if adresse_fiable(user):
        db.execute(
            update(Invitation)
            .where(
                Invitation.email_invit == user.email_user.lower(),
                Invitation.id_user.is_(None),
            )
            .values(id_user=user.id_user)
        )


def marquer_verifie(db: Session, user: Utilisateur) -> None:
    """L'utilisateur a prouvé son adresse (code reçu par e-mail) : à enregistrer."""
    if not user.email_verifie:
        user.email_verifie = True
        rattacher_invitations(db, user)


def creer_compte(
    db: Session,
    nom: str,
    email: str,
    mdp_hash: str | None = None,
    google_sub: str | None = None,
    email_verifie: bool = False,
) -> Utilisateur:
    """Crée le compte et lui rattache les invitations déjà envoyées à cet e-mail.

    Un compte Google a une adresse vérifiée par Google.
    """
    user = Utilisateur(
        nom_user=nom,
        email_user=email,
        mdp_hash=mdp_hash,
        google_sub=google_sub,
        email_verifie=email_verifie or google_sub is not None,
    )
    db.add(user)
    try:
        db.flush()
        rattacher_invitations(db, user)
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, COMPTE_EXISTANT) from err
    db.refresh(user)
    return user


@router.get("/options", response_model=OptionsOut)
def options() -> OptionsOut:
    reglages = get_settings()
    return OptionsOut(
        courriel=reglages.courriel_configure,
        google_client_id=reglages.google_client_id or None,
    )


def _refuser_si_compte(db: Session, email: str) -> None:
    if find_by_email(db, email) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, COMPTE_EXISTANT)


@router.post(
    "/register", response_model=InscriptionOut, status_code=status.HTTP_202_ACCEPTED
)
def register(
    data: RegisterIn, db: DbSession, taches: BackgroundTasks
) -> InscriptionOut:
    """Enregistre la demande et envoie un code : le compte n'existe qu'une fois l'adresse
    prouvée (POST /register/code, avec le jeton de la réponse). Une nouvelle demande
    remplace la précédente et invalide son jeton."""
    if not get_settings().courriel_configure:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "L'inscription par e-mail n'est pas disponible sur ce serveur : "
            "utilise Google.",
        )
    email = data.email.lower()
    _refuser_si_compte(db, email)
    if courriel.est_reserve(email):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Cette adresse est une adresse d'exemple : elle ne peut pas recevoir "
            "d'e-mail.",
        )
    # Le mot de passe n'est haché qu'une fois la limite d'envois vérifiée.
    demande = demander_inscription(db, email, data.nom, data.mot_de_passe)
    if demande is None:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TROP_D_ENVOIS)
    code, jeton = demande
    taches.add_task(envoyer_code_inscription, email, code)
    return InscriptionOut(email=email, jeton_demande=jeton)


@router.post(
    "/register/code", response_model=AuthOut, status_code=status.HTTP_201_CREATED
)
def register_code(data: InscriptionCodeIn, db: DbSession) -> AuthOut:
    email = data.email.lower()
    demande = valider_inscription(db, email, data.code, data.jeton_demande)
    if demande is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODE_REFUSE)
    # Un compte a pu être créé avec Google entre-temps.
    _refuser_si_compte(db, email)
    nom, mdp_hash = demande
    return ouvrir_session(creer_compte(db, nom, email, mdp_hash, email_verifie=True))


def _renvoyer_code_inscription(email: str, jeton: str) -> None:
    with Session(backend.database.engine) as db:
        code = renouveler_inscription(db, email, jeton)
    if code:
        envoyer_code_inscription(email, code)


@router.post("/register/renvoyer", status_code=status.HTTP_204_NO_CONTENT)
def register_renvoyer(data: InscriptionJetonIn, taches: BackgroundTasks) -> Response:
    """Renvoie un code si une demande est en cours et que le jeton est le sien.

    Tout se fait après la réponse : ni son contenu ni sa durée ne disent s'il y a une
    demande pour cette adresse.
    """
    taches.add_task(_renvoyer_code_inscription, data.email.lower(), data.jeton_demande)
    return Response(status_code=status.HTTP_204_NO_CONTENT, background=taches)


@router.post("/login", response_model=AuthOut | CodeRequisOut)
def login(data: LoginIn, db: DbSession, taches: BackgroundTasks):
    compter_essai(db, data.email)
    user = find_by_email(db, data.email)
    if user is None:
        depenser_temps(data.mot_de_passe)
    if user is None or not verify_password(data.mot_de_passe, user.mdp_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "E-mail ou mot de passe incorrect."
        )
    oublier_essais(db, data.email)
    return ouvrir_ou_demander_code(db, taches, user)


def ouvrir_ou_demander_code(
    db: Session, taches: BackgroundTasks, user: Utilisateur
) -> AuthOut | CodeRequisOut:
    """Ouvre la session, ou envoie d'abord le code si la double authentification est active."""
    if user.double_auth:
        courriel.exiger_courriel()
        # Déjà un code envoyé il y a moins d'une minute : il reste valable.
        envoyer_code(db, taches, user, CONNEXION)
        return CodeRequisOut(
            jeton_code=creer_jeton_code(user.id_user, user.version_session)
        )
    return ouvrir_session(user)


def _en_attente_de_code(db: Session, jeton: str) -> Utilisateur:
    user = _utilisateur(db, lire_jeton_code(jeton))
    if user is None:
        # 400 et non 401 : il n'y a pas encore de session à fermer.
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Connexion expirée. Recommence du début."
        )
    return user


@router.post("/login/code", response_model=AuthOut)
def login_code(data: ConnexionCodeIn, db: DbSession) -> AuthOut:
    user = _en_attente_de_code(db, data.jeton_code)
    if not verifier_code(db, user.id_user, CONNEXION, data.code):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, CODE_REFUSE)
    marquer_verifie(db, user)
    db.commit()
    return ouvrir_session(user)


@router.post("/login/code/renvoyer", status_code=status.HTTP_204_NO_CONTENT)
def renvoyer_code(data: JetonCodeIn, db: DbSession, taches: BackgroundTasks) -> None:
    courriel.exiger_courriel()
    user = _en_attente_de_code(db, data.jeton_code)
    if not envoyer_code(db, taches, user, CONNEXION):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TROP_D_ENVOIS)


@router.get("/me", response_model=CompteOut)
def me(user: CurrentUser) -> Utilisateur:
    return user
