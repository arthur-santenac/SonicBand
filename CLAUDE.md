# CLAUDE.md

Ce fichier guide Claude Code (claude.ai/code) dans ce dépôt.

SonicBand est une application web de gestion de groupes de musique (calendrier, membres, disponibilités, répertoires et setlists, équipements, infos pratiques, pièces jointes, mise à jour en direct) : un backend FastAPI + SQLAlchemy 2 (`backend/`) et un frontend Vue 3 + Vite + Pinia (`frontend/`, JavaScript sans TypeScript). Le README décrit les fonctionnalités en détail.

**Réponds en français.**

## Commandes

Le projet se lance **uniquement avec Docker**, depuis la racine du dépôt :

```bash
docker compose up -d --build      # mode dev : front Vite (:8080), API (:8000), PostgreSQL, Mailpit (e-mails reçus sur :8025) ; rechargement à chaud
docker compose run --rm tests     # tous les tests backend ; vérifie aussi que l'API se charge
docker compose run --rm tests python -m pytest backend/tests/test_roles_api.py::test_le_createur_est_admin  # un seul test
docker compose exec backend python -m backend.seed_demo   # données de démo

docker compose -f docker-compose.prod.yml up -d --build   # mode démo : front compilé servi par nginx (voir .env.example)
```

Les ports du mode dev ne sont ouverts que sur `127.0.0.1` : ne pas les exposer au réseau (serveur Vite, base au mot de passe connu). Le code est monté en volume en mode dev : ne reconstruire que si les dépendances Python changent. Pour npm, `docker compose restart frontend` suffit. `docker compose down` garde les données ; ne jamais ajouter `-v` sans accord. Documentation de l'API : http://localhost:8000/docs.

Frontend, quand le mode dev tourne :

```bash
docker compose exec frontend npx vitest run       # tous les tests (`npm run test:unit` reste en mode watch)
docker compose exec frontend npx vitest run src/utils/__tests__/semaine.spec.js  # un fichier ; ajouter -t "nom" pour un seul test
docker compose exec frontend npm run lint         # oxlint + eslint, modifie les fichiers (--fix)
docker compose exec frontend npm run format       # Prettier ; la CI lance format:check
docker compose exec frontend npm run build
```

Les hooks de Claude Code formatent le code depuis l'hôte : ils utilisent Ruff (`pipx install ruff`) et `frontend/node_modules` (`npm ci` dans `frontend/`). Sans eux, ils ne vérifient rien. Pour Ruff à la main : `ruff format backend && ruff check backend --fix`.

La CI (`.github/workflows/ci.yml`) lance pytest (sur un service `postgres:16`), la vérification Prettier, oxlint, eslint, vitest et le build à chaque push. Elle ne lance pas Ruff. Son job `e2e` lance aussi les tests de bout en bout (`frontend/e2e/`, Playwright) contre le mode démo : ils ne tournent **que dans la CI**, jamais sur la machine (ne pas lancer `npx playwright`). Leur résultat se lit sur GitHub. Cela ne change rien à l'interdiction de Playwright MCP ci-dessous.

## Vérification du travail

**N'utilise jamais Playwright MCP** (ni Chrome ou un autre navigateur piloté) sauf si l'utilisateur le demande explicitement dans son message. Pour vérifier le travail : uniquement les tests (backend et front), le build, ESLint et `/verif`. Cette règle vaut aussi pour les sous-agents et les skills.

## Règles à ne jamais casser

