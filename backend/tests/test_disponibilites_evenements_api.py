from datetime import date, timedelta

from backend.disponibilites import soustraire


def _en(ctx, nom):
    ctx.courant["id"] = ctx.ids[nom]


def _lundi_prochain():
    aujourd_hui = date.today()
    return aujourd_hui + timedelta(days=7 - aujourd_hui.weekday())


def _dispo(ctx, jour, debut, fin):
    """Plage libre ponctuelle de l'utilisateur courant, la semaine prochaine.

    `jour` : 0 = lundi.
    """
    r = ctx.client.post(
        "/api/disponibilites",
        json={
            "semaine": _lundi_prochain().isoformat(),
            "jours": [jour],
            "heure_debut": debut,
            "heure_fin": fin,
        },
    )
    assert r.status_code == 201, r.text


def _evenement(ctx, **data):
    corps = {
        "type": "repetition",
        "date_debut": (_lundi_prochain() + timedelta(days=2)).isoformat(),
        "heure_debut": "19:00",
        "heure_fin": "21:00",
        "lieu": "Studio Nord",
    }
    corps.update(data)
    avant = ctx.courant["id"]
    _en(ctx, "Paul")
    ev = ctx.client.post(f"/api/groupes/{ctx.id_grp}/evenements", json=corps).json()
    ctx.courant["id"] = avant
    return ev


def _repondre(ctx, ev, reponse):
    r = ctx.client.put(
        f"/api/groupes/{ctx.id_grp}/evenements/{ev['id_event']}/participation",
        json={"reponse": reponse},
    )
    assert r.status_code == 200


def _semaine(ctx):
    return ctx.client.get(
        "/api/disponibilites", params={"semaine": _lundi_prochain().isoformat()}
    ).json()


def _groupe(ctx):
    return ctx.client.get(
        f"/api/groupes/{ctx.id_grp}/disponibilites",
        params={"semaine": _lundi_prochain().isoformat()},
    ).json()


def test_soustraire():
    assert soustraire([(0, 600)], [(120, 180)]) == [(0, 120), (180, 600)]
    assert soustraire([(0, 600)], [(0, 600)]) == []
    assert soustraire([(100, 200)], [(300, 400)]) == [(100, 200)]
    assert soustraire([(100, 200), (300, 500)], [(150, 350)]) == [
        (100, 150),
        (350, 500),
    ]


def test_je_viens_rend_occupe_dans_mes_dispos(ctx):
    ev = _evenement(ctx)
    _en(ctx, "Arthur")
    assert _semaine(ctx)["occupations"] == []

    _repondre(ctx, ev, "present")
    occs = _semaine(ctx)["occupations"]
    assert len(occs) == 1
    assert occs[0]["titre"] == "Répétition à Studio Nord"
    assert occs[0]["nom_grp"] == "Nirvana"
    assert (occs[0]["jour"], occs[0]["debut"], occs[0]["fin"]) == (2, 19 * 60, 21 * 60)

    _repondre(ctx, ev, "absent")
    assert _semaine(ctx)["occupations"] == []


def test_evenement_sur_plusieurs_jours(ctx):
    lundi = _lundi_prochain()
    ev = _evenement(
        ctx,
        type="concert",
        date_debut=(lundi + timedelta(days=5)).isoformat(),
        date_fin=(lundi + timedelta(days=6)).isoformat(),
        heure_debut="20:00",
        heure_fin="02:00",
    )
    _en(ctx, "Louis")
    _repondre(ctx, ev, "present")
    occs = [(o["jour"], o["debut"], o["fin"]) for o in _semaine(ctx)["occupations"]]
    assert occs == [(5, 20 * 60, 24 * 60), (6, 0, 2 * 60)]


def test_le_membre_qui_vient_n_est_plus_libre_pour_le_groupe(ctx):
    for nom in ("Arthur", "Louis"):
        _en(ctx, nom)
        _dispo(ctx, 2, "18:00", "23:00")
    ev = _evenement(ctx)

    _en(ctx, "Arthur")
    _repondre(ctx, ev, "present")
    creneaux = [
        (c["debut"], c["fin"], c["disponibles"]) for c in _groupe(ctx)["creneaux"]
    ]
    arthur, louis = ctx.ids["Arthur"], ctx.ids["Louis"]
    assert creneaux == [
        (18 * 60, 19 * 60, sorted([arthur, louis])),
        (19 * 60, 21 * 60, [louis]),
        (21 * 60, 23 * 60, sorted([arthur, louis])),
    ]


def test_peut_etre_ne_bloque_pas_les_disponibilites(ctx):
    _en(ctx, "Arthur")
    ev = _evenement(ctx)
    _repondre(ctx, ev, "peut_etre")
    assert _semaine(ctx)["occupations"] == []


def test_un_absent_ou_un_ancien_membre_reste_libre(ctx):
    _en(ctx, "Arthur")
    _dispo(ctx, 2, "18:00", "23:00")
    ev = _evenement(ctx)
    _repondre(ctx, ev, "absent")
    assert len(_groupe(ctx)["creneaux"]) == 1

    _repondre(ctx, ev, "present")
    assert _semaine(ctx)["occupations"] != []
    ctx.client.post(f"/api/groupes/{ctx.id_grp}/quitter")
    assert _semaine(ctx)["occupations"] == []
