"""Évènements : type « autre », infos pratiques, setlist et matériel."""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import (
    Equipement,
    EvenementEquipement,
    EvenementInfo,
    EvenementMorceau,
    Utilisateur,
)


def _en(ctx, nom):
    ctx.courant["id"] = ctx.ids[nom]


def _jour(n):
    return (date.today() + timedelta(days=n)).isoformat()


def _url(ctx, suite=""):
    return f"/api/groupes/{ctx.id_grp}{suite}"


def _creer(ctx, **data):
    corps = {"type": "concert", "date_debut": _jour(3), "heure_debut": "21:00", "heure_fin": "23:30", "lieu": "La Cave"}
    corps.update(data)
    r = ctx.client.post(_url(ctx, "/evenements"), json=corps)
    assert r.status_code == 201, r.text
    return r.json()


def _compter(ctx, modele):
    with Session(ctx.engine) as db:
        return db.scalar(select(func.count()).select_from(modele))


def _morceau(ctx, titre, repertoire="Rock"):
    reps = {r["nom_rep"]: r for r in ctx.client.get(_url(ctx, "/repertoires")).json()}
    rep = reps.get(repertoire) or ctx.client.post(_url(ctx, "/repertoires"), json={"nom_rep": repertoire}).json()
    song = ctx.client.post(
        _url(ctx, f"/repertoires/{rep['id_rep']}/morceaux"), json={"titre_song": titre, "compositeur": "Nirvana"}
    ).json()
    return rep["id_rep"], song["id_song"]


# --- Type « autre » ---------------------------------------------------------------


def test_evenement_autre_avec_un_nom_libre(ctx):
    ev = _creer(ctx, type="autre", titre="  Enregistrement studio ", lieu="Studio B")
    assert ev["type"] == "autre"
    assert ev["titre"] == "Enregistrement studio"
    assert ctx.client.get(_url(ctx)).json()["prochain_evenement"]["titre"] == "Enregistrement studio"


def test_evenement_autre_sans_nom_refuse(ctx):
    r = ctx.client.post(
        _url(ctx, "/evenements"),
        json={"type": "autre", "date_debut": _jour(1), "toute_journee": True, "titre": "  "},
    )
    assert r.status_code == 422


# --- Détail et infos pratiques ---------------------------------------------------


def test_heure_d_arrivee(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}")
    r = ctx.client.patch(url, json={"heure_arrivee": "18:30"})
    assert r.status_code == 200, r.text
    assert ctx.client.get(url).json()["heure_arrivee"] == "18:30"
    ctx.client.patch(url, json={"heure_arrivee": None})
    assert ctx.client.get(url).json()["heure_arrivee"] is None


