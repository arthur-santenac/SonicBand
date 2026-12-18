"""Inscription par e-mail : le compte n'existe qu'une fois le code reçu à l'adresse."""

import logging
import smtplib
from datetime import timedelta

import pytest
from aide import MOT_DE_PASSE, code_recu, compte_en_base, entetes, inscrire
from backend import courriel
from backend.codes import (
    CODE_REFUSE,
    DELAI_ENTRE_ENVOIS,
    NB_MAX_ENVOIS_PAR_HEURE,
    NB_MAX_ESSAIS_CODE,
)
from backend.config import get_settings
from backend.models import Inscription, Utilisateur
from backend.tentatives import maintenant
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

ALICE = "alice@sonicband.fr"


def demander(client, email=ALICE, nom="Alice", mot_de_passe=MOT_DE_PASSE):
    return client.post(
        "/api/auth/register",
        json={"nom": nom, "email": email, "mot_de_passe": mot_de_passe},
    )


def valider(client, code, jeton, email=ALICE):
    return client.post(
        "/api/auth/register/code",
        json={"email": email, "code": code, "jeton_demande": jeton},
    )


def renvoyer(client, jeton, email=ALICE):
    return client.post(
        "/api/auth/register/renvoyer", json={"email": email, "jeton_demande": jeton}
    )


def jeton(reponse) -> str:
    return reponse.json()["jeton_demande"]


def connexion(client, mot_de_passe, email=ALICE):
    return client.post(
        "/api/auth/login", json={"email": email, "mot_de_passe": mot_de_passe}
    )


def autre_code(code: str) -> str:
    return "000000" if code != "000000" else "111111"


def nb_comptes(engine) -> int:
    with Session(engine) as db:
        return db.scalar(select(func.count()).select_from(Utilisateur))


def permettre_un_autre_envoi(engine):
    with Session(engine) as db:
        db.execute(
            update(Inscription).values(
                expire_le=Inscription.expire_le - DELAI_ENTRE_ENVOIS
            )
        )
        db.commit()


def test_aucun_compte_avant_le_code(client_reel, boite, engine):
    r = demander(client_reel, email="Alice@SonicBand.fr")
    assert r.status_code == 202
    assert r.json() == {"email": ALICE, "jeton_demande": jeton(r)}
    assert len(jeton(r)) >= 43
    assert boite[-1]["To"] == ALICE
    assert boite[-1]["Subject"] == "Ton code pour créer ton compte"
    texte = boite[-1].get_content()
    assert "valable 10 minutes" in texte
    assert "Si tu n'as rien demandé, ignore ce message." in texte
    assert nb_comptes(engine) == 0
    assert connexion(client_reel, MOT_DE_PASSE).status_code == 401
    with Session(engine) as db:
        demande = db.get(Inscription, ALICE)
        # Ni le mot de passe ni le code en clair dans la base.
        assert demande.mdp_hash_insc != MOT_DE_PASSE
        assert code_recu(boite) not in demande.code_hash
        assert jeton(r) not in demande.jeton_hash_insc


def test_mauvais_code_ou_sans_demande(client_reel, boite, engine):
    assert valider(client_reel, "123456", "x").json()["detail"] == CODE_REFUSE
    j = jeton(demander(client_reel))
    r = valider(client_reel, autre_code(code_recu(boite)), j)
    assert (r.status_code, r.json()["detail"]) == (400, CODE_REFUSE)
    assert nb_comptes(engine) == 0


def test_mauvais_jeton_ou_sans_jeton(client_reel, boite, engine):
    j = jeton(demander(client_reel))
    code = code_recu(boite)
    r = valider(client_reel, code, "faux-jeton")
    assert (r.status_code, r.json()["detail"]) == (400, CODE_REFUSE)
    r = client_reel.post("/api/auth/register/code", json={"email": ALICE, "code": code})
    assert (r.status_code, r.json()["detail"]) == (400, CODE_REFUSE)
    # Chaque refus compte comme un essai.
    with Session(engine) as db:
        assert db.get(Inscription, ALICE).nb_essais == 2
    assert valider(client_reel, code, j).status_code == 201


def test_un_mauvais_jeton_epuise_les_essais(client_reel, boite, engine):
    j = jeton(demander(client_reel))
    code = code_recu(boite)
    for _ in range(NB_MAX_ESSAIS_CODE):
        assert valider(client_reel, code, "faux-jeton").status_code == 400
    assert valider(client_reel, code, j).status_code == 400
    assert nb_comptes(engine) == 0


