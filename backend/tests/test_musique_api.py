"""Liens d'écoute, plateforme préférée, morceau réutilisé et recherche iTunes."""

from urllib.error import URLError

import pytest
from backend import musique


def _rep(ctx, nom):
    base = f"/api/groupes/{ctx.code_grp}/repertoires"
    return f"{base}/{ctx.client.post(base, json={'nom_rep': nom}).json()['id_rep']}"


def test_liens_spotify_et_apple_verifies(ctx):
    rock = _rep(ctx, "Rock")
    bons = {
        "titre_song": "Lithium",
        "lien_spotify": "https://open.spotify.com/track/1",
        "lien_apple": "https://music.apple.com/fr/album/x?i=1",
    }
    r = ctx.client.post(f"{rock}/morceaux", json=bons)
    assert r.status_code == 201
    assert r.json()["lien_spotify"] == bons["lien_spotify"]
    for champ, faux in (
        ("lien_spotify", "https://evil.com/open.spotify.com/track/1"),
        ("lien_spotify", "http://open.spotify.com/track/1"),
        ("lien_apple", "https://music.apple.com.evil.com/x"),
        ("lien_apple", "javascript:alert(1)"),
    ):
        corps = {"titre_song": "Piège", champ: faux}
        assert ctx.client.post(f"{rock}/morceaux", json=corps).status_code == 422


def test_reutiliser_un_morceau_d_un_autre_repertoire(ctx):
    rock, live = _rep(ctx, "Rock"), _rep(ctx, "Live")
    song = ctx.client.post(
        f"{rock}/morceaux", json={"titre_song": "Lithium", "duree": 257}
    ).json()
    ctx.courant["id"] = ctx.ids["Arthur"]
    r = ctx.client.post(f"{live}/morceaux/{song['id_song']}")
    assert r.status_code == 201
    assert (r.json()["id_song"], r.json()["duree"], r.json()["position"]) == (
        song["id_song"],
        257,
        1,
    )
    assert ctx.client.post(f"{live}/morceaux/{song['id_song']}").status_code == 409
    ctx.client.patch(f"{live}/morceaux/{song['id_song']}", json={"duree": 260})
    reps = ctx.client.get(f"/api/groupes/{ctx.code_grp}/repertoires").json()
    assert [r["morceaux"][0]["duree"] for r in reps] == [260, 260]


def test_on_ne_reutilise_pas_le_morceau_d_un_autre_groupe(ctx):
    autre = ctx.client.post("/api/groupes", json={"nom": "Autre"}).json()
    base = f"/api/groupes/{autre['code_grp']}/repertoires"
    rep = ctx.client.post(base, json={"nom_rep": "Secret"}).json()
    song = ctx.client.post(
        f"{base}/{rep['id_rep']}/morceaux", json={"titre_song": "Inédit"}
    ).json()
    rock = _rep(ctx, "Rock")
    assert ctx.client.post(f"{rock}/morceaux/{song['id_song']}").status_code == 404
    ctx.courant["id"] = ctx.ids["Arthur"]  # pas membre du groupe « Autre »
    url = f"{base}/{rep['id_rep']}/morceaux/{song['id_song']}"
    assert ctx.client.post(url).status_code == 404


def test_plateforme_preferee(client_reel):
    r = client_reel.post(
        "/api/auth/register",
        json={"nom": "Paul", "email": "paul@example.com", "mot_de_passe": "x" * 8},
    )
    session = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert r.json()["utilisateur"]["plateforme_musique"] is None
    url = "/api/auth/plateforme"
    r = client_reel.put(url, json={"plateforme": "spotify"}, headers=session)
    assert r.json()["plateforme_musique"] == "spotify"
    assert (
        client_reel.put(url, json={"plateforme": "deezer"}, headers=session).status_code
        == 422
    )
    r = client_reel.put(url, json={"plateforme": None}, headers=session)
    assert r.json()["plateforme_musique"] is None


REPONSE = {
    "results": [
        {
            "kind": "song",
            "trackName": "Lithium",
            "artistName": "Nirvana",
            "collectionName": "Nevermind",
            "trackTimeMillis": 257048,
            "trackViewUrl": "https://music.apple.com/fr/album/lithium/1?i=2",
            "artworkUrl100": "https://is1-ssl.mzstatic.com/image/100x100bb.jpg",
        },
        {"kind": "music-video", "trackName": "Clip"},
        {
            "kind": "song",
            "trackName": "Sans lien sûr",
            "trackViewUrl": "javascript:alert(1)",
            "trackTimeMillis": "longue",
        },
    ]
}


@pytest.fixture
def itunes(monkeypatch):
    appels = []
    musique._cache.clear()
    musique._appels.clear()

    def faux(terme):
        appels.append(terme)
        return REPONSE

    monkeypatch.setattr(musique, "interroger_itunes", faux)
    return appels


def test_recherche_dans_le_catalogue_d_apple(ctx, itunes):
    r = ctx.client.get("/api/musique/recherche", params={"q": "  Nirvana   Lithium "})
    assert r.status_code == 200
    assert r.json() == [
        {
            "titre": "Lithium",
            "artiste": "Nirvana",
            "album": "Nevermind",
            "duree": 257,
            "pochette": "https://is1-ssl.mzstatic.com/image/100x100bb.jpg",
            "lien_apple": "https://music.apple.com/fr/album/lithium/1?i=2",
        },
        {
            "titre": "Sans lien sûr",
            "artiste": None,
            "album": None,
            "duree": None,
            "pochette": None,
            "lien_apple": None,
        },
    ]
    ctx.client.get("/api/musique/recherche", params={"q": "nirvana lithium"})
    assert itunes == ["nirvana lithium"]  # la deuxième réponse vient du cache
    assert (
        ctx.client.get("/api/musique/recherche", params={"q": "x"}).status_code == 422
    )


def test_recherche_limitee_et_service_indisponible(ctx, itunes, monkeypatch):
    for i in range(musique.NB_MAX_PAR_MINUTE):
        ctx.client.get("/api/musique/recherche", params={"q": f"titre {i}"})
    r = ctx.client.get("/api/musique/recherche", params={"q": "un de trop"})
    assert r.status_code == 429

    musique._appels.clear()

    def en_panne(_terme):
        raise URLError("hors ligne")

    monkeypatch.setattr(musique, "interroger_itunes", en_panne)
    r = ctx.client.get("/api/musique/recherche", params={"q": "lithium"})
    assert r.status_code == 503
    assert "à la main" in r.json()["detail"]


def test_recherche_reservee_aux_comptes(client_reel):
    assert (
        client_reel.get("/api/musique/recherche", params={"q": "abc"}).status_code
        == 401
    )
