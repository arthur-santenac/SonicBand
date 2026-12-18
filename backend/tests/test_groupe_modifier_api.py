def test_un_admin_modifie_le_nom_et_la_description(ctx):
    url = f"/api/groupes/{ctx.code_grp}"
    r = ctx.client.patch(url, json={"nom": " Foo Fighters ", "description": " Rock "})
    assert r.status_code == 200
    assert (r.json()["nom_grp"], r.json()["description_grp"]) == (
        "Foo Fighters",
        "Rock",
    )
    assert ctx.client.get(url).json()["nom_grp"] == "Foo Fighters"
    r = ctx.client.patch(url, json={"nom": "Foo Fighters", "description": "  "})
    assert r.json()["description_grp"] is None
    assert ctx.client.patch(url, json={"nom": "  "}).status_code == 422


def test_modifier_un_groupe_est_reserve_aux_admins(ctx):
    url = f"/api/groupes/{ctx.code_grp}"
    ctx.courant["id"] = ctx.ids["Arthur"]
    assert ctx.client.patch(url, json={"nom": "X"}).status_code == 403
    ctx.courant["id"] = 999
    assert ctx.client.patch(url, json={"nom": "X"}).status_code == 404
