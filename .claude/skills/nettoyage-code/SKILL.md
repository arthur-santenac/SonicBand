---
name: nettoyage-code
description: Détecte et supprime le code mort de SonicBand (fichiers, composants, exports, imports, fonctions, dépendances npm/pip, routes API et styles inutilisés). À lancer avec /nettoyage-code.
disable-model-invocation: true
---

# Nettoyage du code mort

Objectif : supprimer ce qui ne sert à rien **sans rien casser**. Argument optionnel : `front`, `back` ou rien (les deux).

## 0. Sécurité

- On travaille uniquement sur la branche `ia` : ne crée jamais de branche. Vérifie avec `git branch --show-current` ; si ce n'est pas `ia`, arrête-toi et préviens.
- Vérifie `git status`. S'il y a des modifications non commitées, arrête-toi et demande de committer d'abord (ce commit sert de point de retour).

## 1. Détection front (`frontend`)

- `npx knip` (via `npx --yes knip` si absent) : fichiers, exports, dépendances et devDependencies inutilisés.
- Composants jamais importés : pour chaque fichier de `src/components/`, cherche son nom dans `src/` (import, balise PascalCase et kebab-case).
- Vues absentes de `src/router/index.js`.
- Fonctions de `services/api.js` jamais appelées, actions/getters Pinia jamais utilisés.
- `console.log`, code commenté, classes CSS non utilisées dans un `<style scoped>`.

## 2. Détection back (`backend/`)

- `ruff check backend --select F401,F811,F841,ERA001` : imports, redéfinitions, variables, code commenté.
- `vulture backend --min-confidence 80` (`pipx install vulture` si absent).
- Routes API jamais appelées : liste les chemins des décorateurs `@router.get/post/put/patch/delete`, cherche-les dans `frontend/src/services/` et `src/`.
- Schémas Pydantic jamais utilisés, paquets de `requirements.txt` jamais importés.

## 3. Faux positifs à NE PAS supprimer

- Fonctions utilisées via `Depends(...)`, décorateurs de routes, `response_model`, événements `startup`/`lifespan`, middleware.
- `migrations.py`, `database/init.sql`, modèles SQLAlchemy (même sans requête : ils définissent le schéma).
- Routes d'auth et `/api/auth/me`, la route WebSocket, routes utiles pour `/docs`.
- Imports dynamiques `() => import(...)` du router, composants enregistrés globalement dans `main.js`.
- Fichiers de config (`vite.config.*`, `eslint.config.*`, `Dockerfile`, `docker-compose*.yml`, `nginx.conf`).

## 4. Rapport puis suppression

Présente un tableau : élément, fichier:ligne, preuve (« 0 référence trouvée »), classement **Sûr** / **Douteux**.
- **Sûr** : supprime.
- **Douteux** (route API, dépendance, fichier entier) : demande confirmation avant.

## 5. Vérification

**N'utilise jamais Playwright MCP** (ni Chrome ou un autre navigateur piloté) sauf si l'utilisateur le demande explicitement dans son message. Pour vérifier le travail : uniquement les tests (backend et front), le build, ESLint et `/verif`.

- Front : `npm run build` puis `npx eslint src`.
- Back : `ruff check backend` puis `docker compose run --rm tests`.
- Si quelque chose casse, restaure l'élément (`git checkout -- <fichier>`).

## 6. Bilan

Nombre de fichiers et lignes supprimés (`git diff --stat`), dépendances retirées, éléments douteux laissés en place, puis, si la vérification est passée, commit et push sur `ia` (`git add -A && git commit -m "nettoyage du code mort" && git push origin ia`). Pour annuler avant ce commit : `git restore .` et `git clean -fd` (après accord).
