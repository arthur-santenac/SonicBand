"""Parcours complet d'utilisateurs, avec la vraie authentification."""

from datetime import date, timedelta

MOT_DE_PASSE = "motdepasse-de-test"


def entetes(session: dict) -> dict:
    return {"Authorization": f"Bearer {session['access_token']}"}


def inscrire(client, nom: str) -> dict:
    r = client.post(
        "/api/auth/register",
        json={
            "nom": nom,
            "email": f"{nom}@example.com",
            "mot_de_passe": MOT_DE_PASSE,
        },
    )
    assert r.status_code == 201, r.text
    return entetes(r.json())


def test_parcours_complet(client_reel):
    c = client_reel
    inscrire(c, "Freddie")

    refus = c.post(
        "/api/auth/login", json={"email": "freddie@example.com", "mot_de_passe": "faux"}
    )
    assert refus.status_code == 401
    r = c.post(
        "/api/auth/login",
        json={"email": "FREDDIE@example.com", "mot_de_passe": MOT_DE_PASSE},
    )
    freddie = entetes(r.json())
    assert c.get("/api/auth/me", headers=freddie).json()["nom_user"] == "Freddie"

    # Freddie crée un groupe et invite Brian, qui n'a pas encore de compte.
    groupe = c.post("/api/groupes", json={"nom": "Queen"}, headers=freddie).json()
    url = f"/api/groupes/{groupe['code_grp']}"
    r = c.post(
        f"{url}/invitations", json={"email": "brian@example.com"}, headers=freddie
    )
    assert r.status_code == 201

    brian = inscrire(c, "Brian")
    assert c.get(url, headers=brian).status_code == 404
    invitation = c.get("/api/invitations", headers=brian).json()[0]
    r = c.post(
        f"/api/invitations/{invitation['id_invit']}/accepter", headers=brian
    ).json()
    assert (r["nom_grp"], r["mon_role"], r["nb_membres"]) == ("Queen", "membre", 2)

    # Seul l'admin fixe une date ; chacun y répond.
    concert = {
        "type": "concert",
        "date_debut": str(date.today() + timedelta(days=10)),
        "heure_debut": "20:00",
        "heure_fin": "23:00",
        "lieu": "Wembley",
    }
    assert c.post(f"{url}/evenements", json=concert, headers=brian).status_code == 403
    evenement = c.post(f"{url}/evenements", json=concert, headers=freddie).json()
    r = c.put(
        f"{url}/evenements/{evenement['code_event']}/participation",
        json={"reponse": "present"},
        headers=brian,
    )
    assert r.status_code == 200

    vu = c.get(f"{url}/evenements", headers=freddie).json()[0]
    assert vu["titre"] == "Concert à Wembley"
    assert [m["nom_user"] for m in vu["presents"]] == ["Brian"]
    assert [m["nom_user"] for m in vu["sans_reponse"]] == ["Freddie"]


def test_sans_jeton_ou_avec_un_faux_jeton(client_reel):
    for chemin in (
        "/api/auth/me",
        "/api/groupes",
        "/api/groupes/1",
        "/api/invitations",
    ):
        assert client_reel.get(chemin).status_code == 401
        faux = {"Authorization": "Bearer faux"}
        assert client_reel.get(chemin, headers=faux).status_code == 401
