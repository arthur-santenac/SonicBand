from datetime import date, datetime, timedelta

import pytest
from backend import notifications, rappels
from backend.models import Utilisateur
from backend.rappels import creer_rappels
from sqlalchemy import update
from sqlalchemy.orm import Session

JOUR = date(2030, 1, 7)


@pytest.fixture
def horloge(monkeypatch):
    """Change l'heure vue par les rappels : `horloge(jours, heure)`."""

    def regler(jours=0, heure=10):
        moment = datetime(2030, 1, 7, heure, 0) + timedelta(days=jours)
        monkeypatch.setattr(rappels, "maintenant_local", lambda: moment)
        monkeypatch.setattr(notifications, "aujourd_hui", moment.date)

    regler()
    return regler


def _evenement(ctx, dans_jours, **champs):
    ctx.courant["id"] = ctx.ids["Paul"]
    corps = {
        "type": "concert",
        "date_debut": (JOUR + timedelta(days=dans_jours)).isoformat(),
        "heure_debut": "20:00",
        "heure_fin": "22:00",
        "lieu": "La Cave",
        **champs,
    }
    r = ctx.client.post(f"/api/groupes/{ctx.code_grp}/evenements", json=corps)
    return f"/api/groupes/{ctx.code_grp}/evenements/{r.json()['code_event']}"


def _repondre(ctx, nom, url, reponse):
    ctx.courant["id"] = ctx.ids[nom]
    ctx.client.put(f"{url}/participation", json={"reponse": reponse})


def _recues(ctx, nom):
    ctx.courant["id"] = ctx.ids[nom]
    return [n["type"] for n in ctx.client.get("/api/notifications").json()]


def test_rappels_trois_jours_avant_puis_la_veille(ctx, horloge):
    url = _evenement(ctx, 4)
    _repondre(ctx, "Paul", url, "present")
    assert creer_rappels(ctx.engine) == set()

    horloge(jours=1)
    assert creer_rappels(ctx.engine) == {ctx.code_grp}
    assert creer_rappels(ctx.engine) == set()  # jamais deux fois
    assert _recues(ctx, "Paul") == []
    assert _recues(ctx, "Arthur") == _recues(ctx, "Louis") == ["sans_reponse"]
    (notif,) = ctx.client.get("/api/notifications").json()
    assert notif["code_grp"] == ctx.code_grp
    assert url.endswith(f"/evenements/{notif['code_event']}")

    # Répondre fait disparaître la demande de réponse.
    _repondre(ctx, "Arthur", url, "present")
    _repondre(ctx, "Louis", url, "absent")
    assert _recues(ctx, "Arthur") == []

    horloge(jours=3)
    creer_rappels(ctx.engine)
    assert _recues(ctx, "Paul") == _recues(ctx, "Arthur") == ["veille"]
    assert _recues(ctx, "Louis") == []

    horloge(jours=5)
    assert _recues(ctx, "Paul") == []


def test_pas_de_rappel_la_nuit(ctx, horloge):
    _evenement(ctx, 1)
    horloge(heure=23)
    assert creer_rappels(ctx.engine) == set()


def test_marquer_lues_et_quitter_le_groupe(ctx, horloge):
    _evenement(ctx, 2)
    creer_rappels(ctx.engine)
    ctx.courant["id"] = ctx.ids["Arthur"]
    notif = ctx.client.get("/api/notifications").json()[0]
    assert (notif["titre"], notif["nom_grp"], notif["lue"]) == (
        "Concert à La Cave",
        "Nirvana",
        False,
    )
    assert ctx.client.post("/api/notifications/lues").status_code == 204
    assert ctx.client.get("/api/notifications").json()[0]["lue"] is True
    ctx.courant["id"] = ctx.ids["Louis"]
    assert ctx.client.get("/api/notifications").json()[0]["lue"] is False
    ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter")
    assert _recues(ctx, "Louis") == []


def test_relance_par_un_admin(ctx, horloge):
    url = _evenement(ctx, 30)
    _repondre(ctx, "Louis", url, "absent")
    assert ctx.client.post(f"{url}/relance").status_code == 403
    ctx.courant["id"] = ctx.ids["Paul"]
    assert ctx.client.post(f"{url}/relance").json() == {"nb_relances": 1}
    assert ctx.client.post(f"{url}/relance").json() == {"nb_relances": 0}
    assert _recues(ctx, "Arthur") == ["relance"]
    assert _recues(ctx, "Louis") == []

    horloge(jours=31)
    ctx.courant["id"] = ctx.ids["Paul"]
    assert ctx.client.post(f"{url}/relance").status_code == 409


def test_e_mail_seulement_si_demande(ctx, horloge, boite):
    with Session(ctx.engine) as db:
        db.execute(
            update(Utilisateur)
            .where(Utilisateur.nom_user == "Arthur")
            .values(email_user="arthur@sonicband.fr", rappels_email=True)
        )
        db.execute(
            update(Utilisateur)
            .where(Utilisateur.nom_user == "Louis")
            .values(email_user="louis@sonicband.fr")
        )
        db.commit()
    url = _evenement(ctx, 2)
    creer_rappels(ctx.engine)
    creer_rappels(ctx.engine)
    ctx.courant["id"] = ctx.ids["Paul"]
    ctx.client.post(f"{url}/relance")
    assert [m["To"] for m in boite] == ["arthur@sonicband.fr"] * 2
    assert boite[0]["Subject"] == "Tu viens ? Concert à La Cave (Nirvana)"
    assert "le 09/01/2030 à 20h00" in boite[0].get_content()


def test_dix_e_mails_par_jour_au_plus(ctx, horloge, boite):
    with Session(ctx.engine) as db:
        db.execute(
            update(Utilisateur)
            .where(Utilisateur.nom_user == "Arthur")
            .values(email_user="arthur@sonicband.fr", rappels_email=True)
        )
        db.commit()
    for jours in range(40, 52):
        url = _evenement(ctx, jours)
        ctx.client.post(f"{url}/relance")
    assert len(boite) == rappels.NB_MAX_EMAILS_PAR_JOUR
    assert len(_recues(ctx, "Arthur")) == 12
