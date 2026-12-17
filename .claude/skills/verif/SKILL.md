---
name: verif
description: Vérification complète de SonicBand (formatage, lint, build du front, chargement de l'API, config Docker, tests). À utiliser à la fin d'une tâche, avant un commit, ou avec /verif.
---

# Vérification complète

Lance chaque étape, continue même si une étape échoue, puis fais un bilan.

1. **Python** : `ruff format --check backend` et `ruff check backend`.
2. **API** : `cd backend && python -c "import main"` (l'app se charge sans erreur).
3. **Tests back** : `pytest` s'il existe un dossier de tests, sinon indique « pas de tests ».
4. **Front** (dans `frontend/SonicBandFront`) : `npx prettier --check "src/**/*.{vue,js,ts,css}"`, `npx eslint src`, `npm run build`.
5. **Docker** : `docker compose config --quiet` (si Docker est installé).
6. **Hygiène** : cherche `console.log`, `print(` de debug, `debugger`, `TODO` et secrets en dur (`JWT_SECRET=`, `password=`) dans le code suivi par git.

## Bilan

Tableau : étape, ✅ / ❌, détail. Pour chaque ❌, propose la correction ; corrige directement le formatage et le lint avec `ruff format`, `ruff check --fix`, `prettier --write`, `eslint --fix`, puis relance l'étape.
