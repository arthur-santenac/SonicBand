from backend.migrations import mettre_a_jour_schema
from sqlalchemy import text


def _roles(ctx):
    data = ctx.client.get(f"/api/groupes/{ctx.code_grp}/membres").json()
    return {m["nom_user"]: m["role"] for m in data["membres"]}


def test_le_createur_est_admin(ctx):
    assert ctx.groupe["mon_role"] == "admin"
    assert _roles(ctx) == {"Paul": "admin", "Arthur": "membre", "Louis": "membre"}


def test_un_admin_peut_nommer_un_membre_admin(ctx):
    r = ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}",
        json={"role": "admin"},
    )
    assert r.status_code == 200
    assert r.json()["role"] == "admin"
    assert _roles(ctx)["Arthur"] == "admin"

    ctx.courant["id"] = ctx.ids["Arthur"]
    assert (
        ctx.client.post(
            f"/api/groupes/{ctx.code_grp}/invitations",
            json={"email": "kurt@example.com"},
        ).status_code
        == 201
    )
    assert (
        ctx.client.patch(
            f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Louis']}",
            json={"role": "admin"},
        ).status_code
        == 200
    )


def test_un_membre_ne_peut_pas_changer_les_roles(ctx):
    ctx.courant["id"] = ctx.ids["Arthur"]
    r = ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}",
        json={"role": "admin"},
    )
    assert r.status_code == 403


def test_role_inconnu_refuse(ctx):
    r = ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}",
        json={"role": "super_admin"},
    )
    assert r.status_code == 422


def test_le_groupe_garde_au_moins_un_admin(ctx):
    r = ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Paul']}",
        json={"role": "membre"},
    )
    assert r.status_code == 409

    ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}",
        json={"role": "admin"},
    )
    r = ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Paul']}",
        json={"role": "membre"},
    )
    assert r.status_code == 200
    assert _roles(ctx)["Paul"] == "membre"


def test_un_admin_retire_un_autre_admin_mais_pas_lui_meme(ctx):
    ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}",
        json={"role": "admin"},
    )
    assert (
        ctx.client.delete(
            f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Paul']}"
        ).status_code
        == 403
    )
    assert (
        ctx.client.delete(
            f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}"
        ).status_code
        == 204
    )
    assert "Arthur" not in _roles(ctx)


def test_migration_convertit_super_admin_en_admin(ctx):
    with ctx.engine.begin() as conn:
        # Les anciennes bases n'avaient pas cette contrainte, qui interdit « super_admin ».
        conn.execute(
            text(
                "ALTER TABLE utilisateur_groupe "
                "DROP CONSTRAINT utilisateur_groupe_role_valide"
            )
        )
        conn.execute(
            text(
                "UPDATE utilisateur_groupe SET role = 'super_admin' WHERE id_user = :id"
            ),
            {"id": ctx.ids["Paul"]},
        )
    mettre_a_jour_schema(ctx.engine)
    assert _roles(ctx)["Paul"] == "admin"


def test_role_ou_retrait_d_un_musicien_hors_du_groupe(ctx):
    url = f"/api/groupes/{ctx.code_grp}/membres/999"
    for r in (ctx.client.patch(url, json={"role": "admin"}), ctx.client.delete(url)):
        assert r.status_code == 404
        assert r.json()["detail"] == "Ce musicien ne fait pas partie du groupe."
