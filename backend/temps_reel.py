import asyncio
import json
import re
import time
from contextlib import suppress
from dataclasses import dataclass

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.orm import Session

import backend.database
from backend.auth import utilisateur_du_jeton
from backend.codes_publics import LONGUEUR_CODE
from backend.groupes import EN_ATTENTE
from backend.models import Groupe, Invitation, Utilisateur, UtilisateurGroupe
from backend.security import lire_session

router = APIRouter(prefix="/api", tags=["temps réel"])

METHODES_MODIFIANTES = {"POST", "PUT", "PATCH", "DELETE"}

# Ces routes ne concernent que leur auteur.
PREFIXES_IGNORES = ("/api/auth/", "/api/notifications")
# Le nom affiché et le compte, eux, sont visibles dans tous ses groupes.
CHEMINS_PARTAGES = ("/api/auth/nom", "/api/auth/compte/supprimer")
# Code public du groupe (voir codes_publics.py).
CHEMIN_GROUPE = re.compile(rf"^/api/groupes/([A-Za-z0-9]{{{LONGUEUR_CODE}}})(?:/|$)")
DELAI_AUTHENTIFICATION = 10


@dataclass
class Connexion:
    """Un onglet connecté : son identifiant d'onglet et la session qui l'a ouvert."""

    client: str
    id_user: int
    version: int


def _versions(ids: set[int]) -> dict[int, int]:
    """Version de session actuelle de ces utilisateurs (absents : compte supprimé)."""
    with Session(backend.database.engine) as db:
        lignes = db.execute(
            select(Utilisateur.id_user, Utilisateur.version_session).where(
                Utilisateur.id_user.in_(ids)
            )
        )
        return {id_user: version for id_user, version in lignes}


class Diffuseur:
    """Garde la liste des onglets connectés et leur envoie les notifications."""

    def __init__(self) -> None:
        self.connexions: dict[WebSocket, Connexion] = {}

    def ajouter(self, ws: WebSocket, connexion: Connexion) -> None:
        self.connexions[ws] = connexion

    def retirer(self, ws: WebSocket) -> None:
        self.connexions.pop(ws, None)

    async def _fermer_sessions_terminees(self) -> None:
        """Ferme, sans rien leur envoyer, les onglets dont la session a été fermée.

        Mot de passe changé ou réinitialisé, compte supprimé : le jeton ne vaut plus rien,
        la connexion ouverte avec lui non plus.
        """
        # Instantané : un onglet ouvert pendant la requête n'est pas jugé sans être lu.
        connexions = list(self.connexions.items())
        versions = await asyncio.to_thread(
            _versions, {c.id_user for _, c in connexions}
        )
        terminees = [ws for ws, c in connexions if versions.get(c.id_user) != c.version]
        for ws in terminees:
            self.retirer(ws)
            with suppress(RuntimeError, OSError, WebSocketDisconnect):
                await ws.close(code=status.WS_1008_POLICY_VIOLATION)

    async def diffuser(
        self,
        message: dict,
        sauf_client: str | None = None,
        destinataires: set[int] | None = None,
    ) -> None:
        """Envoie `message` aux onglets ; `destinataires` : seulement à ces utilisateurs."""
        if not self.connexions:
            return
        await self._fermer_sessions_terminees()
        cibles = [
            ws
            for ws, c in self.connexions.items()
            if (not c.client or c.client != sauf_client)
            and (destinataires is None or c.id_user in destinataires)
        ]
        if not cibles:
            return
        texte = json.dumps(message)
        resultats = await asyncio.gather(
            *(ws.send_text(texte) for ws in cibles), return_exceptions=True
        )
        for ws, resultat in zip(cibles, resultats, strict=True):
            if isinstance(resultat, Exception):
                self.retirer(ws)


diffuseur = Diffuseur()


def evenement_pour(chemin: str) -> dict:
    """Message envoyé aux onglets après une modification sur `chemin`."""
    trouve = CHEMIN_GROUPE.match(chemin)
    return {"type": "maj", "code_grp": trouve.group(1) if trouve else None}


