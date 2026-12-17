"""Recherche de morceaux dans le catalogue d'Apple (API iTunes Search, gratuite, sans clé).

Le serveur interroge Apple à la place du navigateur : seul le texte cherché est envoyé.
Apple accepte une vingtaine de recherches par minute et par adresse : au-delà, on refuse
avant de l'appeler, et chaque réponse est gardée en mémoire un jour.
"""

import json
import time
from collections import OrderedDict, deque
from typing import Annotated
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException, Query, status

from backend.auth import CurrentUser
from backend.schemas import ResultatMusiqueOut

router = APIRouter(prefix="/api/musique", tags=["musique"])

ADRESSE_ITUNES = "https://itunes.apple.com/search"
DELAI_REPONSE = 5  # secondes
NB_RESULTATS = 8
NB_MAX_PAR_MINUTE = 20
DUREE_CACHE = 24 * 3600
TAILLE_CACHE = 500

_cache: OrderedDict[str, tuple[float, list[ResultatMusiqueOut]]] = OrderedDict()
_appels: deque[float] = deque()

INJOIGNABLE = (
    "La recherche de morceaux ne répond pas. Tu peux remplir le morceau à la main."
)


def interroger_itunes(terme: str) -> dict:
    """Réponse brute d'Apple pour ce texte."""
    parametres = urlencode(
        {
            "term": terme,
            "media": "music",
            "entity": "song",
            "limit": NB_RESULTATS,
            "country": "FR",
        }
    )
    requete = Request(
        f"{ADRESSE_ITUNES}?{parametres}", headers={"User-Agent": "SonicBand"}
    )
    with urlopen(requete, timeout=DELAI_REPONSE) as reponse:  # noqa: S310 (adresse fixe)
        return json.load(reponse)


def _lien_web(valeur, longueur_max: int = 255) -> str | None:
    if isinstance(valeur, str) and valeur.startswith("https://"):
        return valeur if len(valeur) <= longueur_max else None
    return None


def _resultats(donnees: dict) -> list[ResultatMusiqueOut]:
    resultats = []
    for r in donnees.get("results", []):
        titre = r.get("trackName")
        if r.get("kind") != "song" or not isinstance(titre, str):
            continue
        millisecondes = r.get("trackTimeMillis")
        resultats.append(
            ResultatMusiqueOut(
                titre=titre[:255],
                artiste=str(r.get("artistName") or "")[:255] or None,
                album=str(r.get("collectionName") or "")[:255] or None,
                duree=round(millisecondes / 1000)
                if isinstance(millisecondes, int) and 0 < millisecondes < 6_000_000
                else None,
                pochette=_lien_web(r.get("artworkUrl100")),
                lien_apple=_lien_web(r.get("trackViewUrl")),
            )
        )
    return resultats


def _reserver_un_appel(maintenant: float) -> None:
    while _appels and _appels[0] < maintenant - 60:
        _appels.popleft()
    if len(_appels) >= NB_MAX_PAR_MINUTE:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Trop de recherches en ce moment. Réessaie dans une minute.",
        )
    _appels.append(maintenant)


@router.get("/recherche", response_model=list[ResultatMusiqueOut])
def rechercher(
    _user: CurrentUser,
    q: Annotated[str, Query(min_length=2, max_length=100)],
) -> list[ResultatMusiqueOut]:
    terme = " ".join(q.split()).lower()
    maintenant = time.monotonic()
    en_cache = _cache.get(terme)
    if en_cache and en_cache[0] > maintenant - DUREE_CACHE:
        _cache.move_to_end(terme)
        return en_cache[1]

    _reserver_un_appel(maintenant)
    try:
        resultats = _resultats(interroger_itunes(terme))
    except (URLError, TimeoutError, ValueError, OSError) as err:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, INJOIGNABLE) from err
    _cache[terme] = (maintenant, resultats)
    while len(_cache) > TAILLE_CACHE:
        _cache.popitem(last=False)
    return resultats
