"""Envoi d'e-mails par SMTP (réglages SMTP_* de config.py).

Sans SMTP_HOST, rien n'est envoyé : les fonctions qui en dépendent répondent 503.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from fastapi import HTTPException, status

from backend.config import get_settings

journal = logging.getLogger(__name__)

# Domaines réservés aux exemples et aux tests (comptes de démo) : jamais de vrai destinataire.
DOMAINES_RESERVES = ("example.com", "example.net", "example.org")
SUFFIXES_RESERVES = (".example", ".test", ".invalid", ".localhost")
DELAI_SMTP = 15


def exiger_courriel() -> None:
    if not get_settings().courriel_configure:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "L'envoi d'e-mails n'est pas configuré sur ce serveur.",
        )


def est_reserve(adresse: str) -> bool:
    domaine = adresse.rsplit("@", 1)[-1].lower()
    return domaine in DOMAINES_RESERVES or domaine.endswith(SUFFIXES_RESERVES)


class ConnexionNonChiffree(smtplib.SMTPException):
    """Le serveur ne propose pas STARTTLS alors qu'il faut lui envoyer des identifiants."""


def _chiffrer(
    connexion: smtplib.SMTP, contexte: ssl.SSLContext, identifie: bool
) -> None:
    """Passe la connexion en STARTTLS si le serveur le propose.

    Sinon, l'envoi reste en clair, mais seulement sans identifiants (relais local comme
    Mailpit) : ils ne doivent jamais circuler en clair.
    """
    connexion.ehlo()
    if connexion.has_extn("starttls"):
        connexion.starttls(context=contexte)
        connexion.ehlo()
    elif identifie:
        raise ConnexionNonChiffree


def envoyer(destinataire: str, sujet: str, texte: str) -> bool:
    """Envoie un e-mail (bloquant : à appeler en tâche de fond). Renvoie True s'il est parti."""
    reglages = get_settings()
    if not reglages.courriel_configure or est_reserve(destinataire):
        return False
    message = EmailMessage()
    message["From"] = formataddr(("SonicBand", reglages.expediteur))
    message["To"] = destinataire
    message["Subject"] = sujet
    message.set_content(f"{texte}\n\n— SonicBand\n")

    hote, port = reglages.smtp_host, reglages.smtp_port
    contexte = ssl.create_default_context()
    try:
        if port == 465:
            connexion = smtplib.SMTP_SSL(
                hote, port, timeout=DELAI_SMTP, context=contexte
            )
        else:
            connexion = smtplib.SMTP(hote, port, timeout=DELAI_SMTP)
        with connexion:
            if port != 465:
                _chiffrer(connexion, contexte, identifie=bool(reglages.smtp_user))
            if reglages.smtp_user:
                connexion.login(reglages.smtp_user, reglages.smtp_password)
            connexion.send_message(message)
    except ConnexionNonChiffree:
        journal.error(
            "E-mail non envoyé : le serveur SMTP ne propose pas STARTTLS, "
            "les identifiants ne partent pas en clair"
        )
        return False
    except (OSError, smtplib.SMTPException) as err:
        # Ni le destinataire ni le contenu (qui peut être un code) dans les journaux.
        journal.error("E-mail non envoyé (%s)", type(err).__name__)
        return False
    return True