1. **Sécurité côté serveur** : toute route protégée passe par une dépendance (`CurrentUser`, `Membership`, `GestionnaireMembership`). Cacher un bouton dans Vue n'est pas une sécurité.
2. **Non-membre → 404 « Groupe introuvable. »**, pas 403 : on ne révèle pas l'existence d'un groupe. Rôle insuffisant → 403.
3. **Login** : même message 401 pour un e-mail inconnu et un mauvais mot de passe. L'e-mail est recherché sans tenir compte de la casse. Cinq échecs bloquent cet e-mail une heure (`tentatives.py`), qu'il ait un compte ou non.
4. **Mots de passe** : uniquement `bcrypt`, via `security.py`. `mdp_hash` est vide pour un compte Google sans mot de passe. On dit « haché », jamais « chiffré ». Jamais de mot de passe ni de jeton dans les logs ou dans une URL (le WebSocket envoie le jeton dans son premier message). Seule exception : le lien d'abonnement au calendrier (`calendrier.py`), car les agendas ne savent pas s'identifier autrement. Son jeton ne donne accès qu'au calendrier, en lecture ; il est stocké haché, remplaçable et masqué dans les journaux d'uvicorn et de nginx.
5. **Schéma de la base** : un changement touche plusieurs fichiers, sans perte de données (voir « Architecture backend »).
6. **Suppressions** : PostgreSQL supprime les données liées (`ON DELETE CASCADE`). Toute nouvelle clé étrangère doit avoir sa règle `ON DELETE`, dans `init.sql` et dans `models.py`.
7. **Fichiers binaires** : colonne `deferred`, jamais chargée dans une liste. Limites vérifiées côté serveur : 10 pièces jointes par morceau, 10 Mo par pièce jointe, 5 Mo pour la photo d'un groupe.
8. **Temps réel** : la notification ne contient que `{"type": "maj", "code_grp": …}`, jamais de données.
9. **SQL** : toujours via SQLAlchemy (`select()`, paramètres). Jamais de f-string dans une requête ; seule exception, le DDL de `migrations.py`, construit à partir de constantes du code.
10. **Secrets** : ils viennent de `.env` ou des variables d'environnement. Ne jamais lire ni modifier `.env`, ne jamais committer de secret. Les valeurs par défaut de `config.py` et `docker-compose.yml` ne servent qu'au développement.

## Conventions

- **Langue** : identifiants, commentaires, docstrings, noms de tests, messages d'erreur de l'API et textes de l'interface sont en français.
- **Noms de champs** : les colonnes portent un suffixe de table (`nom_grp`, `titre_event`, `id_user`). Les schémas sont mixtes : les entrées n'ont pas de suffixe (`nom`), les sorties peuvent le garder (`GroupeOut.nom_grp`) ou non (`EvenementOut.titre`). Vérifier `schemas.py` avant d'utiliser un champ.
- **FastAPI** : dépendances typées avec `Annotated`, schémas Pydantic v2, `response_model` sur chaque route qui renvoie du JSON (pas sur les 204 ni les téléchargements de fichiers).
- **Vue** : Composition API avec `<script setup>`, `defineProps` / `defineEmits` / `defineModel`. Logique réutilisable → `src/composables/` (fonctions `useXxx`). Interface répétée → composant dans `src/components/`. Jamais de `v-html` sur une donnée utilisateur.
- **Formatage** : Ruff pour Python (`backend/ruff.toml` : formatage à 88 colonnes, erreur au-delà de 100), Prettier + oxlint + ESLint pour le front. Un hook formate chaque fichier modifié et un autre vérifie `backend/` et `frontend/src` en fin de tâche. Corriger les erreurs signalées au lieu de les contourner.
- Pas de code mort ni commenté, pas de `console.log` / `print` de debug.

## Architecture backend

Un module par domaine (`groupes`, `fonctions`, `evenements`, `materiel`, `disponibilites`, `suggestions`, `repertoires`, `equipements`, `notifications`, `calendrier`, `auth`, `comptes`, `google`), chacun avec son routeur, ses requêtes et sa logique métier. Il n'y a pas de couche service. Les schémas Pydantic sont tous dans `schemas.py`.

**Autorisations** : elles passent par les dépendances de `permissions.py`. Les routes sous `/api/groupes/{code_grp}` prennent `Membership` (tout membre) ou `GestionnaireMembership` (admins seulement). Dans les adresses, groupes et évènements sont désignés par leur code public (`code_grp`, `code_event` : 10 lettres et chiffres aléatoires, `codes_publics.py`), jamais par leur id : les dépendances `IdGroupe` (`permissions.py`) et `IdEvenement` (`evenements.py`) le traduisent en id, ou répondent 404. Les autres ids imbriqués (répertoire, morceau, membre…) restent numériques. Il faut aussi vérifier qu'un objet imbriqué appartient bien au groupe : c'est le rôle des fonctions `_get_*`.

**Changer le schéma** touche plusieurs endroits, car il n'y a pas d'Alembic :
- `models.py`
- `database/init.sql`, qui crée le schéma PostgreSQL au premier démarrage de Docker. Les tests l'utilisent aussi.
- `migrations.py` (`TABLES_AJOUTEES` / `COLONNES_AJOUTEES`), qui met à jour les bases existantes à chaque démarrage. Doit rester idempotent.
- Les tests de modèles `test_<table>.py`, qui peuvent vérifier l'ensemble exact des colonnes.

