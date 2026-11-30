#!/usr/bin/env bash
# Installation sans Docker : environnement Python du backend et dépendances du frontend.
set -e
cd "$(dirname "$0")"

python3 -m venv backend/venv
source backend/venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements-dev.txt

cd frontend/SonicBandFront
npm install

echo "Installation terminée. Lance ./start.sh pour démarrer SonicBand."
