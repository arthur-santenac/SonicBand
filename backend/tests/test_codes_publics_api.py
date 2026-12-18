"""Les adresses de l'API désignent groupes et évènements par leur code public."""

import re
from types import SimpleNamespace

from aide import id_evenement, id_groupe
from backend.auth import get_current_user
from backend.codes_publics import ALPHABET, LONGUEUR_CODE, nouveau_code
from backend.main import app
from backend.models import Invitation, Notification, Utilisateur
from sqlalchemy.orm import Session

EVENEMENT = {
    "type": "repetition",
    "date_debut": "2090-02-01",
    "heure_debut": "19:00",
    "heure_fin": "22:00",
}


def _evenement(ctx, code_grp):
    r = ctx.client.post(f"/api/groupes/{code_grp}/evenements", json=EVENEMENT)
    assert r.status_code == 201, r.text
    return r.json()


def test_nouveau_code():
    codes = {nouveau_code() for _ in range(200)}
    assert len(codes) == 200
    assert all(len(c) == LONGUEUR_CODE and set(c) <= set(ALPHABET) for c in codes)


def test_le_groupe_cree_a_un_code(ctx):
    assert re.fullmatch(r"[A-Za-z0-9]{10}", ctx.code_grp)
    groupe = ctx.client.get(f"/api/groupes/{ctx.code_grp}").json()
    assert groupe["code_grp"] == ctx.code_grp
    assert ctx.client.get("/api/groupes").json()[0]["code_grp"] == ctx.code_grp


def test_code_inconnu_groupe_introuvable(ctx):
    for chemin in ("", "/evenements", "/membres", "/photo"):
        r = ctx.client.get(f"/api/groupes/AAAAAAAAAA{chemin}")
        assert r.status_code == 404
        assert r.json()["detail"] == "Groupe introuvable."


def test_l_ancien_id_numerique_ne_marche_plus(ctx):
    r = ctx.client.get(f"/api/groupes/{ctx.id_grp}")
    assert r.status_code == 404
    assert r.json()["detail"] == "Groupe introuvable."
    ev = _evenement(ctx, ctx.code_grp)
    r = ctx.client.get(
        f"/api/groupes/{ctx.code_grp}/evenements/{id_evenement(ctx.engine, ev['code_event'])}"
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "Évènement introuvable."


def test_code_trop_long_refuse(ctx):
    assert ctx.client.get(f"/api/groupes/{ctx.code_grp}X").status_code == 422


def test_l_evenement_a_un_code(ctx):
    ev = _evenement(ctx, ctx.code_grp)
    assert re.fullmatch(r"[A-Za-z0-9]{10}", ev["code_event"])
    r = ctx.client.get(f"/api/groupes/{ctx.code_grp}/evenements/{ev['code_event']}")
    assert r.status_code == 200
    assert r.json()["code_event"] == ev["code_event"]
    groupe = ctx.client.get(f"/api/groupes/{ctx.code_grp}").json()
    assert groupe["prochain_evenement"]["code_event"] == ev["code_event"]


def test_evenement_d_un_autre_groupe_introuvable(ctx):
    oasis = ctx.client.post("/api/groupes", json={"nom": "Oasis"}).json()
    ev = _evenement(ctx, oasis["code_grp"])
    r = ctx.client.get(f"/api/groupes/{ctx.code_grp}/evenements/{ev['code_event']}")
    assert r.status_code == 404
    assert r.json()["detail"] == "Évènement introuvable."
    r = ctx.client.put(
        f"/api/groupes/{ctx.code_grp}/evenements/{ev['code_event']}/participation",
        json={"reponse": "present"},
    )
    assert r.status_code == 404


def test_un_non_membre_ne_sait_pas_si_l_evenement_existe(ctx):
    ctx.courant["id"] = ctx.ids["Arthur"]
    blur = ctx.client.post("/api/groupes", json={"nom": "Blur"}).json()
    ev = _evenement(ctx, blur["code_grp"])
    ctx.courant["id"] = ctx.ids["Louis"]
    for code_event in (ev["code_event"], "AAAAAAAAAA"):
        r = ctx.client.get(f"/api/groupes/{blur['code_grp']}/evenements/{code_event}")
        assert r.status_code == 404
        assert r.json()["detail"] == "Groupe introuvable."


def test_sans_jeton_401_avant_le_code(client_reel):
    assert client_reel.get("/api/groupes/AAAAAAAAAA").status_code == 401


def _cles(donnees) -> set[str]:
    """Toutes les clés d'une réponse JSON, à toutes les profondeurs."""
    if isinstance(donnees, dict):
        return set(donnees).union(*(_cles(v) for v in donnees.values()))
    if isinstance(donnees, list):
        return set().union(*(_cles(v) for v in donnees))
    return set()


def test_les_reponses_ne_donnent_pas_les_ids_internes(ctx):
    """Groupes et évènements ne sont désignés que par leur code public."""
    ev = _evenement(ctx, ctx.code_grp)
    url_ev = f"/api/groupes/{ctx.code_grp}/evenements/{ev['code_event']}"
    ctx.client.put(f"{url_ev}/participation", json={"reponse": "present"})
    with Session(ctx.engine) as db:
        jean = Utilisateur(
            nom_user="Jean", email_user="jean@example.test", mdp_hash="h"
        )
        db.add(jean)
        db.flush()
        db.add(
            Invitation(
                id_grp=id_groupe(ctx.engine, ctx.code_grp),
                email_invit=jean.email_user,
                id_user=jean.id_user,
                invite_par=ctx.ids["Paul"],
            )
        )
        db.add(
            Notification(
                id_user=ctx.ids["Paul"],
                id_event=id_evenement(ctx.engine, ev["code_event"]),
                type_notif="veille",
            )
        )
        db.commit()
        id_jean = jean.id_user

    reponses = [
        ctx.client.get("/api/groupes"),
        ctx.client.get(f"/api/groupes/{ctx.code_grp}"),
        ctx.client.get(f"/api/groupes/{ctx.code_grp}/evenements"),
        ctx.client.get(url_ev),
        ctx.client.get("/api/notifications"),
        ctx.client.get("/api/tableau-de-bord"),
        ctx.client.get("/api/disponibilites", params={"semaine": "2090-02-01"}),
        ctx.client.get(
            f"/api/groupes/{ctx.code_grp}/disponibilites",
            params={"semaine": "2090-02-01"},
        ),
    ]
    # L'invité lit sa boîte de réception : il faut son adresse, vérifiée.
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id_user=id_jean, email_user="jean@example.test", email_verifie=True
    )
    reponses.append(ctx.client.get("/api/invitations"))

    for r in reponses:
        assert r.status_code == 200, r.text
        assert r.json(), r.url
        assert not _cles(r.json()) & {"id_grp", "id_event"}, r.url
    donnees = [r.json() for r in reponses]
    assert donnees[0][0]["prochain_evenement"]["code_event"] == ev["code_event"]
    assert donnees[4][0]["code_event"] == ev["code_event"]
    assert donnees[5]["prochaines"][0]["code_event"] == ev["code_event"]
    assert donnees[6]["occupations"][0]["code_event"] == ev["code_event"]
    assert donnees[-1][0]["code_grp"] == ctx.code_grp
