import pytest


@pytest.fixture
def checklist(ctx):
    """Un ampli du groupe prévu à une répétition ; `modifier` agit au nom d'un membre."""
    base = f"/api/groupes/{ctx.code_grp}"
    ampli = ctx.client.post(
        f"{base}/equipements", json={"nom_equipement": "Ampli"}
    ).json()
    ev = ctx.client.post(
        f"{base}/evenements",
        json={
            "type": "repetition",
            "date_debut": "2090-01-05",
            "toute_journee": True,
        },
    ).json()
    url = f"{base}/evenements/{ev['code_event']}/materiel"
    r = ctx.client.post(url, json={"id_equipement": ampli["id_equipement"]})
    assert r.json()[0]["apporte_par"] is None
    assert r.json()[0]["charge"] is False

    def modifier(nom, **corps):
        ctx.courant["id"] = ctx.ids.get(nom, 999)
        return ctx.client.patch(f"{url}/{ampli['id_equipement']}", json=corps)

    ctx.url_materiel = url
    ctx.modifier = modifier
    return ctx


def test_tout_membre_coche_et_se_propose(checklist):
    c = checklist
    arthur, louis = c.ids["Arthur"], c.ids["Louis"]
    ligne = c.modifier("Arthur", apporte_par=arthur).json()[0]
    assert ligne["apporte_par"] == {"id_user": arthur, "nom_user": "Arthur"}
    ligne = c.modifier("Louis", charge=True).json()[0]
    assert (ligne["charge"], ligne["apporte_par"]["nom_user"]) == (True, "Arthur")

    # Un membre ne décide pas pour les autres.
    assert c.modifier("Louis", apporte_par=louis).status_code == 403
    assert c.modifier("Louis", apporte_par=None).status_code == 403
    assert c.modifier("Arthur", apporte_par=louis).status_code == 403
    assert c.modifier("Arthur", apporte_par=None).json()[0]["apporte_par"] is None


def test_un_admin_designe_n_importe_quel_membre(checklist):
    c = checklist
    ligne = c.modifier("Paul", apporte_par=c.ids["Louis"]).json()[0]
    assert ligne["apporte_par"]["nom_user"] == "Louis"
    assert c.modifier("Paul", apporte_par=999).status_code == 404
    assert c.modifier("Inconnu", charge=True).status_code == 404


def test_un_musicien_qui_part_n_apporte_plus_rien(checklist):
    c = checklist
    c.modifier("Arthur", apporte_par=c.ids["Arthur"])
    c.client.post(f"/api/groupes/{c.code_grp}/quitter")
    c.courant["id"] = c.ids["Paul"]
    assert c.client.get(c.url_materiel).json()[0]["apporte_par"] is None
