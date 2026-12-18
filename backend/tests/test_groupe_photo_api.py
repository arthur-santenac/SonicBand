import backend.main
from backend.auth import get_current_user
from backend.models import GroupePhoto, Utilisateur
from sqlalchemy import func, select
from sqlalchemy.orm import Session

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 32


def _url(ctx):
    return f"/api/groupes/{ctx.code_grp}/photo"


def _envoyer(ctx, contenu, nom="photo.png", type_mime="image/png"):
    return ctx.client.put(_url(ctx), files={"photo": (nom, contenu, type_mime)})


def _en(ctx, nom):
    ctx.courant["id"] = ctx.ids[nom]


def _nb_photos(ctx):
    with Session(ctx.engine) as db:
        return db.scalar(select(func.count()).select_from(GroupePhoto))


def test_nouveau_groupe_sans_photo(ctx):
    assert ctx.groupe["url_photo"] is None
    r = ctx.client.get(_url(ctx))
    assert (r.status_code, r.json()["detail"]) == (404, "Photo introuvable.")


def test_admin_ajoute_une_photo_visible_par_les_membres(ctx):
    r = _envoyer(ctx, PNG)
    assert r.status_code == 200
    url = r.json()["url_photo"]
    assert url.startswith(f"/api/groupes/{ctx.code_grp}/photo?v=")
    assert r.json()["mon_role"] == "admin"

    # La liste des groupes et le détail renvoient la même adresse.
    assert ctx.client.get("/api/groupes").json()[0]["url_photo"] == url
    assert ctx.client.get(f"/api/groupes/{ctx.code_grp}").json()["url_photo"] == url

    _en(ctx, "Arthur")
    photo = ctx.client.get(url)
    assert photo.status_code == 200
    assert photo.content == PNG
    assert photo.headers["content-type"] == "image/png"
    assert "immutable" in photo.headers["cache-control"]


def test_remplacer_la_photo_change_l_adresse(ctx):
    premiere = _envoyer(ctx, PNG).json()["url_photo"]
    r = _envoyer(ctx, JPEG, "photo.jpg", "image/jpeg")
    assert r.status_code == 200
    seconde = r.json()["url_photo"]
    assert seconde != premiere
    photo = ctx.client.get(seconde)
    assert photo.content == JPEG
    assert photo.headers["content-type"] == "image/jpeg"
    assert _nb_photos(ctx) == 1


def test_le_type_vient_du_contenu_pas_du_navigateur(ctx):
    r = _envoyer(ctx, WEBP, "photo.png", "image/png")
    assert r.status_code == 200
    assert ctx.client.get(r.json()["url_photo"]).headers["content-type"] == "image/webp"


def test_refuse_un_fichier_qui_n_est_pas_une_image(ctx):
    r = _envoyer(ctx, b"<svg onload=alert(1)>", "photo.svg", "image/svg+xml")
    assert r.status_code == 400
    assert "JPEG, PNG, WebP ou GIF" in r.json()["detail"]
    r = _envoyer(ctx, b"", "vide.png")
    assert r.status_code == 400
    assert _nb_photos(ctx) == 0


def test_refuse_une_photo_trop_lourde(ctx, monkeypatch):
    import backend.groupes

    monkeypatch.setattr(backend.groupes, "TAILLE_MAX_PHOTO", 40)
    assert _envoyer(ctx, PNG + b"\x00" * 10).status_code == 413
    assert _nb_photos(ctx) == 0


def test_un_membre_ne_peut_pas_changer_la_photo(ctx):
    _envoyer(ctx, PNG)
    _en(ctx, "Arthur")
    assert _envoyer(ctx, JPEG, "photo.jpg").status_code == 403
    assert ctx.client.delete(_url(ctx)).status_code == 403


def test_admin_retire_la_photo(ctx):
    _envoyer(ctx, PNG)
    r = ctx.client.delete(_url(ctx))
    assert r.status_code == 200
    assert r.json()["url_photo"] is None
    assert ctx.client.get(_url(ctx)).status_code == 404
    assert _nb_photos(ctx) == 0
    assert ctx.client.delete(_url(ctx)).status_code == 200


def test_photo_visible_par_un_invite_mais_pas_par_un_inconnu(ctx):
    url = _envoyer(ctx, PNG).json()["url_photo"]
    with Session(ctx.engine) as db:
        for nom in ("Dave", "Krist"):
            db.add(
                Utilisateur(
                    nom_user=nom, email_user=f"{nom.lower()}@example.com", mdp_hash="h"
                )
            )
        db.commit()
        ids = {u.nom_user: u.id_user for u in db.scalars(select(Utilisateur))}
    ctx.client.post(
        f"/api/groupes/{ctx.code_grp}/invitations", json={"email": "dave@example.com"}
    )

    def utilisateur_courant():
        with Session(ctx.engine) as db:
            user = db.get(Utilisateur, ctx.courant["id"])
            db.expunge(user)
            return user

    backend.main.app.dependency_overrides[get_current_user] = utilisateur_courant

    ctx.courant["id"] = ids["Dave"]
    invitations = ctx.client.get("/api/invitations").json()
    assert invitations[0]["url_photo"] == url
    assert ctx.client.get(url).status_code == 200

    # Pour un inconnu, le groupe n'existe pas, comme avec un code inconnu.
    ctx.courant["id"] = ids["Krist"]
    r = ctx.client.get(url)
    assert (r.status_code, r.json()["detail"]) == (404, "Groupe introuvable.")
    r = ctx.client.get("/api/groupes/AAAAAAAAAA/photo")
    assert (r.status_code, r.json()["detail"]) == (404, "Groupe introuvable.")


def test_supprimer_le_groupe_supprime_sa_photo(ctx):
    _envoyer(ctx, PNG)
    assert ctx.client.delete(f"/api/groupes/{ctx.code_grp}").status_code == 204
    assert _nb_photos(ctx) == 0
