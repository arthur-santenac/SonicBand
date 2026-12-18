def changer(ctx, nom, fonctions):
    return ctx.client.put(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids[nom]}/fonctions",
        json={"fonctions": fonctions},
    )


def lire(ctx):
    membres = ctx.client.get(f"/api/groupes/{ctx.code_grp}/membres").json()["membres"]
    return {m["nom_user"]: m["fonctions"] for m in membres}


def test_chacun_les_siens_et_un_admin_ceux_de_tous(ctx):
    r = changer(ctx, "Arthur", ["Guitare", " guitare ", "Chant"])
    assert r.json() == {"fonctions": ["Chant", "Guitare"]}
    ctx.courant["id"] = ctx.ids["Arthur"]
    assert changer(ctx, "Arthur", ["Technicien son"]).status_code == 200
    assert changer(ctx, "Louis", ["Batterie"]).status_code == 403
    assert lire(ctx) == {"Paul": [], "Arthur": ["Technicien son"], "Louis": []}


def test_valeurs_refusees(ctx):
    for fonctions in (["  "], ["x" * 51], [str(i) for i in range(11)]):
        assert changer(ctx, "Paul", fonctions).status_code == 422


def test_hors_du_groupe(ctx):
    r = ctx.client.put(
        f"/api/groupes/{ctx.code_grp}/membres/999/fonctions", json={"fonctions": []}
    )
    assert r.status_code == 404
    ctx.courant["id"] = 999
    assert changer(ctx, "Paul", ["Chant"]).status_code == 404


def test_effacees_quand_le_musicien_est_retire(ctx):
    changer(ctx, "Arthur", ["Guitare"])
    url = f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}"
    assert ctx.client.delete(url).status_code == 204
    assert lire(ctx) == {"Paul": [], "Louis": []}