def test_un_admin_ajoute_modifie_et_retire_des_infos(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/infos")
    assert ev["infos"] == []

    r = ctx.client.post(url, json={"titre": " Logement ", "description": "Hôtel Ibis, 2 chambres"})
    assert r.status_code == 201, r.text
    r = ctx.client.post(url, json={"titre": "Tenue", "description": "  "})
    infos = r.json()["infos"]
    assert [(i["titre"], i["description"]) for i in infos] == [
        ("Logement", "Hôtel Ibis, 2 chambres"),
        ("Tenue", None),
    ]
    logement, tenue = (i["id_info"] for i in infos)

    r = ctx.client.put(f"{url}/{tenue}", json={"titre": "Tenue", "description": "Tout en noir"})
    assert r.json()["infos"][1]["description"] == "Tout en noir"

    r = ctx.client.delete(f"{url}/{logement}")
    assert r.status_code == 200
    assert [i["titre"] for i in r.json()["infos"]] == ["Tenue"]
    detail = ctx.client.get(_url(ctx, f"/evenements/{ev['id_event']}")).json()
    assert [i["titre"] for i in detail["infos"]] == ["Tenue"]
    # Les infos sont aussi dans la liste des évènements (Aperçu).
    liste = ctx.client.get(_url(ctx, "/evenements")).json()
    assert [i["titre"] for i in liste[0]["infos"]] == ["Tenue"]


def test_info_sans_titre_refusee(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/infos")
    assert ctx.client.post(url, json={"titre": "  ", "description": "x"}).status_code == 422
    assert ctx.client.post(url, json={"description": "x"}).status_code == 422


def test_info_d_un_autre_evenement_introuvable(ctx):
    ev1, ev2 = _creer(ctx), _creer(ctx)
    r = ctx.client.post(_url(ctx, f"/evenements/{ev1['id_event']}/infos"), json={"titre": "Repas"})
    id_info = r.json()["infos"][0]["id_info"]
    autre = _url(ctx, f"/evenements/{ev2['id_event']}/infos/{id_info}")
    assert ctx.client.delete(autre).status_code == 404
    assert ctx.client.put(autre, json={"titre": "X"}).status_code == 404


def test_un_membre_lit_les_infos_mais_ne_les_modifie_pas(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/infos")
    id_info = ctx.client.post(url, json={"titre": "Repas", "description": "Pizza"}).json()["infos"][0]["id_info"]
    _en(ctx, "Arthur")
    detail = ctx.client.get(_url(ctx, f"/evenements/{ev['id_event']}"))
    assert detail.status_code == 200
    assert detail.json()["infos"][0]["description"] == "Pizza"
    assert ctx.client.post(url, json={"titre": "Hôtel"}).status_code == 403
    assert ctx.client.put(f"{url}/{id_info}", json={"titre": "Hôtel"}).status_code == 403
    assert ctx.client.delete(f"{url}/{id_info}").status_code == 403
    r = ctx.client.patch(_url(ctx, f"/evenements/{ev['id_event']}"), json={"heure_arrivee": "18:00"})
    assert r.status_code == 403


def test_modifier_horaires_lieu_et_nom(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}")
    r = ctx.client.patch(url, json={"heure_debut": "20:00", "heure_fin": "22:30", "lieu": "Le Trabendo"})
    assert (r.json()["heure_debut"], r.json()["heure_fin"]) == ("20:00", "22:30")
    assert r.json()["titre"] == "Concert à Le Trabendo"
    assert ctx.client.patch(url, json={"heure_fin": "19:00"}).status_code == 422
    assert ctx.client.patch(url, json={"toute_journee": True}).json()["toute_journee"] is True

    autre = _creer(ctx, type="autre", titre="Photos")
    url = _url(ctx, f"/evenements/{autre['id_event']}")
    assert ctx.client.patch(url, json={"titre": "Shooting photo"}).json()["titre"] == "Shooting photo"
    assert ctx.client.patch(url, json={"titre": ""}).status_code == 422


# --- Setlist ------------------------------------------------------------------------


def test_setlist_ajouter_ordonner_retirer(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/setlist")
    _, lithium = _morceau(ctx, "Lithium")
    _, polly = _morceau(ctx, "Polly", "Acoustique")
    _, breed = _morceau(ctx, "Breed")

    for song in (lithium, polly, breed):
        assert ctx.client.post(url, json={"id_song": song}).status_code == 201
    setlist = ctx.client.get(url).json()
    assert [m["titre_song"] for m in setlist] == ["Lithium", "Polly", "Breed"]
    assert [m["position"] for m in setlist] == [1, 2, 3]
    assert setlist[1]["repertoires"] == ["Acoustique"]
    assert ctx.client.get(_url(ctx, f"/evenements/{ev['id_event']}")).json()["nb_morceaux"] == 3

    # Déjà dans la setlist
    assert ctx.client.post(url, json={"id_song": lithium}).status_code == 409

    r = ctx.client.put(url, json={"ordre": [breed, lithium, polly]})
    assert [m["titre_song"] for m in r.json()] == ["Breed", "Lithium", "Polly"]
    # Un ordre incomplet est refusé.
    assert ctx.client.put(url, json={"ordre": [breed, lithium]}).status_code == 409

    r = ctx.client.delete(f"{url}/{lithium}")
    assert [(m["titre_song"], m["position"]) for m in r.json()] == [("Breed", 1), ("Polly", 2)]


def test_setlist_pour_une_repetition(ctx):
    ev = _creer(ctx, type="repetition", lieu="Studio Nord")
    _, song = _morceau(ctx, "Lithium")
    r = ctx.client.post(_url(ctx, f"/evenements/{ev['id_event']}/setlist"), json={"id_song": song})
    assert r.status_code == 201


def test_setlist_reservee_aux_morceaux_du_groupe_et_aux_admins(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/setlist")
    _, song = _morceau(ctx, "Lithium")

    autre = ctx.client.post("/api/groupes", json={"nom": "Oasis"}).json()
    rep = ctx.client.post(f"/api/groupes/{autre['id_grp']}/repertoires", json={"nom_rep": "Brit"}).json()
    wonderwall = ctx.client.post(
        f"/api/groupes/{autre['id_grp']}/repertoires/{rep['id_rep']}/morceaux", json={"titre_song": "Wonderwall"}
    ).json()
    assert ctx.client.post(url, json={"id_song": wonderwall["id_song"]}).status_code == 404

    _en(ctx, "Arthur")
    assert ctx.client.get(url).status_code == 200
    assert ctx.client.post(url, json={"id_song": song}).status_code == 403


def test_un_morceau_supprime_du_repertoire_quitte_la_setlist(ctx):
    ev = _creer(ctx)
    id_rep, song = _morceau(ctx, "Lithium")
    ctx.client.post(_url(ctx, f"/evenements/{ev['id_event']}/setlist"), json={"id_song": song})
    ctx.client.delete(_url(ctx, f"/repertoires/{id_rep}/morceaux/{song}"))
    assert ctx.client.get(_url(ctx, f"/evenements/{ev['id_event']}/setlist")).json() == []


# --- Matériel -------------------------------------------------------------------------


def _equipement_perso(ctx, nom, qui):
    avant = ctx.courant["id"]
    _en(ctx, qui)
    eq = ctx.client.post("/api/equipements/personnels", json={"nom_equipement": nom}).json()
    ctx.courant["id"] = avant
    return eq["id_equipement"]


def test_materiel_du_groupe_et_des_membres(ctx):
    ev = _creer(ctx, type="repetition")
    url = _url(ctx, f"/evenements/{ev['id_event']}/materiel")
    table = ctx.client.post(_url(ctx, "/equipements"), json={"nom_equipement": "Table de mixage"}).json()
    basse = _equipement_perso(ctx, "Basse Fender", "Arthur")

    assert ctx.client.post(url, json={"id_equipement": table["id_equipement"]}).status_code == 201
    r = ctx.client.post(url, json={"id_equipement": basse})
    assert r.status_code == 201
    assert [(m["nom_equipement"], m["proprietaire"], m["est_equipement_groupe"]) for m in r.json()] == [
        ("Basse Fender", "Arthur", False),
        ("Table de mixage", "Nirvana (groupe)", True),
    ]
    assert ctx.client.post(url, json={"id_equipement": basse}).status_code == 409
    assert ctx.client.get(_url(ctx, f"/evenements/{ev['id_event']}")).json()["nb_equipements"] == 2

    r = ctx.client.delete(f"{url}/{basse}")
    assert [m["nom_equipement"] for m in r.json()] == ["Table de mixage"]
    assert ctx.client.delete(f"{url}/{basse}").status_code == 404


def test_materiel_reserve_au_groupe_et_aux_admins(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/materiel")
    with Session(ctx.engine) as db:
        intrus = Utilisateur(nom_user="Intrus", email_user="intrus@example.test", mdp_hash="h")
        db.add(intrus)
        db.commit()
        ctx.ids["Intrus"] = intrus.id_user
    guitare = _equipement_perso(ctx, "Guitare de l'intrus", "Intrus")
    assert ctx.client.post(url, json={"id_equipement": guitare}).status_code == 404

    batterie = _equipement_perso(ctx, "Batterie", "Louis")
    _en(ctx, "Louis")
    assert ctx.client.post(url, json={"id_equipement": batterie}).status_code == 403
    assert ctx.client.get(url).json() == []


def test_le_materiel_disparait_avec_son_proprietaire(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/materiel")
    basse = _equipement_perso(ctx, "Basse", "Arthur")
    batterie = _equipement_perso(ctx, "Batterie", "Louis")
    table = ctx.client.post(_url(ctx, "/equipements"), json={"nom_equipement": "Table"}).json()
    for eq in (basse, batterie, table["id_equipement"]):
        ctx.client.post(url, json={"id_equipement": eq})

    # Arthur supprime sa basse de ses équipements.
    _en(ctx, "Arthur")
    ctx.client.delete(f"/api/equipements/personnels/{basse}")
    # Louis quitte le groupe : sa batterie n'est plus prévue.
    _en(ctx, "Louis")
    ctx.client.post(_url(ctx, "/quitter"))
    # Le matériel du groupe est retiré du groupe.
    _en(ctx, "Paul")
    ctx.client.delete(_url(ctx, f"/equipements/{table['id_equipement']}"))

    assert ctx.client.get(url).json() == []
    assert _compter(ctx, EvenementEquipement) == 0
    # La batterie appartient toujours à Louis.
    assert _compter(ctx, Equipement) == 1


def test_supprimer_le_groupe_vide_setlists_materiel_et_infos(ctx):
    ev = _creer(ctx)
    ctx.client.post(_url(ctx, f"/evenements/{ev['id_event']}/infos"), json={"titre": "Repas"})
    _, song = _morceau(ctx, "Lithium")
    ctx.client.post(_url(ctx, f"/evenements/{ev['id_event']}/setlist"), json={"id_song": song})
    basse = _equipement_perso(ctx, "Basse", "Arthur")
    ctx.client.post(_url(ctx, f"/evenements/{ev['id_event']}/materiel"), json={"id_equipement": basse})
    assert ctx.client.delete(_url(ctx)).status_code == 204
    assert _compter(ctx, EvenementMorceau) == 0
    assert _compter(ctx, EvenementEquipement) == 0
    assert _compter(ctx, EvenementInfo) == 0
    assert _compter(ctx, Equipement) == 1  # la basse d'Arthur reste à lui


def test_migration_ajoute_setlist_et_infos(ctx):
    from sqlalchemy import inspect, text

    from backend.migrations import mettre_a_jour_schema

    with ctx.engine.begin() as conn:
        conn.execute(text("DROP TABLE evenement_morceau"))
        conn.execute(text("DROP TABLE evenement_info"))
        conn.execute(text("ALTER TABLE evenement DROP COLUMN heure_arrivee"))
    mettre_a_jour_schema(ctx.engine)
    inspecteur = inspect(ctx.engine)
    assert {"evenement_morceau", "evenement_info"} <= set(inspecteur.get_table_names())
    assert "heure_arrivee" in {c["name"] for c in inspecteur.get_columns("evenement")}
    ev = _creer(ctx)
    r = ctx.client.post(_url(ctx, f"/evenements/{ev['id_event']}/infos"), json={"titre": "Repas"})
    assert r.status_code == 201


def test_migration_transforme_les_anciennes_infos_en_infos_libres(ctx):
    from sqlalchemy import inspect, text

    from backend.migrations import mettre_a_jour_schema

    ev = _creer(ctx)
    with ctx.engine.begin() as conn:
        for col in ("contact_event VARCHAR(255)", "logement_event TEXT", "repas_event TEXT",
                    "transport_event TEXT", "remarques_event TEXT"):
            conn.execute(text(f"ALTER TABLE evenement ADD COLUMN {col}"))
        conn.execute(
            text(
                "UPDATE evenement SET logement_event = 'Hôtel Ibis', repas_event = '', "
                "contact_event = 'Julie' WHERE id_event = :id"
            ),
            {"id": ev["id_event"]},
        )
    mettre_a_jour_schema(ctx.engine)
    colonnes = {c["name"] for c in inspect(ctx.engine).get_columns("evenement")}
    assert not colonnes & {"contact_event", "logement_event", "repas_event", "transport_event", "remarques_event"}
    infos = ctx.client.get(_url(ctx, f"/evenements/{ev['id_event']}")).json()["infos"]
    assert [(i["titre"], i["description"]) for i in infos] == [
        ("Logement", "Hôtel Ibis"),
        ("Contact sur place", "Julie"),
    ]
    # Relancer la migration ne duplique rien.
    mettre_a_jour_schema(ctx.engine)
    assert len(ctx.client.get(_url(ctx, f"/evenements/{ev['id_event']}")).json()["infos"]) == 2


# --- Ajouter un répertoire entier ---------------------------------------------------


def test_ajouter_un_repertoire_entier(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/setlist")
    rock, lithium = _morceau(ctx, "Lithium")
    _, breed = _morceau(ctx, "Breed")
    jazz, valerie = _morceau(ctx, "Valerie", "Jazz")
    # Lithium est aussi dans le répertoire Jazz.
    ctx.client.post(_url(ctx, f"/repertoires/{jazz}/morceaux"), json={"titre_song": "Lithium"})

    ctx.client.post(url, json={"id_song": valerie})
    r = ctx.client.post(f"{url}/repertoires/{rock}")
    assert r.status_code == 201
    assert [(m["titre_song"], m["position"]) for m in r.json()] == [
        ("Valerie", 1),
        ("Lithium", 2),
        ("Breed", 3),
    ]
    # Ajouter le même répertoire une 2e fois ne crée pas de doublon.
    assert len(ctx.client.post(f"{url}/repertoires/{rock}").json()) == 3

    # Vider la setlist
    assert ctx.client.delete(url).json() == []
    assert ctx.client.get(url).json() == []


def test_ajouter_un_repertoire_droits_et_groupe(ctx):
    ev = _creer(ctx)
    url = _url(ctx, f"/evenements/{ev['id_event']}/setlist")
    rock, _ = _morceau(ctx, "Lithium")
    autre = ctx.client.post("/api/groupes", json={"nom": "Oasis"}).json()
    rep = ctx.client.post(f"/api/groupes/{autre['id_grp']}/repertoires", json={"nom_rep": "Brit"}).json()
    assert ctx.client.post(f"{url}/repertoires/{rep['id_rep']}").status_code == 404
    _en(ctx, "Arthur")
    assert ctx.client.post(f"{url}/repertoires/{rock}").status_code == 403
    assert ctx.client.delete(url).status_code == 403
