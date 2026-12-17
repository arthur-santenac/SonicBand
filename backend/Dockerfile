# Contexte de build : la racine du dépôt.
FROM python:3.12-slim AS base

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --uid 1000 --create-home sonicband

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 --start-period=30s --start-interval=1s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"]

# Développement et tests : le code est monté en volume par docker-compose.yml.
FROM base AS dev
COPY backend/requirements-dev.txt backend/requirements-dev.txt
RUN pip install --no-cache-dir -r backend/requirements-dev.txt
# /app doit être accessible en écriture pour le cache de pytest.
RUN chown sonicband /app
USER sonicband
# Le délai d'arrêt évite qu'un WebSocket ouvert bloque le rechargement.
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "backend", "--timeout-graceful-shutdown", "3"]

FROM base AS prod
COPY backend backend
USER sonicband
# Un seul worker : les connexions du temps réel sont gardées en mémoire du processus.
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--timeout-graceful-shutdown", "5"]
