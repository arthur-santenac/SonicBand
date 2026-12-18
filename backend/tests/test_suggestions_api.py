from datetime import date, datetime, timedelta

import pytest
from backend import suggestions
from backend.suggestions import meilleur_creneau

LUNDI = date(2030, 1, 7)


@pytest.fixture(autouse=True)
def lundi_midi(monkeypatch):
    """On est toujours le lundi 7 janvier 2030 à 12h05."""
    monkeypatch.setattr(
        suggestions, "maintenant_local", lambda: datetime(2030, 1, 7, 12, 5)
    )


def _dispo(ctx, nom, jour, debut, fin, semaine=0, repeter=False):
    ctx.courant["id"] = ctx.ids[nom]
    r = ctx.client.post(
        "/api/disponibilites",
        json={
            "semaine": (LUNDI + timedelta(weeks=semaine)).isoformat(),
            "jours": [jour],
            "heure_debut": debut,
            "heure_fin": fin,
            "repeter": repeter,
        },
    )
    assert r.status_code == 201


def _suggestions(ctx, duree=120):
    r = ctx.client.get(
        f"/api/groupes/{ctx.code_grp}/disponibilites/suggestions?duree={duree}"
    )
    assert r.status_code == 200, r.text
    return [
        (
            (date.fromisoformat(s["date"]) - LUNDI).days,
            s["heure_debut"],
            s["heure_fin"],
            [m["nom_user"] for m in s["disponibles"]],
        )
        for s in r.json()
    ]


def test_meilleur_creneau():
    # Le créneau commun l'emporte, même loin de 19h.
    libres = {1: [(540, 720), (1080, 1320)], 2: [(600, 720)]}
    assert meilleur_creneau(libres, 120) == (600, [1, 2])
    # À égalité : au plus près de 19h ; deux plages qui se suivent n'en font qu'une.
    assert meilleur_creneau({1: [(0, 1440)]}, 180) == (1140, [1])
    assert meilleur_creneau({1: [(1080, 1200), (1200, 1320)]}, 240) == (1080, [1])
    assert meilleur_creneau({1: [(1080, 1200)]}, 180) is None


def test_du_plus_au_moins_de_monde_sur_des_jours_differents(ctx):
    _dispo(ctx, "Arthur", 1, "18:00", "23:00", repeter=True)
    _dispo(ctx, "Louis", 1, "19:00", "22:00", semaine=1)
    _dispo(ctx, "Paul", 1, "19:30", "23:59", semaine=1)
    _dispo(ctx, "Paul", 3, "09:00", "12:00")
    assert _suggestions(ctx) == [
        (8, "19:30", "21:30", ["Paul", "Arthur", "Louis"]),
        (1, "19:00", "21:00", ["Arthur"]),
        (3, "10:00", "12:00", ["Paul"]),
    ]


def test_ecarte_le_passe_et_les_evenements_du_groupe(ctx):
    _dispo(ctx, "Paul", 0, "08:00", "14:00")
    _dispo(ctx, "Paul", 1, "18:00", "22:00")
    _dispo(ctx, "Paul", 2, "18:00", "22:00", semaine=4)  # au-delà de quatre semaines
    ctx.client.post(
        f"/api/groupes/{ctx.code_grp}/evenements",
        json={
            "type": "repetition",
            "date_debut": (LUNDI + timedelta(days=1)).isoformat(),
            "heure_debut": "19:00",
            "heure_fin": "21:00",
        },
    )
    assert _suggestions(ctx) == []
    assert _suggestions(ctx, duree=60) == [
        (0, "13:00", "14:00", ["Paul"]),
        (1, "18:00", "19:00", ["Paul"]),
    ]


def test_duree_invalide_et_non_membre(ctx):
    url = f"/api/groupes/{ctx.code_grp}/disponibilites/suggestions"
    assert ctx.client.get(f"{url}?duree=10").status_code == 422
    ctx.courant["id"] = 999
    assert ctx.client.get(url).status_code == 404