**Suppressions** : supprimer un groupe, un évènement ou un morceau suffit, la base supprime en cascade les lignes liées. Le code ne gère que ce que la cascade ne sait pas faire : les évènements, morceaux et équipements peuvent être partagés entre groupes, donc on supprime ensuite ceux qui ne servent plus (`supprimer_donnees_groupe` dans `groupes.py`, `supprimer_equipements_orphelins` dans `equipements.py`, `supprimer_morceaux_orphelins` dans `repertoires.py`). Supprimer son compte (`comptes.py`) les utilise aussi. Quand un musicien quitte un groupe, `oublier_membre` (`evenements.py`) efface ses réponses et son matériel des évènements du groupe.

**Disponibilités** (`disponibilites.py`) : une ligne `Disponibilite` est `ponctuelle` (une date), `hebdo` (chaque semaine à partir de `date_dispo`, jusqu'à `date_fin_repet` si renseignée) ou `retiree` (annule une occurrence de la ligne `hebdo` désignée par `id_dispo_type`). Une heure de fin à 23:59 signifie minuit. Les créneaux « occupés » ne sont jamais stockés : ils sont calculés à partir des évènements auxquels l'utilisateur a répondu `present`, tous groupes confondus, et retirés des créneaux libres.

**Dates et heures** : saisies en heure française, alors que les conteneurs sont en UTC. Utiliser `aujourd_hui()` et `maintenant_local()` (`horloge.py`), jamais `date.today()`.

**Fichiers** (pièces jointes des morceaux, photos de groupe) : stockés en binaire dans la base.

## Temps réel (backend et frontend)

`MiddlewareTempsReel` (`temps_reel.py`) diffuse `{type: 'maj', code_grp}` sur le WebSocket `/api/temps-reel` après chaque POST/PUT/PATCH/DELETE réussi sous `/api/` (sauf `/api/notifications` et `/api/auth/`, hors `/api/auth/nom`). Les routes n'ont rien à faire. `code_grp` est extrait du chemin `/api/groupes/{code_grp}` ; la notification ne part alors qu'aux membres du groupe et aux invités en attente (calculés avant et après la requête). Sinon il est nul, ce qui veut dire « concerne tout le monde ». Une connexion dont la session est fermée (version changée, compte supprimé, jeton expiré) est coupée en 1008. Les clients rechargent ensuite via l'API. Les connexions sont gardées en mémoire du processus : cela ne marche qu'avec un seul worker. La tâche de fond des rappels (`rappels.py`, lancée dans le `lifespan`) le suppose aussi.

L'onglet à l'origine de la modification n'est pas prévenu, grâce à l'en-tête `X-Client-Id` posé par `services/api.js`. Il doit donc mettre à jour son propre état après une modification.

Les composants qui affichent des données du serveur s'abonnent avec `useTempsReel(recharger, { idGrp, occupe })`. `recharger` doit rafraîchir sans vider l'affichage ni écraser une saisie en cours ; `occupe` reporte le rechargement tant qu'une requête est en cours.

## Architecture frontend

- Tous les appels HTTP passent par `apiFetch` / `apiBlob` (`services/api.js`), jamais par `fetch` directement. Ils sont regroupés en un objet par domaine dans `services/` (ex. `evenementsApi`), dont les fonctions prennent le jeton en premier argument. Les erreurs sont des `ApiError` au message prêt à afficher.
- Les stores Pinia ne couvrent que l'authentification et les groupes/invitations de l'utilisateur. Le reste est chargé dans les vues et composants qui l'affichent.
- `router/index.js` protège les pages avec `meta.requiresAuth` et `meta.guestOnly`.
- Les photos de groupe exigent le jeton, donc un simple `<img src>` vers l'API échoue : utiliser `usePhotoGroupe` (`composables/photoGroupe.js`), qui télécharge et met en cache des URL blob.
- Vite redirige `/api` (WebSocket compris) vers le backend ; `API_PROXY_TARGET` change la cible. C'est le cas du mode dev ; en mode démo, nginx (`frontend/nginx.conf`) sert le build et fait cette redirection.

## Tests backend

Les tests tournent sur PostgreSQL, dans le service `db-test` (en mémoire, sur un réseau séparé de la base de dev). `tests/conftest.py` lit `TEST_DATABASE_URL`, refuse toute base dont le nom ne finit pas par `_test`, et recrée le schéma depuis `database/init.sql` avant chaque test de l'API.

Fixtures : `engine` (base propre), `api` (client et utilisateur courant, base vide) et `ctx` (un groupe créé par Paul, admin, avec Arthur et Louis comme membres). L'authentification est remplacée ; pour changer d'utilisateur : `ctx.courant["id"] = ctx.ids["Arthur"]`.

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

- `/verif` : formatage, lint, tests backend et front, build du front, chargement de l'API, config Docker. À lancer en fin de tâche et avant un commit.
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
