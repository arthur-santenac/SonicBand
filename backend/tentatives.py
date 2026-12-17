"""Limite des tentatives de connexion : 5 échecs pour un e-mail bloquent 1 heure.

L'essai est compté avant de vérifier le mot de passe, puis effacé s'il est bon : des
essais envoyés en parallèle ne peuvent donc pas dépasser la limite. Les e-mails sans
compte sont comptés de la même façon, pour ne pas révéler lesquels existent.
"""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.models import TentativeConnexion

NB_MAX_ESSAIS = 5
DUREE_BLOCAGE = timedelta(hours=1)


def maintenant() -> datetime:
    """Heure UTC sans fuseau, comme les dates stockées dans la base."""
    return datetime.now(UTC).replace(tzinfo=None)


def compter_essai(db: Session, email: str) -> None:
    """Compte un essai, ou le refuse (429) si l'e-mail est bloqué."""
    email = email.lower()
    heure = maintenant()
    # Les lignes périmées ne servent plus : la table ne grossit pas indéfiniment.
    db.execute(
        delete(TentativeConnexion).where(
            TentativeConnexion.dernier_essai < heure - DUREE_BLOCAGE
        )
    )
    db.execute(
        insert(TentativeConnexion)
        .values(email=email, nb_essais=0, dernier_essai=heure)
        .on_conflict_do_nothing()
    )
    ligne = db.scalar(
        select(TentativeConnexion)
        .where(TentativeConnexion.email == email)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if ligne is not None and ligne.nb_essais >= NB_MAX_ESSAIS:
        reste = ligne.dernier_essai + DUREE_BLOCAGE - heure
        db.commit()
        minutes = max(1, -(-int(reste.total_seconds()) // 60))
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Trop d'essais de connexion. Réessaie dans {minutes} min.",
            headers={"Retry-After": str(minutes * 60)},
        )
    if ligne is not None:
        ligne.nb_essais += 1
        ligne.dernier_essai = heure
    db.commit()


def oublier_essais(db: Session, email: str) -> None:
    """Connexion réussie ou mot de passe réinitialisé : on repart de zéro."""
    db.execute(
        delete(TentativeConnexion).where(TentativeConnexion.email == email.lower())
    )
    db.commit()
