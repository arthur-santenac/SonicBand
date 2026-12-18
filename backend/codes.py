"""Codes à 6 chiffres envoyés par e-mail (mot de passe oublié, double authentification).

Un seul code valable par utilisateur et par usage. Il est stocké haché, expire au bout
de 10 minutes et n'accepte que 5 essais.
"""

import hashlib
import hmac
import secrets
from datetime import timedelta

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend import courriel
from backend.config import get_settings
from backend.models import CodeVerification, Utilisateur
from backend.tentatives import maintenant

REINITIALISATION = "reinitialisation"
CONNEXION = "connexion"
ACTIVATION = "activation"
RAPPELS = "rappels"
VERIFICATION = "verification"

CODE_REFUSE = "Code incorrect ou expiré. Demande un autre code."
TROP_D_ENVOIS = (
    "Un code vient d'être envoyé. Attends un peu avant d'en demander un autre."
)

DUREE_CODE = timedelta(minutes=10)
NB_MAX_ESSAIS_CODE = 5
DELAI_ENTRE_ENVOIS = timedelta(minutes=1)
NB_MAX_ENVOIS_PAR_HEURE = 5


def _hacher(id_user: int, usage: str, code: str) -> str:
    cle = get_settings().jwt_secret.encode()
    return hmac.new(
        cle, f"{id_user}:{usage}:{code}".encode(), hashlib.sha256
    ).hexdigest()


def _ligne(db: Session, id_user: int, usage: str) -> CodeVerification | None:
    return db.scalar(
        select(CodeVerification)
        .where(CodeVerification.id_user == id_user, CodeVerification.usage == usage)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def creer_code(db: Session, id_user: int, usage: str) -> str | None:
    """Nouveau code (l'ancien ne marche plus), ou None s'il y a eu trop d'envois."""
    heure = maintenant()
    db.execute(
        insert(CodeVerification)
        .values(
            id_user=id_user,
            usage=usage,
            code_hash="",
            expire_le=heure,
            nb_essais=0,
            nb_envois=0,
            premier_envoi=heure,
        )
        .on_conflict_do_nothing()
    )
    ligne = _ligne(db, id_user, usage)
    if ligne is None:
        db.rollback()
        return None
    if heure - ligne.premier_envoi >= timedelta(hours=1):
        ligne.nb_envois, ligne.premier_envoi = 0, heure
    dernier_envoi = ligne.expire_le - DUREE_CODE
    if ligne.nb_envois and (
        ligne.nb_envois >= NB_MAX_ENVOIS_PAR_HEURE
        or heure - dernier_envoi < DELAI_ENTRE_ENVOIS
    ):
        db.rollback()
        return None
    code = f"{secrets.randbelow(1_000_000):06d}"
    ligne.code_hash = _hacher(id_user, usage, code)
    ligne.expire_le = heure + DUREE_CODE
    ligne.nb_essais = 0
    ligne.nb_envois += 1
    db.commit()
    return code


def verifier_code(db: Session, id_user: int, usage: str, code: str) -> bool:
    """Vérifie un code. Un bon code ne sert qu'une fois."""
    ligne = _ligne(db, id_user, usage)
    if (
        ligne is None
        or ligne.expire_le <= maintenant()
        or ligne.nb_essais >= NB_MAX_ESSAIS_CODE
    ):
        db.rollback()
        return False
    ligne.nb_essais += 1
    valide = hmac.compare_digest(ligne.code_hash, _hacher(id_user, usage, code))
    if valide:
        db.delete(ligne)
    db.commit()
    return valide


SUJETS = {
    CONNEXION: "Ton code de connexion",
    ACTIVATION: "Ton code pour la double authentification",
    RAPPELS: "Ton code pour recevoir les rappels",
    VERIFICATION: "Ton code pour vérifier ton adresse",
}


def envoyer_code(
    db: Session, taches: BackgroundTasks, user: Utilisateur, usage: str
) -> bool:
    """Envoie un nouveau code après la réponse. False s'il y a eu trop d'envois."""
    code = creer_code(db, user.id_user, usage)
    if code is None:
        return False
    taches.add_task(
        courriel.envoyer,
        user.email_user,
        SUJETS[usage],
        f"Ton code : {code}\n\nIl est valable 10 minutes. Ne le donne à personne. "
        "Si tu n'as rien demandé, change ton mot de passe.",
    )
    return True
