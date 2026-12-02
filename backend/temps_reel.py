"""Mise à jour en temps réel : le serveur prévient les navigateurs ouverts qu'une donnée a changé.

Principe, volontairement simple :

1. Chaque onglet de l'application ouvre une connexion WebSocket sur `/api/temps-reel`
   et s'authentifie en envoyant son jeton dans le premier message.
2. Après chaque requête qui modifie des données (POST, PUT, PATCH, DELETE réussi),
   le middleware `MiddlewareTempsReel` envoie à tous les onglets connectés un petit
   message `{"type": "maj", "id_grp": 3}` (ou `"id_grp": null` hors d'un groupe).
3. L'onglet recharge alors, via l'API habituelle, ce qu'il affiche. Le message ne
   contient aucune donnée : chacun ne relit que ce que ses droits lui permettent de voir.

L'onglet qui a fait la modification n'est pas prévenu (il l'affiche déjà) : il envoie
son identifiant dans l'en-tête `X-Client-Id` de ses requêtes.

Les connexions sont gardées en mémoire : cela suppose un seul processus uvicorn, ce qui
est le cas avec `start.sh` et `docker-compose.yml`.
"""

import asyncio
import json
import re

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from backend.security import decode_access_token

router = APIRouter(prefix="/api", tags=["temps réel"])

METHODES_MODIFIANTES = {"POST", "PUT", "PATCH", "DELETE"}
# Requêtes qui ne changent rien pour les autres utilisateurs.
CHEMINS_IGNORES = {"/api/auth/login", "/api/auth/register"}
CHEMIN_GROUPE = re.compile(r"^/api/groupes/(\d+)(?:/|$)")
DELAI_AUTHENTIFICATION = 10  # secondes pour envoyer le jeton après l'ouverture


class Diffuseur:
    """Garde la liste des onglets connectés et leur envoie les notifications."""

    def __init__(self) -> None:
        # WebSocket -> identifiant de l'onglet (pour ne pas le prévenir de ses propres actions)
        self.connexions: dict[WebSocket, str] = {}

    def ajouter(self, ws: WebSocket, client: str) -> None:
        self.connexions[ws] = client

    def retirer(self, ws: WebSocket) -> None:
        self.connexions.pop(ws, None)

    async def diffuser(self, message: dict, sauf_client: str | None = None) -> None:
        cibles = [ws for ws, client in self.connexions.items() if not client or client != sauf_client]
        if not cibles:
            return
        texte = json.dumps(message)
        resultats = await asyncio.gather(
            *(ws.send_text(texte) for ws in cibles), return_exceptions=True
        )
        # Un onglet fermé sans prévenir : on l'oublie.
        for ws, resultat in zip(cibles, resultats, strict=True):
            if isinstance(resultat, Exception):
                self.retirer(ws)


diffuseur = Diffuseur()


def evenement_pour(chemin: str) -> dict:
    """Message envoyé aux onglets après une modification sur `chemin`."""
    trouve = CHEMIN_GROUPE.match(chemin)
    return {"type": "maj", "id_grp": int(trouve.group(1)) if trouve else None}


@router.websocket("/temps-reel")
async def temps_reel(ws: WebSocket) -> None:
    await ws.accept()
    try:
        # Premier message : {"token": "...", "client": "..."}. Le jeton n'est pas mis
        # dans l'URL pour ne pas apparaître dans les journaux du serveur.
        texte = await asyncio.wait_for(ws.receive_text(), timeout=DELAI_AUTHENTIFICATION)
        donnees = json.loads(texte)
        id_user = decode_access_token(str(donnees.get("token", "")))
        client = str(donnees.get("client", ""))[:100]
    except (TimeoutError, ValueError, AttributeError, WebSocketDisconnect):
        id_user = None
    if id_user is None:
        try:
            await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        except RuntimeError:
            pass  # déjà fermée par le navigateur
        return

    diffuseur.ajouter(ws, client)
    try:
        await ws.send_text(json.dumps({"type": "pret"}))
        # On garde la connexion ouverte ; les messages reçus (« ping ») sont ignorés.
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
            or scope["path"] in CHEMINS_IGNORES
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
