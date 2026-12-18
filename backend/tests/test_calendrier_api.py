import logging
from datetime import UTC, date, datetime

import pytest
from backend.calendrier import MasquerJeton
from backend.models import Utilisateur
from backend.security import hash_password
from icalendar import Calendar
from sqlalchemy import select
from sqlalchemy.orm import Session


def _evenement(ctx, **champs):
    corps = {"type": "repetition", "date_debut": "2090-07-05", **champs}
    r = ctx.client.post(f"/api/groupes/{ctx.code_grp}/evenements", json=corps)
    assert r.status_code == 201, r.text
    return f"/api/groupes/{ctx.code_grp}/evenements/{r.json()['code_event']}"


def _lire(reponse):
    assert reponse.status_code == 200
    assert reponse.headers["content-type"].startswith("text/calendar")
    return Calendar.from_ical(reponse.content).walk("VEVENT")


def _titres(reponse):
    return [str(e["SUMMARY"]) for e in _lire(reponse)]


def test_horaires_en_ete_en_hiver_et_toute_la_journee(ctx):
    horaires = {"heure_debut": "20:00", "heure_fin": "22:00"}
    _evenement(ctx, **horaires, lieu="Studio, rue du Port")
    _evenement(ctx, date_debut="2090-12-05", **horaires)
    _evenement(ctx, date_debut="2090-12-06", heure_debut="20:00", heure_fin="23:59")
    _evenement(ctx, date_debut="2090-12-07", date_fin="2090-12-08", toute_journee=True)
    ete, hiver, minuit, journees = _lire(ctx.client.get("/api/auth/calendrier.ics"))
    assert str(ete["SUMMARY"]) == "Répétition à Studio, rue du Port (Nirvana)"
    assert str(ete["LOCATION"]) == "Studio, rue du Port"
    assert hiver.decoded("DTSTART") == datetime(2090, 12, 5, 19, tzinfo=UTC)
    assert ete.decoded("DTSTART") == datetime(2090, 7, 5, 18, tzinfo=UTC)
    assert ete.decoded("DTEND") == datetime(2090, 7, 5, 20, tzinfo=UTC)
    assert minuit.decoded("DTEND") == datetime(2090, 12, 6, 23, tzinfo=UTC)
    assert journees.decoded("DTSTART") == date(2090, 12, 7)
    assert journees.decoded("DTEND") == date(2090, 12, 9)


def test_sans_les_evenements_refuses_ni_ceux_des_autres_groupes(ctx):
    url = _evenement(ctx, toute_journee=True)
    _evenement(ctx, type="concert", toute_journee=True, date_debut="2090-07-06")
    ctx.client.put(f"{url}/participation", json={"reponse": "absent"})
    mien = "/api/auth/calendrier.ics"
    assert _titres(ctx.client.get(mien)) == ["Concert (Nirvana)"]
    ctx.courant["id"] = ctx.ids["Arthur"]
    assert len(_titres(ctx.client.get(mien))) == 2
    ctx.client.post(f"/api/groupes/{ctx.code_grp}/quitter")
    assert _titres(ctx.client.get(mien)) == []


def test_lien_d_abonnement_remplacable(ctx):
    _evenement(ctx, toute_journee=True)
    premier = ctx.client.post("/api/auth/calendrier").json()["chemin"]
    assert _titres(ctx.client.get(premier)) == ["Répétition (Nirvana)"]
    jeton = premier.removeprefix("/api/calendrier/").removesuffix(".ics")
    with Session(ctx.engine) as db:
        hache = db.scalar(
            select(Utilisateur.calendrier_hash).where(Utilisateur.nom_user == "Paul")
        )
    assert hache
    assert jeton not in hache

    second = ctx.client.post("/api/auth/calendrier").json()["chemin"]
    assert ctx.client.get(premier).status_code == 404
    assert ctx.client.get(second).status_code == 200
    assert ctx.client.delete("/api/auth/calendrier").status_code == 204
    assert ctx.client.get(second).status_code == 404


def test_le_jeton_n_ouvre_que_le_calendrier(client_reel, engine):
    with Session(engine) as db:
        db.add(
            Utilisateur(
                nom_user="Paul",
                email_user="paul@example.com",
                mdp_hash=hash_password("motdepasse"),
            )
        )
        db.commit()
    session = client_reel.post(
        "/api/auth/login",
        json={"email": "paul@example.com", "mot_de_passe": "motdepasse"},
    ).json()
    entetes = {"Authorization": f"Bearer {session['access_token']}"}
    assert session["utilisateur"]["calendrier_lie"] is False
    lien = client_reel.post("/api/auth/calendrier", headers=entetes).json()["chemin"]
    moi = client_reel.get("/api/auth/me", headers=entetes).json()
    assert moi["calendrier_lie"] is True
    assert "calendrier_hash" not in moi
    jeton = lien.removeprefix("/api/calendrier/").removesuffix(".ics")
    r = client_reel.get("/api/groupes", headers={"Authorization": f"Bearer {jeton}"})
    assert r.status_code == 401
    assert client_reel.get("/api/auth/calendrier.ics").status_code == 401


@pytest.mark.parametrize("chemin", ["/api/calendrier/secret.ics", "/api/groupes"])
def test_jeton_masque_dans_les_journaux(chemin):
    trace = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        "",
        0,
        '%s - "%s %s HTTP/%s" %d',
        ("1.2.3.4:5", "GET", chemin, "1.1", 200),
        None,
    )
    MasquerJeton().filter(trace)
    assert "secret" not in trace.getMessage()
    assert trace.getMessage().endswith("200")
    assert any(
        isinstance(f, MasquerJeton) for f in logging.getLogger("uvicorn.access").filters
    )


def test_refuse_une_date_extreme(ctx):
    r = ctx.client.post(
        f"/api/groupes/{ctx.code_grp}/evenements",
        json={"type": "concert", "date_debut": "9999-12-31", "toute_journee": True},
    )
    assert r.status_code == 422
