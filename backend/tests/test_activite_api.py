"""Journal d'activité d'un groupe."""

from datetime import timedelta

from backend.models import Activite
from sqlalchemy import update
from sqlalchemy.orm import Session


def _journal(ctx):
    r = ctx.client.get(f"/api/groupes/{ctx.code_grp}/activites")
    assert r.status_code == 200
    return [(a["auteur"], a["action"], a["cible"]) for a in r.json()]


def test_les_modifications_sont_notees(ctx):
    base = f"/api/groupes/{ctx.code_grp}"
    ev = ctx.client.post(
        f"{base}/evenements",
        json={"type": "concert", "date_debut": "2090-01-05", "toute_journee": True},
    ).json()
    rep = ctx.client.post(f"{base}/repertoires", json={"nom_rep": "Rock"}).json()
    ctx.courant["id"] = ctx.ids["Arthur"]
    ctx.client.post(
        f"{base}/repertoires/{rep['id_rep']}/morceaux", json={"titre_song": "Lithium"}
    )
    ctx.client.put(
        f"{base}/evenements/{ev['code_event']}/participation",
        json={"reponse": "present"},
    )
    assert _journal(ctx) == [
        ("Arthur", "morceau_ajoute", "Lithium (Rock)"),
        ("Paul", "repertoire_cree", "Rock"),
        ("Paul", "evenement_cree", ev["titre"]),
    ]


def test_les_changements_repetes_sont_regroupes(ctx):
    base = f"/api/groupes/{ctx.code_grp}"
    ev = ctx.client.post(
        f"{base}/evenements",
        json={"type": "concert", "date_debut": "2090-01-05", "toute_journee": True},
    ).json()
    url = f"{base}/evenements/{ev['code_event']}/infos"
    for titre in ("Logement", "Repas", "Contact"):
        ctx.client.post(url, json={"titre": titre})
    assert [a for _, a, _ in _journal(ctx)] == ["infos_modifiees", "evenement_cree"]


def test_l_auteur_supprime_et_les_vieilles_lignes(ctx):
    base = f"/api/groupes/{ctx.code_grp}"
    ctx.client.post(f"{base}/repertoires", json={"nom_rep": "Ancien"})
    with Session(ctx.engine) as db:
        db.execute(
            update(Activite).values(
                date_activite=Activite.date_activite - timedelta(days=91)
            )
        )
        db.commit()
    ctx.client.post(f"{base}/repertoires", json={"nom_rep": "Récent"})
    with Session(ctx.engine) as db:
        db.execute(update(Activite).values(id_user=None))
        db.commit()
    assert _journal(ctx) == [(None, "repertoire_cree", "Récent")]


def test_journal_reserve_aux_membres(ctx):
    ctx.courant["id"] = 999
    r = ctx.client.get(f"/api/groupes/{ctx.code_grp}/activites")
    assert r.status_code == 404