def destinataires_du_groupe(code_grp: str) -> set[int]:
    """Ceux qui voient le groupe : ses membres et les invités qui n'ont pas répondu."""
    with Session(backend.database.engine) as db:
        id_grp = db.scalar(select(Groupe.id_grp).where(Groupe.code_grp == code_grp))
        if id_grp is None:
            return set()
        membres = db.scalars(
            select(UtilisateurGroupe.id_user).where(UtilisateurGroupe.id_grp == id_grp)
        )
        invites = db.scalars(
            select(Invitation.id_user).where(
                Invitation.id_grp == id_grp,
                Invitation.statut == EN_ATTENTE,
                Invitation.id_user.is_not(None),
            )
        )
        return set(membres) | set(invites)


def _session_du_jeton(jeton: str) -> tuple[int, int, int] | None:
    """Utilisateur, version et expiration d'un jeton dont la session est encore ouverte."""
    contenu = lire_session(jeton)
    if contenu is None:
        return None
    with Session(backend.database.engine) as db:
        if utilisateur_du_jeton(db, jeton) is None:
            return None
    return contenu


async def _refuser(ws: WebSocket) -> None:
    with suppress(RuntimeError, OSError, WebSocketDisconnect):
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)


@router.websocket("/temps-reel")
async def temps_reel(ws: WebSocket) -> None:
    await ws.accept()
    try:
        texte = await asyncio.wait_for(
            ws.receive_text(), timeout=DELAI_AUTHENTIFICATION
        )
        donnees = json.loads(texte)
        session = await asyncio.to_thread(
            _session_du_jeton, str(donnees.get("token", ""))
        )
        client = str(donnees.get("client", ""))[:100]
    except (TimeoutError, ValueError, AttributeError, WebSocketDisconnect):
        session = None
    if session is None:
        await _refuser(ws)
        return

    id_user, version, expiration = session
    diffuseur.ajouter(ws, Connexion(client, id_user, version))
    try:
        await ws.send_text(json.dumps({"type": "pret"}))
        while True:
            # À l'expiration du jeton, la connexion s'arrête avec lui.
            reste = expiration - time.time()
            if reste <= 0:
                await _refuser(ws)
                return
            await asyncio.wait_for(ws.receive_text(), timeout=reste)
    except TimeoutError:
        await _refuser(ws)
    except WebSocketDisconnect:
        pass
    finally:
        diffuseur.retirer(ws)


class MiddlewareTempsReel:
    """Middleware ASGI : après une modification réussie, prévient les autres onglets."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if (
            scope["type"] != "http"
            or scope["method"] not in METHODES_MODIFIANTES
            or not scope["path"].startswith("/api/")
            or (
                scope["path"].startswith(PREFIXES_IGNORES)
                and scope["path"] not in CHEMINS_PARTAGES
            )
        ):
            await self.app(scope, receive, send)
            return

        statut = {"code": 500}

        async def envoyer(message) -> None:
            if message["type"] == "http.response.start":
                statut["code"] = message["status"]
            await send(message)

        message = evenement_pour(scope["path"])
        code_grp = message["code_grp"]
        entetes = dict(scope.get("headers", []))
        # Calculés avant la requête aussi : un groupe supprimé ou un membre retiré n'y
        # figurent plus après, et doivent pourtant être prévenus. Une requête sans jeton
        # sera refusée : inutile d'interroger la base pour elle.
        avant = (
            await asyncio.to_thread(destinataires_du_groupe, code_grp)
            if code_grp is not None
            and diffuseur.connexions
            and b"authorization" in entetes
            else set()
        )

        await self.app(scope, receive, envoyer)

        if statut["code"] < 400:
            client = entetes.get(b"x-client-id")
            client = client.decode("latin-1") if client is not None else None
            destinataires = None
            if code_grp is not None and diffuseur.connexions:
                apres = await asyncio.to_thread(destinataires_du_groupe, code_grp)
                destinataires = avant | apres
            await diffuseur.diffuser(
                message, sauf_client=client, destinataires=destinataires
            )