def test_une_demande_remplacee_par_un_tiers_ne_cree_pas_de_compte_avec_son_mot_de_passe(
    client_reel, boite, engine
):
    victime = jeton(demander(client_reel))
    permettre_un_autre_envoi(engine)
    r = demander(client_reel, nom="Imposteur", mot_de_passe="mot-de-passe-du-tiers")
    assert r.status_code == 202
    tiers = jeton(r)
    assert tiers != victime
    # La victime saisit le second code reçu, avec le jeton de sa propre demande.
    r = valider(client_reel, code_recu(boite), victime)
    assert (r.status_code, r.json()["detail"]) == (400, CODE_REFUSE)
    assert nb_comptes(engine) == 0
    assert connexion(client_reel, "mot-de-passe-du-tiers").status_code == 401
    # Le tiers ne peut pas non plus se faire renvoyer de code avec l'ancien jeton.
    permettre_un_autre_envoi(engine)
    nb_mails = len(boite)
    assert renvoyer(client_reel, "faux-jeton").status_code == 204
    assert len(boite) == nb_mails


def test_trop_d_essais_ou_code_expire(client_reel, boite, engine):
    j = jeton(demander(client_reel))
    code = code_recu(boite)
    for _ in range(NB_MAX_ESSAIS_CODE):
        assert valider(client_reel, autre_code(code), j).status_code == 400
    assert valider(client_reel, code, j).status_code == 400

    permettre_un_autre_envoi(engine)
    assert renvoyer(client_reel, j).status_code == 204
    code = code_recu(boite)
    with Session(engine) as db:
        db.execute(update(Inscription).values(expire_le=maintenant()))
        db.commit()
    assert valider(client_reel, code, j).status_code == 400
    assert nb_comptes(engine) == 0


def test_le_bon_code_cree_un_compte_verifie_avec_ses_invitations(
    client_reel, boite, engine
):
    admin = compte_en_base(engine, "Freddie", "freddie@sonicband.fr")
    groupe = client_reel.post("/api/groupes", json={"nom": "Queen"}, headers=admin)
    r = client_reel.post(
        f"/api/groupes/{groupe.json()['code_grp']}/invitations",
        json={"email": ALICE},
        headers=admin,
    )
    assert r.status_code == 201

    j = jeton(demander(client_reel))
    code = code_recu(boite)
    r = valider(client_reel, code, j, email="ALICE@sonicband.fr")
    assert r.status_code == 201, r.text
    compte = r.json()["utilisateur"]
    assert (compte["nom_user"], compte["email_user"]) == ("Alice", ALICE)
    assert compte["email_verifie"] is True
    alice = entetes(r.json())
    invitations = client_reel.get("/api/invitations", headers=alice).json()
    assert [i["nom_grp"] for i in invitations] == ["Queen"]
    assert connexion(client_reel, MOT_DE_PASSE).status_code == 200

    # La demande est effacée : le code ne sert qu'une fois.
    assert valider(client_reel, code, j).status_code == 400
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Inscription)) == 0


def test_une_nouvelle_demande_remplace_la_precedente(client_reel, boite, engine):
    premier = jeton(
        demander(client_reel, nom="Imposteur", mot_de_passe="premier-mot-de-passe")
    )
    permettre_un_autre_envoi(engine)
    r = demander(client_reel)
    assert r.status_code == 202
    # L'ancien jeton ne marche plus, même avec le nouveau code.
    assert valider(client_reel, code_recu(boite), premier).status_code == 400
    r = valider(client_reel, code_recu(boite), jeton(r))
    assert r.status_code == 201
    assert r.json()["utilisateur"]["nom_user"] == "Alice"
    assert connexion(client_reel, "premier-mot-de-passe").status_code == 401
    assert connexion(client_reel, MOT_DE_PASSE).status_code == 200


def test_sans_serveur_smtp_l_inscription_est_fermee(client_reel, engine):
    r = demander(client_reel)
    assert r.status_code == 503
    assert r.json()["detail"] == (
        "L'inscription par e-mail n'est pas disponible sur ce serveur : utilise Google."
    )
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Inscription)) == 0


def test_compte_existant(client_reel, boite, engine):
    inscrire(client_reel, boite, "Alice", ALICE)
    r = demander(client_reel, email="ALICE@sonicband.fr")
    assert (r.status_code, r.json()["detail"]) == (
        409,
        "Un compte existe déjà avec cet e-mail.",
    )


def test_compte_cree_entre_temps_avec_google(client_reel, boite, engine):
    j = jeton(demander(client_reel))
    with Session(engine) as db:
        db.add(Utilisateur(nom_user="Alice", email_user=ALICE, google_sub="g-alice"))
        db.commit()
    assert valider(client_reel, code_recu(boite), j).status_code == 409
    assert nb_comptes(engine) == 1


def test_adresse_d_exemple_refusee(client_reel, boite):
    r = demander(client_reel, email="alice@example.com")
    assert r.status_code == 400
    assert boite == []


