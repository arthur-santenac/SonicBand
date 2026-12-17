import asyncio
import json
import re
from contextlib import suppress

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

import backend.database
from backend.auth import utilisateur_du_jeton

router = APIRouter(prefix="/api", tags=["temps réel"])

METHODES_MODIFIANTES = {"POST", "PUT", "PATCH", "DELETE"}

# Ces routes ne concernent que leur auteur.
PREFIXES_IGNORES = ("/api/auth/", "/api/notifications")
# Le nom affiché et le compte, eux, sont visibles dans tous ses groupes.
CHEMINS_PARTAGES = ("/api/auth/nom", "/api/auth/compte/supprimer")
CHEMIN_GROUPE = re.compile(r"^/api/groupes/(\d+)(?:/|$)")
DELAI_AUTHENTIFICATION = 10


class Diffuseur:
    """Garde la liste des onglets connectés et leur envoie les notifications."""

    def __init__(self) -> None:
        self.connexions: dict[WebSocket, str] = {}

    def ajouter(self, ws: WebSocket, client: str) -> None:
        self.connexions[ws] = client

    def retirer(self, ws: WebSocket) -> None:
        self.connexions.pop(ws, None)

    async def diffuser(self, message: dict, sauf_client: str | None = None) -> None:
        cibles = [
            ws
            for ws, client in self.connexions.items()
            if not client or client != sauf_client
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
    return {"type": "maj", "id_grp": int(trouve.group(1)) if trouve else None}


def _jeton_valide(jeton: str) -> bool:
    with Session(backend.database.engine) as db:
        return utilisateur_du_jeton(db, jeton) is not None


@router.websocket("/temps-reel")
async def temps_reel(ws: WebSocket) -> None:
    await ws.accept()
    try:
        texte = await asyncio.wait_for(
            ws.receive_text(), timeout=DELAI_AUTHENTIFICATION
        )
        donnees = json.loads(texte)
        valide = await asyncio.to_thread(_jeton_valide, str(donnees.get("token", "")))
        client = str(donnees.get("client", ""))[:100]
    except (TimeoutError, ValueError, AttributeError, WebSocketDisconnect):
        valide = False
    if not valide:
        with suppress(RuntimeError, WebSocketDisconnect):
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    diffuseur.ajouter(ws, client)
    try:
        await ws.send_text(json.dumps({"type": "pret"}))
        while True:
            await ws.receive_text()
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

        await self.app(scope, receive, envoyer)

        if statut["code"] < 400:
            client = None
            for nom, valeur in scope.get("headers", []):
                if nom == b"x-client-id":
                    client = valeur.decode("latin-1")
                    break
            await diffuseur.diffuser(evenement_pour(scope["path"]), sauf_client=client)
