# CLAUDE.md

Ce fichier guide Claude Code (claude.ai/code) dans ce dépôt.

SonicBand est une application web de gestion de groupes de musique (calendrier, membres, disponibilités, répertoires et setlists, équipements, infos pratiques, pièces jointes, mise à jour en direct) : un backend FastAPI + SQLAlchemy 2 (`backend/`) et un frontend Vue 3 + Vite + Pinia (`frontend/`, JavaScript sans TypeScript). Le README décrit les fonctionnalités en détail.

**Réponds en français.**

## Commandes

Les commandes backend se lancent depuis la **racine du dépôt** (le paquet s'importe sous le nom `backend.*`), venv activé :

```bash
./install.sh                      # première fois : crée backend/venv, installe les dépendances Python et npm
./start.sh                        # API (:8000) sur SQLite ./db.sqlite3 + frontend (:8080)
docker compose up -d --build      # les trois services sur PostgreSQL ; pas de rechargement à chaud, reconstruire après un changement

source backend/venv/bin/activate
python -m pytest backend/tests                                              # tous les tests
python -m pytest backend/tests/test_roles_api.py::test_le_createur_est_admin  # un seul test
python -c "import backend.main"                                             # l'API se charge (pas `cd backend && import main`, qui échoue)

# Données de démo, dans une base neuve (efface la base SQLite locale)
rm -f db.sqlite3 && DATABASE_URL=sqlite:///./db.sqlite3 python -m backend.seed_demo

ruff format backend && ruff check backend --fix   # Ruff s'installe à part (pipx install ruff)
```

Sans `DATABASE_URL`, le backend vise PostgreSQL sur localhost:5432, pas SQLite. Documentation de l'API : http://localhost:8000/docs.

Frontend, depuis `frontend/` (il n'y a pas de sous-dossier de code `SonicBandFront`) :

```bash
npm run dev                                       # port 8080
npx vitest run                                    # tous les tests (`npm run test:unit` reste en mode watch)
npx vitest run src/utils/__tests__/semaine.spec.js  # un fichier ; ajouter -t "nom" pour un seul test
npm run lint                                      # oxlint + eslint, modifie les fichiers (--fix)
npm run format                                    # Prettier ; la CI lance format:check
npm run build
```

La CI (`.github/workflows/ci.yml`) lance pytest, la vérification Prettier, oxlint, eslint, vitest et le build à chaque push. Elle ne lance pas Ruff.

## Règles à ne jamais casser

1. **Sécurité côté serveur** : toute route protégée passe par une dépendance (`CurrentUser`, `Membership`, `GestionnaireMembership`). Cacher un bouton dans Vue n'est pas une sécurité.
2. **Non-membre → 404 « Groupe introuvable. »**, pas 403 : on ne révèle pas l'existence d'un groupe. Rôle insuffisant → 403.
3. **Login** : même message 401 pour un e-mail inconnu et un mauvais mot de passe. L'e-mail est recherché sans tenir compte de la casse.
4. **Mots de passe** : uniquement `bcrypt`, via `security.py`. On dit « haché », jamais « chiffré ». Jamais de mot de passe ni de jeton dans les logs ou dans une URL (le WebSocket envoie le jeton dans son premier message).
5. **Schéma de la base** : un changement touche plusieurs fichiers, sans perte de données (voir « Architecture backend »).
6. **Suppressions explicites** : SQLite n'applique pas les cascades, le code supprime lui-même les données liées.
7. **Fichiers binaires** : colonne `deferred`, jamais chargée dans une liste. Limites vérifiées côté serveur : 10 pièces jointes par morceau, 10 Mo par pièce jointe, 5 Mo pour la photo d'un groupe.
8. **Temps réel** : la notification ne contient que `{"type": "maj", "id_grp": …}`, jamais de données.
9. **SQL** : toujours via SQLAlchemy (`select()`, paramètres). Jamais de f-string dans une requête ; seule exception, le DDL de `migrations.py`, construit à partir de constantes du code.
10. **Secrets** : ils viennent de `.env` ou des variables d'environnement. Ne jamais lire ni modifier `.env`, ne jamais committer de secret. Les valeurs par défaut de `config.py` et `docker-compose.yml` ne servent qu'au développement.

## Conventions

- **Langue** : identifiants, commentaires, docstrings, noms de tests, messages d'erreur de l'API et textes de l'interface sont en français.
- **Noms de champs** : les colonnes portent un suffixe de table (`nom_grp`, `titre_event`, `id_user`). Les schémas sont mixtes : les entrées n'ont pas de suffixe (`nom`), les sorties peuvent le garder (`GroupeOut.nom_grp`) ou non (`EvenementOut.titre`). Vérifier `schemas.py` avant d'utiliser un champ.
- **FastAPI** : dépendances typées avec `Annotated`, schémas Pydantic v2, `response_model` sur chaque route qui renvoie du JSON (pas sur les 204 ni les téléchargements de fichiers).
- **Vue** : Composition API avec `<script setup>`, `defineProps` / `defineEmits` / `defineModel`. Logique réutilisable → `src/composables/` (fonctions `useXxx`). Interface répétée → composant dans `src/components/`. Jamais de `v-html` sur une donnée utilisateur.
- **Formatage** : Ruff pour Python (`backend/ruff.toml`, lignes de 100), Prettier + oxlint + ESLint pour le front. Corriger les erreurs signalées au lieu de les contourner.
- Pas de code mort ni commenté, pas de `console.log` / `print` de debug.

## Architecture backend

Un module par domaine (`groupes`, `evenements`, `disponibilites`, `repertoires`, `equipements`, `auth`), chacun avec son routeur, ses requêtes et sa logique métier. Il n'y a pas de couche service. Les schémas Pydantic sont tous dans `schemas.py`.

**Autorisations** : elles passent par les dépendances de `permissions.py`. Les routes sous `/api/groupes/{id_grp}` prennent `Membership` (tout membre) ou `GestionnaireMembership` (admins seulement). Il faut aussi vérifier qu'un objet imbriqué appartient bien au groupe : c'est le rôle des fonctions `_get_*`.

**Changer le schéma** touche plusieurs endroits, car il n'y a pas d'Alembic :
- `models.py`
- `database/init.sql`, qui crée le schéma PostgreSQL au premier démarrage de Docker. `create_all` ne tourne que sur SQLite.
- `migrations.py` (`TABLES_AJOUTEES` / `COLONNES_AJOUTEES`), qui met à jour les bases existantes à chaque démarrage. Doit rester idempotent et marcher sur SQLite et PostgreSQL.
- Les tests de modèles `test_<table>.py`, qui peuvent vérifier l'ensemble exact des colonnes.

**Suppressions** : les clés étrangères de SQLite ne sont pas activées (pas de `PRAGMA foreign_keys`), donc `ON DELETE CASCADE` ne marche que sur PostgreSQL. Le code supprime les lignes liées à la main (fonctions de suppression de `evenements.py` et `groupes.py`) et nettoie les morceaux et équipements orphelins. Une nouvelle table qui référence un évènement, un groupe, un morceau ou un équipement doit être ajoutée à ces fonctions.

**Disponibilités** (`disponibilites.py`) : une ligne `Disponibilite` est `ponctuelle` (une date), `hebdo` (chaque semaine à partir de `date_dispo`, jusqu'à `date_fin_repet` si renseignée) ou `retiree` (annule une occurrence de la ligne `hebdo` désignée par `id_dispo_type`). Une heure de fin à 23:59 signifie minuit. Les créneaux « occupés » ne sont jamais stockés : ils sont calculés à partir des évènements auxquels l'utilisateur a répondu `present`, tous groupes confondus, et retirés des créneaux libres.

**Fichiers** (pièces jointes des morceaux, photos de groupe) : stockés en binaire dans la base.

## Temps réel (backend et frontend)

`MiddlewareTempsReel` (`temps_reel.py`) diffuse `{type: 'maj', id_grp}` sur le WebSocket `/api/temps-reel` après chaque POST/PUT/PATCH/DELETE réussi sous `/api/` (sauf login et register). Les routes n'ont rien à faire. `id_grp` est extrait du chemin `/api/groupes/{id}` ; sinon il est nul, ce qui veut dire « concerne tout le monde ». Les clients rechargent ensuite via l'API. Les connexions sont gardées en mémoire du processus : cela ne marche qu'avec un seul worker.

L'onglet à l'origine de la modification n'est pas prévenu, grâce à l'en-tête `X-Client-Id` posé par `services/api.js`. Il doit donc mettre à jour son propre état après une modification.

Les composants qui affichent des données du serveur s'abonnent avec `useTempsReel(recharger, { idGrp, occupe })`. `recharger` doit rafraîchir sans vider l'affichage ni écraser une saisie en cours ; `occupe` reporte le rechargement tant qu'une requête est en cours.

## Architecture frontend

- Tous les appels HTTP passent par `apiFetch` / `apiBlob` (`services/api.js`), jamais par `fetch` directement. Ils sont regroupés en un objet par domaine dans `services/` (ex. `evenementsApi`), dont les fonctions prennent le jeton en premier argument. Les erreurs sont des `ApiError` au message prêt à afficher.
- Les stores Pinia ne couvrent que l'authentification et les groupes/invitations de l'utilisateur. Le reste est chargé dans les vues et composants qui l'affichent.
- `router/index.js` protège les pages avec `meta.requiresAuth` et `meta.guestOnly`.
- Les photos de groupe exigent le jeton, donc un simple `<img src>` vers l'API échoue : utiliser `usePhotoGroupe` (`composables/photoGroupe.js`), qui télécharge et met en cache des URL blob.
- Vite redirige `/api` (WebSocket compris) vers le backend ; `API_PROXY_TARGET` change la cible. Le conteneur `frontend` lance le serveur de développement Vite, pas un build de production.

## Tests backend

Les tests `*_api.py` utilisent la fixture `ctx` (`tests/conftest.py`) : SQLite en mémoire, un groupe créé par Paul (admin) avec Arthur et Louis comme membres. L'authentification est remplacée ; pour changer d'utilisateur : `ctx.courant["id"] = ctx.ids["Arthur"]`.

## Sous-agents (`.claude/agents/`)

Délègue au bon agent dès que la tâche touche son domaine :

| Agent | Quand |
|---|---|
| `vue-refactor` | factoriser le front, extraire composants et composables, Pinia, Router |
| `fastapi-expert` | routes, Pydantic, SQLAlchemy, migrations, WebSocket |
| `docker-expert` | Dockerfiles, docker-compose, healthchecks, préparation à la production |
| `security-reviewer` | relecture sécurité en lecture seule (JWT, bcrypt, droits, CORS, XSS) avant un commit important |

Pour une grosse tâche transverse, lance plusieurs agents en parallèle sur des fichiers distincts, puis termine par `/verif`.

## Skills (`.claude/skills/`)

- `/verif` : formatage, lint, tests backend, build du front, chargement de l'API, config Docker. À lancer en fin de tâche et avant un commit. Ne lance pas vitest : le faire en plus si le front a changé.
- `/nettoyage-code` : détecte et supprime le code, les fichiers, les dépendances et les routes inutilisés. Lancé uniquement par l'utilisateur.

## Git

- On travaille **uniquement sur la branche `ia`**. Ne crée pas de branche, ne fais pas de `checkout` vers une autre branche, ne merge pas.
- Un commit par étape terminée et vérifiée (formatage et build OK), avec un message clair en français, puis `git push origin ia`. C'est le point de retour en cas de problème.
- Ne push jamais une étape qui casse le build, jamais avec `--force`, et jamais vers une autre branche que `ia`.

## Méthode de travail

1. Lire le code concerné avant de modifier.
2. Petits changements, un sujet à la fois.
3. Ne jamais changer le comportement pendant une factorisation.
4. Finir par `/verif`.
5. Résumer ce qui a changé et pourquoi.
