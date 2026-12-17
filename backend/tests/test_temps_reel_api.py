import asyncio
import json

import pytest
from backend.security import create_access_token
from backend.temps_reel import diffuseur, evenement_pour, temps_reel
from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect


def connecter(ctx, client_id="onglet-arthur", nom="Arthur"):
    ws = ctx.client.websocket_connect("/api/temps-reel")
    session = ws.__enter__()
    session.send_text(
        json.dumps({"token": create_access_token(ctx.ids[nom]), "client": client_id})
    )
    assert session.receive_json() == {"type": "pret"}
    return ws, session


def test_evenement_pour_extrait_le_groupe():
    assert evenement_pour("/api/groupes/12/evenements/3") == {
        "type": "maj",
        "id_grp": 12,
    }
    assert evenement_pour("/api/groupes/7") == {"type": "maj", "id_grp": 7}
    assert evenement_pour("/api/groupes") == {"type": "maj", "id_grp": None}
    assert evenement_pour("/api/disponibilites/4") == {"type": "maj", "id_grp": None}


def test_jeton_invalide_refuse(ctx):
    with ctx.client.websocket_connect("/api/temps-reel") as ws:
        ws.send_text(json.dumps({"token": "faux", "client": "x"}))
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
    assert exc.value.code == 1008
    assert not diffuseur.connexions


def test_modification_notifie_les_autres_onglets(ctx):
    ws, session = connecter(ctx)
    try:
        r = ctx.client.post(
            f"/api/groupes/{ctx.id_grp}/repertoires",
            json={"nom_rep": "Reprises"},
            headers={"X-Client-Id": "onglet-paul"},
        )
        assert r.status_code == 201, r.text
        assert session.receive_json() == {"type": "maj", "id_grp": ctx.id_grp}
    finally:
        ws.__exit__(None, None, None)
    assert not diffuseur.connexions


def test_onglet_auteur_pas_notifie_et_lecture_ignoree(ctx):
    ws, session = connecter(ctx, client_id="onglet-paul")
    try:
        ctx.client.post(
            f"/api/groupes/{ctx.id_grp}/repertoires",
            json={"nom_rep": "Compos"},
            headers={"X-Client-Id": "onglet-paul"},
        )
        ctx.client.get(f"/api/groupes/{ctx.id_grp}/repertoires")
        r = ctx.client.post(f"/api/groupes/{ctx.id_grp}/repertoires", json={})
        assert r.status_code == 422
        ctx.client.post("/api/groupes", json={"nom": "Pixies"})
        assert session.receive_json() == {"type": "maj", "id_grp": None}
    finally:
        ws.__exit__(None, None, None)


def test_onglet_ferme_avant_de_s_authentifier():
    """Le navigateur coupe avant d'envoyer son jeton : aucune erreur ne doit remonter."""
    recus = iter(
        [{"type": "websocket.connect"}, {"type": "websocket.disconnect", "code": 1001}]
    )
    envoyes = []

    async def receive():
        return next(recus)

    async def send(message):
        envoyes.append(message["type"])
        # Comme uvicorn : écrire sur une connexion déjà coupée lève une OSError.
        if message["type"] == "websocket.close":
            raise OSError

    asyncio.run(temps_reel(WebSocket({"type": "websocket"}, receive, send)))
    assert envoyes == ["websocket.accept", "websocket.close"]
