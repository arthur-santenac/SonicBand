import asyncio
import json

import backend.temps_reel as temps_reel_module
import pytest
from backend.models import Utilisateur
from backend.security import create_access_token
from backend.temps_reel import Connexion, diffuseur, evenement_pour, temps_reel
from fastapi import WebSocket
from sqlalchemy import update
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect


def connecter(ctx, client_id="onglet-arthur", nom="Arthur"):
    ws = ctx.client.websocket_connect("/api/temps-reel")
    session = ws.__enter__()
    session.send_text(
        json.dumps({"token": create_access_token(ctx.ids[nom]), "client": client_id})
    )
    assert session.receive_json() == {"type": "pret"}
    return ws, session


@pytest.fixture
def kurt(ctx):
    """Un musicien qui ne fait pas partie du groupe de ctx."""
    with Session(ctx.engine) as db:
        user = Utilisateur(
            nom_user="Kurt", email_user="kurt@sonicband.fr", mdp_hash="h"
        )
        db.add(user)
        db.commit()
        ctx.ids["Kurt"] = user.id_user
    return ctx


def modifier_le_groupe(ctx):
    r = ctx.client.post(
        f"/api/groupes/{ctx.code_grp}/repertoires", json={"nom_rep": "Reprises"}
    )
    assert r.status_code == 201, r.text


def modifier_pour_tous(ctx):
    """Une modification hors groupe : tout le monde est prévenu."""
    assert ctx.client.post("/api/groupes", json={"nom": "Pixies"}).status_code == 201


def test_evenement_pour_extrait_le_groupe():
    assert evenement_pour("/api/groupes/k3F9xQ2pLm/evenements/Ab12Cd34Ef") == {
        "type": "maj",
        "code_grp": "k3F9xQ2pLm",
    }
    assert evenement_pour("/api/groupes/k3F9xQ2pLm") == {
        "type": "maj",
        "code_grp": "k3F9xQ2pLm",
    }
    assert evenement_pour("/api/groupes") == {"type": "maj", "code_grp": None}
    assert evenement_pour("/api/disponibilites/4") == {"type": "maj", "code_grp": None}
    # Un ancien id numérique n'est pas un code : rien à extraire.
    assert evenement_pour("/api/groupes/7") == {"type": "maj", "code_grp": None}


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
            f"/api/groupes/{ctx.code_grp}/repertoires",
            json={"nom_rep": "Reprises"},
            headers={"X-Client-Id": "onglet-paul"},
        )
        assert r.status_code == 201, r.text
        assert session.receive_json() == {"type": "maj", "code_grp": ctx.code_grp}
    finally:
        ws.__exit__(None, None, None)
    assert not diffuseur.connexions


def test_onglet_auteur_pas_notifie_et_lecture_ignoree(ctx):
    ws, session = connecter(ctx, client_id="onglet-paul")
    try:
        ctx.client.post(
            f"/api/groupes/{ctx.code_grp}/repertoires",
            json={"nom_rep": "Compos"},
            headers={"X-Client-Id": "onglet-paul"},
        )
        ctx.client.get(f"/api/groupes/{ctx.code_grp}/repertoires")
        r = ctx.client.post(f"/api/groupes/{ctx.code_grp}/repertoires", json={})
        assert r.status_code == 422
        ctx.client.post("/api/groupes", json={"nom": "Pixies"})
        assert session.receive_json() == {"type": "maj", "code_grp": None}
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


def test_un_musicien_hors_du_groupe_n_est_pas_prevenu(kurt):
    ws, session = connecter(kurt, client_id="onglet-kurt", nom="Kurt")
    try:
        modifier_le_groupe(kurt)
        modifier_pour_tous(kurt)
        # Le premier message reçu est celui de la modification hors groupe.
        assert session.receive_json() == {"type": "maj", "code_grp": None}
    finally:
        ws.__exit__(None, None, None)


def test_un_invite_est_prevenu_de_son_invitation(kurt):
    ws, session = connecter(kurt, client_id="onglet-kurt", nom="Kurt")
    try:
        r = kurt.client.post(
            f"/api/groupes/{kurt.code_grp}/invitations",
            json={"email": "kurt@sonicband.fr"},
        )
        assert r.status_code == 201, r.text
        assert session.receive_json() == {"type": "maj", "code_grp": kurt.code_grp}
    finally:
        ws.__exit__(None, None, None)


def test_un_membre_retire_est_prevenu(ctx):
    ws, session = connecter(ctx)
    try:
        r = ctx.client.delete(
            f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}",
            # Seules les requêtes avec un jeton font calculer les destinataires d'avant.
            headers={"Authorization": "Bearer remplace-par-les-tests"},
        )
        assert r.status_code == 204, r.text
        assert session.receive_json() == {"type": "maj", "code_grp": ctx.code_grp}
    finally:
        ws.__exit__(None, None, None)


def test_la_connexion_s_arrete_quand_la_session_est_fermee(ctx):
    ws, session = connecter(ctx)
    try:
        # Comme après un changement de mot de passe : les anciens jetons ne valent plus.
        with Session(ctx.engine) as db:
            db.execute(
                update(Utilisateur)
                .where(Utilisateur.id_user == ctx.ids["Arthur"])
                .values(version_session=Utilisateur.version_session + 1)
            )
            db.commit()
        modifier_le_groupe(ctx)
        with pytest.raises(WebSocketDisconnect) as exc:
            session.receive_text()
        assert exc.value.code == 1008
    finally:
        ws.__exit__(None, None, None)
    assert not diffuseur.connexions


def test_la_connexion_s_arrete_a_l_expiration_du_jeton(ctx, monkeypatch):
    monkeypatch.setattr(
        "backend.temps_reel.lire_session",
        lambda _jeton: (ctx.ids["Arthur"], 0, 0),
    )
    ws, session = connecter(ctx)
    try:
        with pytest.raises(WebSocketDisconnect) as exc:
            session.receive_text()
        assert exc.value.code == 1008
    finally:
        ws.__exit__(None, None, None)


def test_un_onglet_ouvert_pendant_une_diffusion_reste_connecte(ctx, monkeypatch):
    ws, session = connecter(ctx)

    class OngletArrive:
        recus = []

        async def send_text(self, texte):
            self.recus.append(json.loads(texte))

    arrive = OngletArrive()
    lire_versions = temps_reel_module._versions

    def versions_puis_arrivee(ids):
        # Un autre onglet se connecte pendant la lecture des versions.
        diffuseur.ajouter(arrive, Connexion("onglet-louis", ctx.ids["Louis"], 0))
        return lire_versions(ids)

    monkeypatch.setattr(temps_reel_module, "_versions", versions_puis_arrivee)
    try:
        modifier_le_groupe(ctx)
        assert session.receive_json() == {"type": "maj", "code_grp": ctx.code_grp}
        assert arrive in diffuseur.connexions
        assert arrive.recus == [{"type": "maj", "code_grp": ctx.code_grp}]
    finally:
        diffuseur.retirer(arrive)
        ws.__exit__(None, None, None)
