import pytest
from backend.models import (
    Groupe,
    Morceau,
    RepertoireMorceau,
    Utilisateur,
    UtilisateurGroupe,
)
from sqlalchemy.orm import Session


@pytest.fixture
def repertoire_client(engine, api):
    with Session(engine) as db:
        user = Utilisateur(
            nom_user="Membre",
            email_user="membre@example.test",
            mdp_hash="hash",
        )
        groupe = Groupe(nom_grp="Sonic Band")
        db.add_all([user, groupe])
        db.flush()
        db.add(
            UtilisateurGroupe(
                id_user=user.id_user,
                id_grp=groupe.id_grp,
                role="admin",
            )
        )
        db.commit()
        user_id, group_id = user.id_user, groupe.code_grp

    with Session(engine) as db:
        outsider = Utilisateur(
            nom_user="Autre",
            email_user="autre@example.test",
            mdp_hash="hash",
        )
        db.add(outsider)
        db.commit()
        outsider_id = outsider.id_user

    api.courant["id"] = user_id
    return api.client, group_id, api.courant, engine, outsider_id


def test_group_members_can_manage_repertoires_and_songs(repertoire_client):
    client, group_id, _, _, _ = repertoire_client

    create_response = client.post(
        f"/api/groupes/{group_id}/repertoires",
        json={"nom_rep": "Setlist"},
    )
    assert create_response.status_code == 201
    repertoire = create_response.json()
    assert repertoire["nom_rep"] == "Setlist"
    assert repertoire["morceaux"] == []

    song_response = client.post(
        f"/api/groupes/{group_id}/repertoires/{repertoire['id_rep']}/morceaux",
        json={
            "titre_song": "Come Together",
            "compositeur": "The Beatles",
            "lien_youtube": "https://youtube.com/watch?v=example",
        },
    )
    assert song_response.status_code == 201
    song = song_response.json()
    assert song["position"] == 1
    assert song["lien_youtube"] == "https://youtube.com/watch?v=example"

    listed = client.get(f"/api/groupes/{group_id}/repertoires")
    assert listed.status_code == 200
    assert listed.json()[0]["morceaux"][0]["titre_song"] == "Come Together"

    delete_response = client.delete(
        f"/api/groupes/{group_id}/repertoires/{repertoire['id_rep']}"
        f"/morceaux/{song['id_song']}"
    )
    assert delete_response.status_code == 204
    assert (
        client.get(f"/api/groupes/{group_id}/repertoires").json()[0]["morceaux"] == []
    )


def test_repertoire_routes_are_limited_to_group_members(repertoire_client):
    client, group_id, current_user, engine, outsider_id = repertoire_client
    current_user["id"] = outsider_id

    response = client.get(f"/api/groupes/{group_id}/repertoires")
    assert response.status_code == 404


def test_repertoire_names_cannot_be_blank(repertoire_client):
    client, group_id, _, _, _ = repertoire_client
    response = client.post(
        f"/api/groupes/{group_id}/repertoires",
        json={"nom_rep": "   "},
    )
    assert response.status_code == 422


def test_duree_d_un_morceau_et_de_la_setlist(ctx):
    base = f"/api/groupes/{ctx.code_grp}"
    rep = ctx.client.post(f"{base}/repertoires", json={"nom_rep": "Rock"}).json()
    morceaux = f"{base}/repertoires/{rep['id_rep']}/morceaux"
    song = ctx.client.post(
        morceaux, json={"titre_song": "Lithium", "duree": 257}
    ).json()
    assert song["duree"] == 257
    url = f"{morceaux}/{song['id_song']}"
    assert ctx.client.patch(url, json={"duree": None}).json()["duree"] is None
    ctx.courant["id"] = ctx.ids["Arthur"]  # comme l'ajout, ouvert à tous les membres
    assert ctx.client.patch(url, json={"duree": 240}).json()["duree"] == 240
    for duree in (0, 6000, "3:45"):
        assert ctx.client.patch(url, json={"duree": duree}).status_code == 422
    assert ctx.client.patch(f"{morceaux}/999", json={"duree": 1}).status_code == 404
    ctx.courant["id"] = 999
    assert ctx.client.patch(url, json={"duree": 1}).status_code == 404

    ctx.courant["id"] = ctx.ids["Paul"]
    ev = ctx.client.post(
        f"{base}/evenements",
        json={"type": "concert", "date_debut": "2090-01-05", "toute_journee": True},
    ).json()
    assert ev["duree_visee"] is None
    event = f"{base}/evenements/{ev['code_event']}"
    setlist = ctx.client.post(f"{event}/setlist", json={"id_song": song["id_song"]})
    assert setlist.json()[0]["duree"] == 240
    r = ctx.client.patch(event, json={"duree_visee": 60})
    assert r.json()["duree_visee"] == 60
    assert ctx.client.patch(event, json={"duree_visee": 0}).status_code == 422
    assert (
        ctx.client.patch(event, json={"duree_visee": None}).json()["duree_visee"]
        is None
    )


