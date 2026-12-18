import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.activite import router as activite_router
from backend.auth import router as auth_router
from backend.calendrier import router as calendrier_router
from backend.comptes import router as comptes_router
from backend.config import get_settings, verifier_secret
from backend.disponibilites import router as disponibilites_router
from backend.equipements import router as equipements_router
from backend.evenements import router as evenements_router
from backend.fonctions import router as fonctions_router
from backend.google import router as google_router
from backend.groupes import router as groupes_router
from backend.materiel import router as materiel_router
from backend.musique import router as musique_router
from backend.notifications import router as notifications_router
from backend.rappels import tache_de_fond
from backend.repertoires import router as repertoires_router
from backend.suggestions import router as suggestions_router
from backend.tableau_de_bord import router as tableau_router
from backend.temps_reel import MiddlewareTempsReel
from backend.temps_reel import router as temps_reel_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from backend.database import engine
    from backend.migrations import mettre_a_jour_schema

    verifier_secret(get_settings())
    mettre_a_jour_schema(engine)
    if not get_settings().rappels_automatiques:
        yield
        return
    rappels = asyncio.create_task(tache_de_fond(engine))
    yield
    rappels.cancel()
    with suppress(asyncio.CancelledError):
        await rappels


app = FastAPI(title="SonicBand API", lifespan=lifespan)

app.add_middleware(MiddlewareTempsReel)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(comptes_router)
app.include_router(google_router)
app.include_router(groupes_router)
app.include_router(fonctions_router)
app.include_router(equipements_router)
app.include_router(repertoires_router)
app.include_router(musique_router)
app.include_router(disponibilites_router)
app.include_router(suggestions_router)
app.include_router(evenements_router)
app.include_router(materiel_router)
app.include_router(notifications_router)
app.include_router(activite_router)
app.include_router(tableau_router)
app.include_router(calendrier_router)
app.include_router(temps_reel_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
