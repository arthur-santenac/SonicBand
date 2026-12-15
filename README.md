# SonicBand

Outil libre de gestion de groupes de musique : savoir qui est libre, fixer les répétitions et les concerts, préparer les setlists et le matériel, et partager les infos pratiques.

- **Backend** : FastAPI + SQLAlchemy 2 (`backend/`), base PostgreSQL (Docker) ou SQLite (sans Docker).
- **Frontend** : Vue 3 + Vite + Pinia (`frontend/`).

## Fonctionnalités

- **Comptes** : inscription, connexion (jeton JWT).
- **Groupes** : création (le créateur est admin), invitations par e-mail, boîte de réception, rôles admin / membre. Un admin peut supprimer le groupe. Chacun peut quitter un groupe, mais un admin seulement s'il reste un autre admin. Un admin peut ajouter une photo au groupe : elle remplace l'initiale partout où le groupe apparaît.
- **Disponibilités** : chaque musicien saisit ses plages libres (ponctuelles ou chaque semaine). La heat map du groupe montre quand tout le monde est libre. Quand un musicien répond « Je viens » à un évènement, ce créneau devient « occupé » dans ses disponibilités et il n'est plus compté libre pour ses groupes.
- **Évènements** : les admins fixent une date. Il y a trois types d'évènements : répétition, concert, ou « autre » avec un nom libre (enregistrement, séance photo…). Dans l'Aperçu, chacun répond « Je viens » ou « Je ne peux pas ».
- Chaque évènement a trois pages, que tous les membres consultent et que seuls les admins modifient :
  - **Infos pratiques** : heure d'arrivée et lieu, plus autant d'infos que voulu, chacune avec un titre et une description (logement, repas, contact sur place…) ;
  - **Setlist** : on ajoute un répertoire entier d'un coup (ou des morceaux un par un), puis on règle l'ordre. Elle s'exporte en PDF ;
  - **Matériel** : matériel du groupe et des membres à emporter.
- **Répertoires** : un répertoire par style, avec des morceaux, des liens d'écoute et des pièces jointes (partitions, tablatures…).
- **Équipement** : le matériel de chaque membre et celui du groupe.
- **Temps réel** : quand un membre modifie quelque chose (évènement, réponse, setlist, dispos, invitation…), les pages ouvertes chez les autres se mettent à jour seules, sans recharger. Une saisie en cours n'est pas écrasée.

## Lancer avec Docker

Docker lance tout : PostgreSQL, le backend et le frontend. Seul Docker est nécessaire, pas besoin de Python ni de Node :

```bash
docker compose up -d --build  # application sur http://localhost:8080, API sur http://localhost:8000
```

Après une modification du code, relancer `docker compose up -d --build` pour reconstruire les conteneurs. `docker compose down` arrête tout. `docker compose ps` affiche l'état des conteneurs. À la première création de la base, `database/init.sql` crée les tables.

## Lancer sans Docker (SQLite)

La première fois :

```bash
./install.sh
```

Ce script crée `backend/venv`, installe les dépendances Python et installe celles du frontend.

Ensuite, à chaque fois :

```bash
./start.sh
```

Ce script lance l'API avec la base `db.sqlite3` et le frontend. Ouvre ensuite http://localhost:8080.

Si tu préfères lancer à la main :

```bash
# Terminal 1 : backend
source backend/venv/bin/activate
export DATABASE_URL=sqlite:///./db.sqlite3
python -m uvicorn backend.main:app --reload

# Terminal 2 : frontend
cd frontend
npm run dev
```

## Données de démonstration avec docker

```bash
docker compose down -v
docker compose up -d --build
docker compose exec backend python -m backend.seed_demo
```

Ouvrir http://localhost:8080

## Données de démonstration sans docker

```bash
./install.sh
rm -f db.sqlite3
source backend/venv/bin/activate
DATABASE_URL=sqlite:///./db.sqlite3 python -m backend.seed_demo
./start.sh
```

Ouvrir http://localhost:8080


## Base de données

- Les modèles SQLAlchemy sont dans `backend/models.py`. Ils correspondent à `database/init.sql`.
- **Mise à jour automatique d'une base existante** : au démarrage, `backend/migrations.py` ajoute les tables et les colonnes apparues depuis sa création, sans perdre de données. Les anciennes infos pratiques à champs fixes (logement, repas, transport, contact, autres infos) y deviennent des infos libres avec un titre et une description. Ça vaut pour SQLite comme pour PostgreSQL. Avec SQLite, les tables manquantes sont aussi créées au démarrage.

## Tests

```bash
# Backend
source backend/venv/bin/activate
python -m pytest backend/tests

# Frontend
cd frontend
npx vitest run        # tests unitaires
npm run lint          # oxlint + eslint
npm run format:check  # Prettier
npm run build
```

La CI GitHub (`.github/workflows/ci.yml`) lance tout cela à chaque push.

## Arborescence

```
backend/            API FastAPI
  main.py           point d'entrée (routes, démarrage)
  auth.py           inscription, connexion, utilisateur courant
  groupes.py        groupes, photo, membres, rôles, invitations, quitter / supprimer
  evenements.py     évènements, réponses, infos pratiques, setlist, matériel
  disponibilites.py disponibilités et heat map du groupe
  repertoires.py    répertoires, morceaux, pièces jointes
  equipements.py    matériel des membres et du groupe
  permissions.py    rôles admin / membre
  temps_reel.py     WebSocket : prévient les pages ouvertes qu'une donnée a changé
  migrations.py     mise à jour d'une base existante
  tests/            tests pytest (fixture commune dans conftest.py)
database/init.sql   schéma PostgreSQL (Docker)
frontend/           application Vue (Vite)
  src/views/        pages (accueil, groupe, évènement, disponibilités…)
  src/components/   composants (formulaires, listes, pages d'un évènement…)
  src/services/     appels à l'API
  src/stores/       état partagé (Pinia)
  src/composables/  useTempsReel (recharge un composant quand ses données changent),
                    photo du groupe (affichage et envoi)
  src/utils/        fonctions de dates et d'affichage, avec leurs tests
```