def test_envois_limites(client_reel, boite, engine):
    assert demander(client_reel).status_code == 202
    r = demander(client_reel, nom="Autre")
    assert (r.status_code, r.json()["detail"]) == (
        429,
        "Un code vient d'être envoyé. Attends un peu avant d'en demander un autre.",
    )
    for _ in range(NB_MAX_ENVOIS_PAR_HEURE - 1):
        permettre_un_autre_envoi(engine)
        assert demander(client_reel).status_code == 202
    permettre_un_autre_envoi(engine)
    assert demander(client_reel).status_code == 429
    assert len(boite) == NB_MAX_ENVOIS_PAR_HEURE
    # Le refus n'a rien changé à la demande en cours.
    with Session(engine) as db:
        assert db.get(Inscription, ALICE).nom_insc == "Alice"


def test_renvoyer_repond_toujours_204(client_reel, boite, engine):
    r = renvoyer(client_reel, "x", "inconnu@sonicband.fr")
    assert (r.status_code, r.content) == (204, b"")
    assert boite == []

    j = jeton(demander(client_reel))
    premier = code_recu(boite)
    # Trop tôt : rien n'est envoyé, mais la réponse est la même.
    assert renvoyer(client_reel, j).status_code == 204
    assert len(boite) == 1
    permettre_un_autre_envoi(engine)
    # Sans le bon jeton non plus.
    assert renvoyer(client_reel, "faux-jeton").status_code == 204
    r = client_reel.post("/api/auth/register/renvoyer", json={"email": ALICE})
    assert r.status_code == 204
    assert len(boite) == 1
    assert renvoyer(client_reel, j, "ALICE@sonicband.fr").status_code == 204
    assert len(boite) == 2
    nouveau = code_recu(boite)
    if nouveau != premier:
        assert valider(client_reel, premier, j).status_code == 400
    assert valider(client_reel, nouveau, j).status_code == 201


def test_les_demandes_expirees_sont_effacees(client_reel, boite, engine):
    vieille = maintenant() - timedelta(days=2)
    with Session(engine) as db:
        db.add(
            Inscription(
                email_insc="oubli@sonicband.fr",
                nom_insc="Oubli",
                mdp_hash_insc="h",
                jeton_hash_insc="j",
                code_hash="x",
                expire_le=vieille,
                nb_essais=0,
                nb_envois=1,
                premier_envoi=vieille,
            )
        )
        db.commit()
    demander(client_reel)
    with Session(engine) as db:
        assert db.scalars(select(Inscription.email_insc)).all() == [ALICE]


# Envoi SMTP


def test_starttls_quand_le_serveur_le_propose(boite):
    assert courriel.envoyer(ALICE, "x", "x") is True
    assert (boite[-1].chiffre, boite[-1].identifie) == (True, True)


def test_relais_local_sans_chiffrement_ni_identifiants(boite, monkeypatch):
    boite.serveur.propose_starttls = False
    monkeypatch.setattr(get_settings(), "smtp_user", "")
    monkeypatch.setattr(get_settings(), "smtp_from", "sonicband@sonicband.local")
    assert courriel.envoyer(ALICE, "x", "x") is True
    assert (boite[-1].chiffre, boite[-1].identifie) == (False, False)


def test_identifiants_jamais_envoyes_en_clair(boite, monkeypatch, caplog):
    boite.serveur.propose_starttls = False
    monkeypatch.setattr(get_settings(), "smtp_password", "mot-de-passe-smtp")
    with caplog.at_level(logging.ERROR):
        assert courriel.envoyer(ALICE, "x", "x") is False
    assert boite == []
    assert "STARTTLS" in caplog.text
    assert "sonicband@exemple.fr" not in caplog.text
    assert "mot-de-passe-smtp" not in caplog.text


def test_port_465_chiffre_d_emblee(boite, monkeypatch):
    connexions = []

    class FauxSSL(boite.serveur):
        def __init__(self, *args, **options):
            super().__init__(*args, **options)
            self.chiffre = True
            connexions.append(options)

    monkeypatch.setattr(smtplib, "SMTP_SSL", FauxSSL)
    monkeypatch.setattr(get_settings(), "smtp_port", 465)
    assert courriel.envoyer(ALICE, "x", "x") is True
    assert "context" in connexions[0]


@pytest.mark.parametrize("email", ["", "pas-une-adresse"])
def test_adresse_invalide(client_reel, email):
    assert renvoyer(client_reel, "x", email).status_code == 422


def test_mot_de_passe_hache_seulement_si_la_demande_est_acceptee(
    client_reel, boite, monkeypatch
):
    from backend import codes

    appels = []
    hacher = codes.hash_password
    monkeypatch.setattr(
        codes, "hash_password", lambda mdp: appels.append(mdp) or hacher(mdp)
    )
    assert demander(client_reel).status_code == 202
    assert demander(client_reel).status_code == 429
    assert demander(client_reel, email="alice@example.com").status_code == 400
    assert len(appels) == 1
