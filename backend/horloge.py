"""Date et heure en France : les évènements sont saisis en heure locale, alors que les
conteneurs sont en UTC."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

FUSEAU = ZoneInfo("Europe/Paris")


def maintenant_local() -> datetime:
    return datetime.now(FUSEAU).replace(tzinfo=None)


def aujourd_hui() -> date:
    return maintenant_local().date()
