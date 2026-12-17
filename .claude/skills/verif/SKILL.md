---
name: verif
description: Vérification complète de SonicBand (formatage, lint, build du front, chargement de l'API, config Docker, tests). À utiliser à la fin d'une tâche, avant un commit, ou avec /verif.
---

# Vérification complète

**N'utilise jamais Playwright MCP** (ni Chrome ou un autre navigateur piloté) sauf si l'utilisateur le demande explicitement dans son message. Pour vérifier le travail : uniquement les tests (backend et front), le build, ESLint et `/verif`.

Lance chaque étape, continue même si une étape échoue, puis fais un bilan.

1. **Python** : `ruff format --check backend` et `ruff check backend`.
2. **API et tests back** : `docker compose run --rm tests`. Les tests chargent l'application : s'ils démarrent, l'API se charge.
3. **Front** (dans `frontend`) : `npx prettier --check "src/**/*.{vue,js,ts,css}"`, `npx eslint src`, `npx vitest run`, `npm run build`.
4. **Docker** : `docker compose config --quiet`, et le mode démo : `JWT_SECRET=x POSTGRES_PASSWORD=x docker compose -f docker-compose.prod.yml config --quiet`.
5. **Hygiène** : cherche `console.log`, `print(` de debug, `debugger`, `TODO` et secrets en dur (`JWT_SECRET=`, `password=`) dans le code suivi par git.

## Bilan

Tableau : étape, ✅ / ❌, détail. Pour chaque ❌, propose la correction ; corrige directement le formatage et le lint avec `ruff format`, `ruff check --fix`, `prettier --write`, `eslint --fix`, puis relance l'étape.
