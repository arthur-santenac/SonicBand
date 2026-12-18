"""Vérification de l'adresse : une invitation par e-mail ne va qu'à un compte vérifié."""

import re

import pytest
from backend import google
from backend.migrations import mettre_a_jour_schema
from backend.models import Groupe, Invitation, Utilisateur
from sqlalchemy import select, text
from sqlalchemy.orm import Session

MOT_DE_PASSE = "motdepasse-de-test"
ALICE = "alice@sonicband.fr"


def inscrire(client, nom, email):
    r = client.post(
        "/api/auth/register",
        json={"nom": nom, "email": email, "mot_de_passe": MOT_DE_PASSE},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def code_recu(boite) -> str:
    return re.search(r"\b\d{6}\b", boite[-1].get_content()).group()


def inviter(client, admin, email):
    code_grp = client.post("/api/groupes", json={"nom": "Queen"}, headers=admin).json()[
        "code_grp"
    ]
    r = client.post(
        f"/api/groupes/{code_grp}/invitations", json={"email": email}, headers=admin
    )
    assert r.status_code == 201, r.text
    return r.json()


def invitations(client, entetes):
    return client.get("/api/invitations", headers=entetes).json()


def test_l_invitation_attend_que_l_adresse_soit_prouvee(client_reel, boite):
    admin = inscrire(client_reel, "Freddie", "freddie@sonicband.fr")
    inviter(client_reel, admin, ALICE)
    imposteur = inscrire(client_reel, "Alice", ALICE)
    assert invitations(client_reel, imposteur) == []
    moi = client_reel.get("/api/auth/me", headers=imposteur).json()
    assert moi["email_verifie"] is False

    r = client_reel.post("/api/auth/verification/code", headers=imposteur)
    assert r.status_code == 204
    assert boite[-1]["To"] == ALICE
    r = client_reel.put(
        "/api/auth/verification", json={"code": "000000"}, headers=imposteur
    )
    assert r.status_code == 400
    r = client_reel.put(
        "/api/auth/verification", json={"code": code_recu(boite)}, headers=imposteur
    )
    assert r.status_code == 200
    assert r.json()["email_verifie"] is True
    assert [i["nom_grp"] for i in invitations(client_reel, imposteur)] == ["Queen"]


def test_inviter_ne_designe_pas_un_compte_non_verifie(client_reel, boite):
    inscrire(client_reel, "Alice", ALICE)
    admin = inscrire(client_reel, "Freddie", "freddie@sonicband.fr")
    envoyee = inviter(client_reel, admin, ALICE)
    # Le nom choisi par celui qui a pris l'adresse ne doit pas rassurer l'admin.
    assert envoyee["nom_user"] is None


def test_sans_envoi_d_e_mail_l_adresse_saisie_suffit(client_reel):
    admin = inscrire(client_reel, "Freddie", "freddie@sonicband.fr")
    inviter(client_reel, admin, ALICE)
    alice = inscrire(client_reel, "Alice", ALICE)
    assert [i["nom_grp"] for i in invitations(client_reel, alice)] == ["Queen"]


def test_un_compte_google_a_une_adresse_verifiee(client_reel, boite, monkeypatch):
    monkeypatch.setattr(
        google,
        "verifier_jeton_google",
        lambda _jeton: {"sub": "g-alice", "email": ALICE, "name": "Alice"},
    )
    admin = inscrire(client_reel, "Freddie", "freddie@sonicband.fr")
    inviter(client_reel, admin, ALICE)
    r = client_reel.post("/api/auth/google", json={"credential": "jeton"})
    assert r.status_code == 200, r.text
    assert r.json()["utilisateur"]["email_verifie"] is True
    alice = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert [i["nom_grp"] for i in invitations(client_reel, alice)] == ["Queen"]


@pytest.mark.usefixtures("api")
def test_la_migration_reconnait_les_adresses_deja_prouvees(engine):
    with Session(engine) as db:
        relie = Utilisateur(
            nom_user="L", email_user="l@x.fr", mdp_hash="h", google_sub="autre"
        )
        db.add_all(
            [
                Utilisateur(nom_user="G", email_user="g@x.fr", google_sub="g"),
                Utilisateur(nom_user="R", email_user="r@x.fr", rappels_email=True),
                Utilisateur(nom_user="N", email_user="n@x.fr"),
                relie,
            ]
        )
        groupe = Groupe(nom_grp="Queen")
        db.add(groupe)
        db.flush()
        db.add(
            Invitation(
                id_grp=groupe.id_grp,
                email_invit="l@x.fr",
                id_user=relie.id_user,
                statut="en_attente",
            )
        )
        db.commit()
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE utilisateur DROP COLUMN email_verifie"))
    mettre_a_jour_schema(engine)
    with Session(engine) as db:
        verifies = set(
            db.scalars(
                select(Utilisateur.nom_user).where(Utilisateur.email_verifie)
            ).all()
        )
        rattache = db.scalar(select(Invitation.id_user))
    # Un Google relié à un compte à mot de passe peut avoir une autre adresse.
    assert verifies == {"G", "R"}
    assert rattache is None
