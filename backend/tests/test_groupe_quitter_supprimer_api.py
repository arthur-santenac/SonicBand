from datetime import date, timedelta

from aide import id_groupe
from backend.models import (
    Equipement,
    Evenement,
    Groupe,
    GroupeEquipement,
    GroupeEvenement,
    Invitation,
    Morceau,
    Participation,
    Repertoire,
    RepertoireMorceau,
    Utilisateur,
    UtilisateurGroupe,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def _membres(ctx):
    data = ctx.client.get(f"/api/groupes/{ctx.code_grp}/membres").json()
    return {m["nom_user"]: m["role"] for m in data["membres"]}


def _compter(ctx, modele):
    with Session(ctx.engine) as db:
        return db.scalar(select(func.count()).select_from(modele))


def _en(ctx, nom):
    ctx.courant["id"] = ctx.ids[nom]


def _demain():
    return (date.today() + timedelta(days=1)).isoformat()


def test_un_membre_peut_quitter_le_groupe(ctx):
    _en(ctx, "Arthur")
    r = ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter")
    assert r.status_code == 204
    assert ctx.client.get("/api/groupes").json() == []
    assert ctx.client.get(f"/api/groupes/{ctx.code_grp}").status_code == 404
    _en(ctx, "Paul")
    assert "Arthur" not in _membres(ctx)
    assert ctx.client.get(f"/api/groupes/{ctx.code_grp}").json()["nb_membres"] == 2


def test_le_seul_admin_ne_peut_pas_quitter(ctx):
    r = ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter")
    assert r.status_code == 409
    assert "seul admin" in r.json()["detail"]
    assert _membres(ctx)["Paul"] == "admin"


def test_un_admin_peut_quitter_s_il_reste_un_autre_admin(ctx):
    ctx.client.patch(
        f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Arthur']}",
        json={"role": "admin"},
    )
    assert ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter").status_code == 204

    _en(ctx, "Arthur")
    assert _membres(ctx) == {"Arthur": "admin", "Louis": "membre"}
    assert ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter").status_code == 409


def test_quitter_un_groupe_dont_on_ne_fait_pas_partie(ctx):
    _en(ctx, "Arthur")
    ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter")
    assert ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter").status_code == 404


def test_quitter_retire_les_reponses_aux_evenements(ctx):
    ev = ctx.client.post(
        f"/api/groupes/{ctx.code_grp}/evenements",
        json={
            "type": "repetition",
            "date_debut": _demain(),
            "heure_debut": "19:00",
            "heure_fin": "22:00",
        },
    ).json()
    _en(ctx, "Arthur")
    ctx.client.put(
        f"/api/groupes/{ctx.code_grp}/evenements/{ev['code_event']}/participation",
        json={"reponse": "present"},
    )
    assert _compter(ctx, Participation) == 1
    ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter")
    assert _compter(ctx, Participation) == 0


def test_se_retirer_soi_meme_passe_par_quitter(ctx):
    r = ctx.client.delete(f"/api/groupes/{ctx.code_grp}/membres/{ctx.ids['Paul']}")
    assert r.status_code == 403


def test_un_membre_ne_peut_pas_supprimer_le_groupe(ctx):
    _en(ctx, "Arthur")
    assert ctx.client.delete(f"/api/groupes/{ctx.code_grp}").status_code == 403
    assert _compter(ctx, Groupe) == 1


def test_un_non_membre_ne_peut_pas_supprimer_le_groupe(ctx):
    with Session(ctx.engine) as db:
        intrus = Utilisateur(
            nom_user="Intrus", email_user="intrus@example.test", mdp_hash="h"
        )
        db.add(intrus)
        db.commit()
        ctx.courant["id"] = intrus.id_user
    assert ctx.client.delete(f"/api/groupes/{ctx.code_grp}").status_code == 404


def test_un_admin_supprime_le_groupe_et_tout_son_contenu(ctx):
    base = f"/api/groupes/{ctx.code_grp}"
    rep = ctx.client.post(f"{base}/repertoires", json={"nom_rep": "Rock"}).json()
    ctx.client.post(
        f"{base}/repertoires/{rep['id_rep']}/morceaux", json={"titre_song": "Lithium"}
    )
    ctx.client.post(f"{base}/equipements", json={"nom_equipement": "Table de mixage"})
    ctx.client.post(f"{base}/invitations", json={"email": "kurt@example.com"})
    ev = ctx.client.post(
        f"{base}/evenements",
        json={
            "type": "concert",
            "date_debut": _demain(),
            "toute_journee": True,
            "lieu": "La Cave",
        },
    ).json()
    ctx.client.put(
        f"{base}/evenements/{ev['code_event']}/participation",
        json={"reponse": "present"},
    )

    autre = ctx.client.post("/api/groupes", json={"nom": "Oasis"}).json()
    ctx.client.post(
        f"/api/groupes/{autre['code_grp']}/evenements",
        json={"type": "repetition", "date_debut": _demain(), "toute_journee": True},
    )

    ctx.client.patch(f"{base}/membres/{ctx.ids['Arthur']}", json={"role": "admin"})
    _en(ctx, "Arthur")
    assert ctx.client.delete(base).status_code == 204
    assert ctx.client.get(base).status_code == 404
    assert ctx.client.get("/api/groupes").json() == []

    _en(ctx, "Paul")
    assert [g["nom_grp"] for g in ctx.client.get("/api/groupes").json()] == ["Oasis"]
    assert _compter(ctx, Groupe) == 1
    assert _compter(ctx, UtilisateurGroupe) == 1
    assert _compter(ctx, Repertoire) == 0
    assert _compter(ctx, Morceau) == 0
    assert _compter(ctx, Equipement) == 0
    assert _compter(ctx, Invitation) == 0
    assert _compter(ctx, Participation) == 0
    assert _compter(ctx, Evenement) == 1
    assert _compter(ctx, GroupeEvenement) == 1


def test_supprimer_un_groupe_garde_ce_qui_est_partage(ctx):
    """Évènement, morceau et équipement aussi utilisés par un autre groupe restent."""
    oasis = ctx.client.post("/api/groupes", json={"nom": "Oasis"}).json()
    autre = id_groupe(ctx.engine, oasis["code_grp"])
    with Session(ctx.engine) as db:
        evenement = Evenement(titre_event="Festival")
        morceau = Morceau(titre_song="Lithium")
        equipement = Equipement(nom_equipement="Sono")
        repertoires = [
            Repertoire(nom_rep="Rock", id_grp=ctx.id_grp),
            Repertoire(nom_rep="Rock", id_grp=autre),
        ]
        db.add_all([evenement, morceau, equipement, *repertoires])
        db.flush()
        for id_grp in (ctx.id_grp, autre):
            db.add(GroupeEvenement(id_grp=id_grp, id_event=evenement.id_event))
            db.add(
                GroupeEquipement(id_grp=id_grp, id_equipement=equipement.id_equipement)
            )
        for rep in repertoires:
            db.add(RepertoireMorceau(id_rep=rep.id_rep, id_song=morceau.id_song))
        db.commit()

    assert ctx.client.delete(f"/api/groupes/{ctx.code_grp}").status_code == 204
    for modele in (Evenement, Morceau, Equipement, Repertoire):
        assert _compter(ctx, modele) == 1

    assert ctx.client.delete(f"/api/groupes/{oasis['code_grp']}").status_code == 204
    for modele in (Evenement, Morceau, Equipement, Repertoire):
        assert _compter(ctx, modele) == 0
