"""Tableau de bord de l'accueil : prochaines dates, réponses à donner, matériel."""

from datetime import date

from backend.models import Evenement, Groupe, GroupeEvenement, UtilisateurGroupe
from sqlalchemy.orm import Session


def _evenement(ctx, date, **champs):
    r = ctx.client.post(
        f"/api/groupes/{ctx.code_grp}/evenements",
        json={
            "type": "repetition",
            "date_debut": date,
            "toute_journee": True,
            **champs,
        },
    )
    assert r.status_code == 201
    return r.json()


def test_prochaines_dates_et_reponses(ctx):
    with Session(ctx.engine) as db:
        passe = Evenement(
            titre_event="Passé", type="repetition", date_event=date(2000, 1, 1)
        )
        db.add(passe)
        db.flush()
        db.add(GroupeEvenement(id_grp=ctx.id_grp, id_event=passe.id_event))
        db.commit()
    a = _evenement(
        ctx, "2090-03-01", toute_journee=False, heure_debut="20:00", heure_fin="23:00"
    )
    b = _evenement(ctx, "2090-02-01")
    ctx.client.put(
        f"/api/groupes/{ctx.code_grp}/evenements/{b['code_event']}/participation",
        json={"reponse": "present"},
    )
    r = ctx.client.get("/api/tableau-de-bord")
    assert r.status_code == 200
    data = r.json()
    assert [(d["code_event"], d["ma_reponse"]) for d in data["prochaines"]] == [
        (b["code_event"], "present"),
        (a["code_event"], None),
    ]
    assert data["prochaines"][0]["id_event"] == b["id_event"]
    assert data["prochaines"][0]["code_grp"] == ctx.code_grp
    assert data["prochaines"][1]["heure_debut"] == "20:00"
    assert data["prochaines"][1]["nom_grp"] == ctx.groupe["nom_grp"]
    assert [d["id_event"] for d in data["a_repondre"]] == [a["id_event"]]
    assert data["a_apporter"] == []


def test_materiel_a_apporter(ctx):
    base = f"/api/groupes/{ctx.code_grp}"
    ev = _evenement(ctx, "2090-02-01")
    eq = ctx.client.post(f"{base}/equipements", json={"nom_equipement": "Ampli"}).json()
    ctx.client.post(
        f"{base}/evenements/{ev['code_event']}/materiel",
        json={"id_equipement": eq["id_equipement"]},
    )
    ctx.client.patch(
        f"{base}/evenements/{ev['code_event']}/materiel/{eq['id_equipement']}",
        json={"apporte_par": ctx.ids["Arthur"]},
    )
    assert ctx.client.get("/api/tableau-de-bord").json()["a_apporter"] == []
    ctx.courant["id"] = ctx.ids["Arthur"]
    (ligne,) = ctx.client.get("/api/tableau-de-bord").json()["a_apporter"]
    assert ligne["nom_equipement"] == "Ampli"
    assert ligne["charge"] is False
    assert ligne["evenement"]["id_event"] == ev["id_event"]
    assert ligne["evenement"]["code_event"] == ev["code_event"]


def test_seulement_mes_groupes_et_sans_doublon(ctx):
    ev = _evenement(ctx, "2090-02-01")["id_event"]
    with Session(ctx.engine) as db:
        autre = Groupe(nom_grp="Air")
        db.add(autre)
        db.flush()
        db.add(GroupeEvenement(id_grp=autre.id_grp, id_event=ev))
        db.add(
            UtilisateurGroupe(
                id_user=ctx.ids["Paul"], id_grp=autre.id_grp, role="admin"
            )
        )
        db.commit()
    assert [
        d["id_event"]
        for d in ctx.client.get("/api/tableau-de-bord").json()["prochaines"]
    ] == [ev]
    ctx.courant["id"] = ctx.ids["Louis"]
    with Session(ctx.engine) as db:
        db.delete(db.get(UtilisateurGroupe, (ctx.ids["Louis"], ctx.id_grp)))
        db.commit()
    data = ctx.client.get("/api/tableau-de-bord").json()
    assert data == {"prochaines": [], "a_repondre": [], "a_apporter": []}
