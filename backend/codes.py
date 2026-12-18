"""Codes à 6 chiffres envoyés par e-mail (inscription, mot de passe oublié, double
authentification…).

Un seul code valable par utilisateur et par usage, ou par demande d'inscription. Il est
stocké haché, expire au bout de 10 minutes et n'accepte que 5 essais.
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Protocol

from fastapi import BackgroundTasks
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend import courriel
from backend.config import get_settings
from backend.models import CodeVerification, Inscription, Utilisateur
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
# Une demande d'inscription expirée depuis plus longtemps est effacée.
DUREE_CONSERVATION_INSCRIPTION = timedelta(days=1)


def _hacher(sujet: str, code: str) -> str:
    """HMAC du code, lié à son destinataire et à son usage (`sujet`)."""
    cle = get_settings().jwt_secret.encode()
    return hmac.new(cle, f"{sujet}:{code}".encode(), hashlib.sha256).hexdigest()


class _LigneCode(Protocol):
    """Colonnes communes à CodeVerification et à Inscription."""

    code_hash: str
    expire_le: datetime
    nb_essais: int
    nb_envois: int
    premier_envoi: datetime


def _renouveler(ligne: _LigneCode, sujet: str) -> str | None:
    """Nouveau code dans la ligne (l'ancien ne marche plus), ou None s'il y a eu trop
    d'envois. N'enregistre rien."""
    heure = maintenant()
    if heure - ligne.premier_envoi >= timedelta(hours=1):
        ligne.nb_envois, ligne.premier_envoi = 0, heure
    dernier_envoi = ligne.expire_le - DUREE_CODE
    if ligne.nb_envois and (
        ligne.nb_envois >= NB_MAX_ENVOIS_PAR_HEURE
        or heure - dernier_envoi < DELAI_ENTRE_ENVOIS
    ):
        return None
    code = f"{secrets.randbelow(1_000_000):06d}"
    ligne.code_hash = _hacher(sujet, code)
    ligne.expire_le = heure + DUREE_CODE
    ligne.nb_essais = 0
    ligne.nb_envois += 1
    return code


def _accepter(ligne: _LigneCode | None, sujet: str, code: str) -> bool | None:
    """Compare le code à celui de la ligne et compte l'essai.

    None (rien à enregistrer) si aucun code n'est valable : pas de ligne, code expiré
    ou trop d'essais.
    """
    if (
        ligne is None
        or ligne.expire_le <= maintenant()
        or ligne.nb_essais >= NB_MAX_ESSAIS_CODE
    ):
        return None
    ligne.nb_essais += 1
    return hmac.compare_digest(ligne.code_hash, _hacher(sujet, code))


def _sujet(id_user: int, usage: str) -> str:
    return f"{id_user}:{usage}"


def _ligne(db: Session, id_user: int, usage: str) -> CodeVerification | None:
    return db.scalar(
        select(CodeVerification)
        .where(CodeVerification.id_user == id_user, CodeVerification.usage == usage)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def _valeurs_initiales() -> dict:
    heure = maintenant()
    return {
        "code_hash": "",
        "expire_le": heure,
        "nb_essais": 0,
        "nb_envois": 0,
        "premier_envoi": heure,
    }


def creer_code(db: Session, id_user: int, usage: str) -> str | None:
    """Nouveau code (l'ancien ne marche plus), ou None s'il y a eu trop d'envois."""
    db.execute(
        insert(CodeVerification)
        .values(id_user=id_user, usage=usage, **_valeurs_initiales())
        .on_conflict_do_nothing()
    )
    ligne = _ligne(db, id_user, usage)
    code = ligne and _renouveler(ligne, _sujet(id_user, usage))
    if code is None:
        db.rollback()
        return None
    db.commit()
    return code


def verifier_code(db: Session, id_user: int, usage: str, code: str) -> bool:
    """Vérifie un code. Un bon code ne sert qu'une fois."""
    ligne = _ligne(db, id_user, usage)
    valide = _accepter(ligne, _sujet(id_user, usage), code)
    if valide is None:
        db.rollback()
        return False
    if valide:
        db.delete(ligne)
    db.commit()
    return valide


def _sujet_inscription(email: str) -> str:
    return f"{email}:inscription"


def _inscription(db: Session, email: str) -> Inscription | None:
    return db.scalar(
        select(Inscription)
        .where(Inscription.email_insc == email)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def demander_inscription(
    db: Session, email: str, nom: str, mdp_hash: str
) -> str | None:
    """Enregistre la demande (elle remplace celle d'avant) et renvoie son code.

    None s'il y a eu trop d'envois à cette adresse : rien ne change alors. Les demandes
    expirées depuis longtemps sont effacées au passage.
    """
    db.execute(
        delete(Inscription).where(
            Inscription.expire_le < maintenant() - DUREE_CONSERVATION_INSCRIPTION
        )
    )
    db.execute(
        insert(Inscription)
        .values(
            email_insc=email,
            nom_insc=nom,
            mdp_hash_insc=mdp_hash,
            **_valeurs_initiales(),
        )
        .on_conflict_do_nothing()
    )
    ligne = _inscription(db, email)
    code = ligne and _renouveler(ligne, _sujet_inscription(email))
    if code is None:
        db.rollback()
        return None
    ligne.nom_insc, ligne.mdp_hash_insc = nom, mdp_hash
    db.commit()
    return code


def renouveler_inscription(db: Session, email: str) -> str | None:
    """Nouveau code pour la demande en cours ; None sans demande ou après trop d'envois."""
    ligne = _inscription(db, email)
    code = ligne and _renouveler(ligne, _sujet_inscription(email))
    if code is None:
        db.rollback()
        return None
    db.commit()
    return code


def valider_inscription(db: Session, email: str, code: str) -> tuple[str, str] | None:
    """(nom, mot de passe haché) de la demande si le code est bon, et la demande est
    effacée ; sinon None."""
    ligne = _inscription(db, email)
    valide = _accepter(ligne, _sujet_inscription(email), code)
    if valide is None:
        db.rollback()
        return None
    demande = (ligne.nom_insc, ligne.mdp_hash_insc) if valide else None
    if valide:
        db.delete(ligne)
    db.commit()
    return demande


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


def envoyer_code_inscription(email: str, code: str) -> None:
    """Envoie le code d'inscription (bloquant : à appeler en tâche de fond)."""
    courriel.envoyer(
        email,
        "Ton code pour créer ton compte",
        f"Ton code : {code}\n\nIl est valable 10 minutes. Ne le donne à personne. "
        "Si tu n'as rien demandé, ignore ce message.",
    )
