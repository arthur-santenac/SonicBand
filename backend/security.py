from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from backend.config import get_settings

_HACHE_FACTICE = bcrypt.hashpw(b"aucun compte", bcrypt.gensalt()).decode("utf-8")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def depenser_temps(password: str) -> None:
    """Même durée qu'une vraie vérification, quand il n'y a pas de compte à vérifier."""
    verify_password(password, _HACHE_FACTICE)


def verify_password(password: str, password_hash: str | None) -> bool:
    if password_hash is None:  # compte créé avec Google
        depenser_temps(password)
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, version: int = 0) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "v": version,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


DUREE_JETON_CODE = timedelta(minutes=15)


def creer_jeton_code(user_id: int, version: int) -> str:
    """Jeton d'une connexion en attente du code : il ne donne accès à rien d'autre."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "v": version,
        "usage": "code",
        "iat": now,
        "exp": now + DUREE_JETON_CODE,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _decoder(token: str, usage: str | None) -> tuple[int, int, int] | None:
    """Id utilisateur, version de session et expiration (timestamp) d'un jeton valide."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        if payload.get("usage") != usage:
            return None
        return int(payload["sub"]), int(payload.get("v", 0)), int(payload["exp"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        return None


def lire_jeton_code(token: str) -> tuple[int, int] | None:
    contenu = _decoder(token, "code")
    return contenu[:2] if contenu else None


def decode_access_token(token: str) -> tuple[int, int] | None:
    """Id utilisateur et version de session du jeton, ou None s'il est invalide/expiré."""
    contenu = _decoder(token, None)
    return contenu[:2] if contenu else None


def lire_session(token: str) -> tuple[int, int, int] | None:
    """Comme decode_access_token, avec en plus l'expiration du jeton (timestamp)."""
    return _decoder(token, None)
