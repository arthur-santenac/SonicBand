"""Codes publics des groupes et des évènements, utilisés dans les adresses.

Ils remplacent l'identifiant en base, qui révélerait combien de groupes et
d'évènements existent. Tirés au hasard, uniques, ils ne changent jamais.
"""

import secrets
import string

LONGUEUR_CODE = 10
ALPHABET = string.ascii_letters + string.digits


def nouveau_code() -> str:
    """Code aléatoire de `LONGUEUR_CODE` caractères de `ALPHABET`."""
    return "".join(secrets.choice(ALPHABET) for _ in range(LONGUEUR_CODE))