def test_refuse_un_lien_qui_n_est_pas_une_page_web(ctx):
    base = f"/api/groupes/{ctx.code_grp}/repertoires"
    rep = ctx.client.post(base, json={"nom_rep": "Rock"}).json()
    for champ in ("lien_youtube", "url_img"):
        r = ctx.client.post(
            f"{base}/{rep['id_rep']}/morceaux",
            json={"titre_song": "Piège", champ: " JavaScript:alert(1)"},
        )
        assert r.status_code == 422


def _creer(ctx, nom, *titres):
    base = f"/api/groupes/{ctx.code_grp}/repertoires"
    rep = ctx.client.post(base, json={"nom_rep": nom}).json()
    url = f"{base}/{rep['id_rep']}"
    songs = [
        ctx.client.post(f"{url}/morceaux", json={"titre_song": t, "duree": 100}).json()
        for t in titres
    ]
    return url, songs


def test_modifie_un_morceau_sans_toucher_aux_champs_absents(ctx):
    url, [song] = _creer(ctx, "Rock", "Litium")
    morceau = f"{url}/morceaux/{song['id_song']}"
    ctx.courant["id"] = ctx.ids["Arthur"]
    r = ctx.client.patch(
        morceau, json={"titre_song": " Lithium ", "compositeur": "Nirvana"}
    )
    assert r.status_code == 200
    assert r.json()["titre_song"] == "Lithium"
    assert r.json()["compositeur"] == "Nirvana"
    assert r.json()["duree"] == 100
    r = ctx.client.patch(morceau, json={"compositeur": ""})
    assert r.json()["compositeur"] is None
    for corps in (
        {"titre_song": " "},
        {"titre_song": None},
        {"lien_youtube": "javascript:x"},
    ):
        assert ctx.client.patch(morceau, json=corps).status_code == 422


def test_renomme_un_repertoire(ctx):
    url, _ = _creer(ctx, "Rok")
    ctx.courant["id"] = ctx.ids["Arthur"]
    assert ctx.client.patch(url, json={"nom_rep": "Rock"}).json()["nom_rep"] == "Rock"
    assert ctx.client.patch(url, json={"nom_rep": " "}).status_code == 422
    ctx.courant["id"] = 999
    assert ctx.client.patch(url, json={"nom_rep": "X"}).status_code == 404
    assert ctx.client.delete(url).status_code == 404


def test_supprimer_un_repertoire_garde_les_morceaux_partages(ctx):
    rock, [seul, partage] = _creer(ctx, "Rock", "Seul", "Partagé")
    jazz, _ = _creer(ctx, "Jazz")
    with Session(ctx.engine) as db:
        db.add(
            RepertoireMorceau(
                id_rep=int(jazz.rsplit("/", 1)[1]), id_song=partage["id_song"]
            )
        )
        db.commit()
    assert ctx.client.delete(rock).status_code == 204
    reste = ctx.client.get(f"/api/groupes/{ctx.code_grp}/repertoires").json()
    assert [r["nom_rep"] for r in reste] == ["Jazz"]
    assert [m["titre_song"] for m in reste[0]["morceaux"]] == ["Partagé"]
    with Session(ctx.engine) as db:
        assert db.get(Morceau, seul["id_song"]) is None


def test_repertoire_d_un_autre_groupe_introuvable(ctx):
    url, _ = _creer(ctx, "Rock")
    autre = ctx.client.post("/api/groupes", json={"nom": "Autre"}).json()
    ailleurs = f"/api/groupes/{autre['code_grp']}/repertoires/{url.rsplit('/', 1)[1]}"
    assert ctx.client.patch(ailleurs, json={"nom_rep": "X"}).status_code == 404
    assert ctx.client.delete(ailleurs).status_code == 404
