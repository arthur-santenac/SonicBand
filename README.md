# SonicBand

Outil libre de gestion de groupes de musique : savoir qui est libre, fixer les répétitions et les concerts, préparer les setlists et le matériel, et partager les infos pratiques.

- **Backend** : FastAPI + SQLAlchemy 2 (`backend/`), base PostgreSQL 16.
- **Frontend** : Vue 3 + Vite + Pinia (`frontend/`).

## Fonctionnalités

- **Comptes** : inscription, connexion (jeton JWT). L'inscription avec e-mail et mot de passe n'aboutit qu'avec le code à 6 chiffres envoyé à l'adresse : sans ce code, le compte n'est pas créé, et personne ne peut prendre l'adresse d'un autre. Une nouvelle demande pour la même adresse remplace la précédente. Sans envoi d'e-mails configuré, on ne peut s'inscrire qu'avec Google. Après 5 échecs de connexion, l'e-mail est bloqué pendant 1 heure. Mot de passe oublié : un code à 6 chiffres est envoyé par e-mail (voir « Envoyer de vrais e-mails »). Double authentification facultative : un code par e-mail en plus du mot de passe ou de Google, à activer dans les paramètres. Connexion avec Google, si elle est configurée.
- **Groupes** : création (le créateur est admin), invitations par e-mail, boîte de réception, rôles admin / membre. Quand l'envoi d'e-mails est configuré, une invitation envoyée à une adresse n'arrive qu'à un compte qui a prouvé que l'adresse est la sienne : compte Google, ou code reçu par e-mail (paramètres, « Adresse e-mail »). Sinon, n'importe qui pourrait s'inscrire avec l'adresse d'un invité et prendre sa place. Les comptes créés depuis l'inscription par code sont vérifiés d'office ; seuls les anciens comptes peuvent encore avoir à le faire. Un admin peut changer le nom et la description du groupe, ou le supprimer. Chacun peut quitter un groupe, mais un admin seulement s'il reste un autre admin. Un admin peut ajouter une photo au groupe : elle remplace l'initiale partout où le groupe apparaît.
- **Disponibilités** : chaque musicien saisit ses plages libres (ponctuelles ou chaque semaine). La heat map du groupe montre quand tout le monde est libre, et l'application suggère les trois meilleures dates des quatre semaines à venir. Quand un musicien répond « Je viens » à un évènement, ce créneau devient « occupé » dans ses disponibilités et il n'est plus compté libre pour ses groupes.
- **Évènements** : les admins fixent une date. Il y a trois types d'évènements : répétition, concert, ou « autre » avec un nom libre (enregistrement, séance photo…). Un évènement peut se répéter chaque semaine ou toutes les deux semaines (52 dates au maximum) ; chaque date se modifie seule, et se supprime seule ou avec les suivantes. Dans l'Aperçu, chacun répond « Je viens » ou « Je ne peux pas », avec un commentaire s'il le souhaite (« j'arrive en retard »…).
- **Rôles de musicien** : chant, batterie, technicien son… ou un texte libre, affichés dans l'onglet Membres. Simple étiquette, sans droits.
- **Suivi des concerts** : idée de date, salle non réservée, salle réservée, planifié, en préparation ou assuré. Un admin le change sur la page du concert ; tout le groupe le voit.
- Chaque évènement a trois pages, que tous les membres consultent et que seuls les admins modifient (sauf les cases du matériel) :
  - **Infos pratiques** : heure d'arrivée et lieu, plus autant d'infos que voulu, chacune avec un titre et une description (logement, repas, contact sur place…) ;
  - **Setlist** : on ajoute un répertoire entier d'un coup (ou des morceaux un par un), puis on règle l'ordre. La durée totale s'affiche, comparée si besoin à une durée visée. Elle s'exporte en PDF ;
  - **Matériel** : matériel du groupe et des membres à emporter. Chaque membre coche ce qui est chargé et peut dire « Je l'apporte » ; un admin désigne qui apporte quoi.
- **Répertoires** : un répertoire par style, avec des morceaux, leur durée, des liens d'écoute (YouTube ou autre, Spotify, Apple Music ; la plateforme préférée se choisit dans les paramètres) et des pièces jointes (partitions, tablatures…). Tous les membres peuvent modifier un morceau, renommer ou supprimer un répertoire. En tapant un titre, l'application propose les morceaux semblables des autres répertoires du groupe, pour les réutiliser au lieu de les recopier. « Rechercher » remplit le titre, l'artiste, la durée, la pochette et le lien Apple Music depuis le catalogue d'Apple (gratuit, sans compte ; seul le texte cherché lui est envoyé).
- **Équipement** : le matériel de chaque membre et celui du groupe.
- **Paramètres** : nom affiché, mot de passe (les autres appareils sont déconnectés), suppression du compte (bloquée tant qu'on est le seul admin d'un groupe qui a d'autres membres), thème clair, sombre ou identique à celui de l'appareil (retenu dans le navigateur), rappels, calendrier, double authentification et compte Google.
- **Rappels** : trois jours avant un évènement pour ceux qui n'ont pas répondu, la veille pour ceux qui viennent. Ils arrivent dans la boîte de réception, et par e-mail si on le demande dans les paramètres (un code vérifie l'adresse, dix e-mails par jour au plus). Un admin peut aussi relancer ceux qui n'ont pas répondu.
- **Calendrier** : dans les paramètres, fichier `.ics` à télécharger ou lien d'abonnement pour Google Agenda et Apple Calendrier, avec les évènements de ses groupes sauf ceux refusés. L'abonnement demande une application en ligne : Google ne peut pas lire `localhost`.
- **Suppressions** : une fenêtre de confirmation pour les plus graves ; pour un morceau, une pièce jointe, une info ou un équipement, un bouton « Annuler » pendant 6 secondes.
- **Tableau de bord** : l'accueil montre, tous groupes confondus, les prochaines dates, celles où il faut encore répondre (avec réponse directe) et le matériel à apporter.
- **Feuille de route** : un onglet de chaque évènement réunit horaires, lieu, présents, infos pratiques, setlist et matériel, à imprimer ou enregistrer en PDF.
- **Activité** : un onglet du groupe montre qui a fait quoi ces 90 derniers jours (évènements, setlists, répertoires, matériel, membres). Les disponibilités et les réponses n'y figurent pas.
- **Temps réel** : quand un membre modifie quelque chose (évènement, réponse, setlist, dispos, invitation…), les pages ouvertes chez les autres se mettent à jour seules, sans recharger. Une saisie en cours n'est pas écrasée.

## Lancer le projet

Seul Docker est nécessaire :

```bash
docker compose up -d --build
```

- Application : http://localhost:8080
- API et sa documentation : http://localhost:8000/docs

Ces adresses ne marchent que sur ta machine. Pour ouvrir l'application depuis un téléphone ou un autre ordinateur, utilise le mode démo.

Le code est monté dans les conteneurs : une modification de `backend/` ou de `frontend/` est prise en compte sans rien relancer. Relance la commande ci-dessus seulement si les dépendances Python changent (`backend/requirements*.txt`) ; pour les dépendances npm, `docker compose restart frontend` suffit.

| But | Commande |
|---|---|
| État des conteneurs | `docker compose ps` |
| Journaux | `docker compose logs -f backend` |
| Arrêter (les données sont gardées) | `docker compose down` |
| Ajouter les données de démonstration | `docker compose exec backend python -m backend.seed_demo` |

La commande des données de démonstration affiche les comptes créés et leur mot de passe. Pour repartir d'une base vide, `docker compose down -v` **efface toutes les données**.

### Mode démo

Pour une démonstration, le frontend est compilé et servi par nginx, et seul le port de l'application est ouvert. Ce mode a sa propre base : il ne touche pas aux données de développement.

```bash
cp .env.example .env    # puis remplir JWT_SECRET et POSTGRES_PASSWORD
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec backend python -m backend.seed_demo   # facultatif
```

L'application est sur http://localhost:8080. Si le mode développement tourne en même temps, choisis un autre port avec `DEMO_PORT` dans `.env`. Tous les réglages sont décrits dans `.env.example`.

### Sauvegardes

En mode démo, le service `sauvegarde` copie la base au démarrage puis chaque jour dans `sauvegardes/` (ignoré par Git), et garde les 7 dernières (`SAUVEGARDES_GARDEES`). Ces fichiers contiennent les e-mails et les mots de passe hachés : ils ne sont lisibles que par `root`.

```bash
# Sauvegarder tout de suite
docker compose -f docker-compose.prod.yml exec sauvegarde sh /sauvegarde.sh une-fois
# Restaurer une sauvegarde : remplace le contenu de la base
docker compose -f docker-compose.prod.yml exec sauvegarde sh -c \
  'pg_restore --clean --if-exists --no-owner -d "$PGDATABASE" /sauvegardes/sonicband-AAAAMMJJ-HHMMSS.dump'
docker compose -f docker-compose.prod.yml restart backend
```

Une sauvegarde gardée sur le même disque disparaît avec lui : copie régulièrement le dossier ailleurs, par exemple avec `sudo rsync -a sauvegardes/ autre-machine:sonicband/`.

### Mettre en ligne en HTTPS

Il faut un serveur (une petite machine virtuelle Linux suffit), Docker et un nom de domaine.

1. Chez ton fournisseur de domaine, crée un enregistrement DNS `A` (et `AAAA` en IPv6) qui pointe le domaine, par exemple `sonicband.example.fr`, vers l'adresse IP du serveur. Attends qu'il réponde (`ping sonicband.example.fr`).
2. Ouvre les ports **80 et 443** du pare-feu du serveur, et seulement eux (avec SSH).
3. Sur le serveur, clone le dépôt et crée `.env` comme pour le mode démo, avec `DOMAINE=sonicband.example.fr` en plus.
4. Lance :

   ```bash
   docker compose -f docker-compose.prod.yml -f docker-compose.https.yml up -d --build
   ```

Caddy obtient le certificat de Let's Encrypt au premier démarrage puis le renouvelle tout seul. HTTP est redirigé vers HTTPS et les navigateurs sont priés de rester en HTTPS (HSTS). nginx n'est plus publié : seul Caddy le joint. Pour la connexion avec Google, ajoute `https://sonicband.example.fr` aux origines autorisées (voir plus bas).

En cas de problème, `docker compose -f docker-compose.prod.yml -f docker-compose.https.yml logs caddy` donne la raison (souvent un DNS pas encore à jour ou un port fermé).

### Envoyer de vrais e-mails

En mode dev, rien à faire : sans réglage dans `.env`, les e-mails partent vers **Mailpit**, un faux serveur d'e-mails lancé avec le reste. Il garde tout ce que l'application envoie (codes d'inscription, de connexion…) et l'affiche sur http://localhost:8025 ; rien ne part sur Internet.

En mode démo, sans ces réglages, l'application marche, mais les fonctions par e-mail affichent « L'envoi d'e-mails n'est pas configuré » et l'inscription par e-mail est fermée : seuls Google et les comptes de démonstration permettent d'entrer. Pour envoyer de vrais e-mails (dans l'un ou l'autre mode), avec un compte Gmail :

1. Sur https://myaccount.google.com/security, active la **validation en deux étapes** (obligatoire pour la suite).
2. Sur https://myaccount.google.com/apppasswords, crée un mot de passe d'application nommé « SonicBand ». Google affiche 16 lettres.
3. Dans `.env` (copié depuis `.env.example`), renseigne :

   ```
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=ton.adresse@gmail.com
   SMTP_PASSWORD=les 16 lettres, sans espaces
   ```

4. Relance la commande de démarrage (`docker compose up -d`, ou celle du mode démo).

Les comptes de démonstration ont des adresses en `example.com` : l'application ne leur écrit jamais.

### Activer la connexion avec Google

Facultatif, dans les deux modes. Sans ce réglage, le bouton Google est masqué.

1. Sur https://console.cloud.google.com, crée un projet « SonicBand ».
2. Menu **API et services > Écran de consentement OAuth** : type **Externe**, nom de l'application et ton adresse e-mail. Aucune autorisation particulière n'est nécessaire. Tant que l'application est en mode « Test », ajoute les adresses des personnes qui l'essaieront dans **Utilisateurs de test**, ou publie l'application.
3. Menu **API et services > Identifiants > Créer des identifiants > ID client OAuth**, type **Application Web**. Dans **Origines JavaScript autorisées**, ajoute `http://localhost` et `http://localhost:8080` (et l'adresse `https://` du site s'il est en ligne). Aucune URI de redirection.
4. Copie l'identifiant client (`….apps.googleusercontent.com`) dans `.env` : `GOOGLE_CLIENT_ID=…`, puis relance la commande de démarrage. Le code secret proposé par Google ne sert pas.

Ouvre l'application sur `http://localhost:8080` et non `http://127.0.0.1:8080`, que Google refuse. Si un compte existe déjà avec ton adresse, connecte-toi d'abord avec ton mot de passe, puis relie Google dans les paramètres.

## Base de données

- À la première création de la base, `database/init.sql` crée les tables. Les suppressions en cascade (`ON DELETE CASCADE`) sont faites par PostgreSQL.
- Les modèles SQLAlchemy sont dans `backend/models.py`. Ils correspondent à `database/init.sql`.
- **Mise à jour automatique d'une base existante** : au démarrage, `backend/migrations.py` ajoute les tables et les colonnes apparues depuis sa création, sans perdre de données. Les anciennes infos pratiques à champs fixes (logement, repas, transport, contact, autres infos) y deviennent des infos libres avec un titre et une description.

## Tests

```bash
# Backend, sur une base PostgreSQL de test séparée et effacée avant chaque test
docker compose run --rm tests
docker compose run --rm tests python -m pytest backend/tests/test_roles_api.py   # un seul fichier

# Frontend (le mode développement doit tourner)
docker compose exec frontend npx vitest run        # tests unitaires
docker compose exec frontend npm run lint          # oxlint + eslint
docker compose exec frontend npm run format:check  # Prettier
docker compose exec frontend npm run build
```

La CI GitHub (`.github/workflows/ci.yml`) lance tout cela à chaque push.

Les tests de bout en bout (`frontend/e2e/`, Playwright) suivent un vrai parcours dans Chromium : inscription de deux musiciens, création d'un groupe, invitation acceptée, date fixée, réponse vue en direct par l'autre. Ils tournent dans la CI, contre le mode démo complété par Mailpit (`docker-compose.e2e.yml`), où le test lit le code d'inscription reçu ; en cas d'échec, le rapport est joint au résultat sur GitHub.

## Arborescence

```
backend/            API FastAPI
  main.py           point d'entrée (routes, démarrage)
  auth.py           inscription, connexion, utilisateur courant
  comptes.py        mot de passe oublié, double authentification, réglages
  google.py         connexion avec Google
  tentatives.py     blocage après 5 échecs de connexion
  activite.py       journal d'activité d'un groupe
  tableau_de_bord.py accueil : mes prochaines dates, tous groupes confondus
  notifications.py  boîte de réception des rappels, relance par un admin
  rappels.py        rappels automatiques (tâche de fond)
  calendrier.py     export .ics et lien d'abonnement
  horloge.py        date et heure en France
  codes.py          codes à 6 chiffres envoyés par e-mail
  courriel.py       envoi d'e-mails (SMTP)
  groupes.py        groupes, photo, membres, rôles, invitations, quitter / supprimer
  evenements.py     évènements, réponses, infos pratiques, setlist
  disponibilites.py disponibilités et heat map du groupe
  suggestions.py    meilleures dates pour le groupe
  repertoires.py    répertoires, morceaux, pièces jointes
  musique.py        recherche de morceaux dans le catalogue d'Apple
  fonctions.py      rôles de musicien (chant, batterie…)
  materiel.py       matériel d'un évènement : qui l'apporte, ce qui est chargé
  equipements.py    matériel des membres et du groupe
  permissions.py    rôles admin / membre
  temps_reel.py     WebSocket : prévient les pages ouvertes qu'une donnée a changé
  migrations.py     mise à jour d'une base existante
  tests/            tests pytest (fixture commune dans conftest.py)
database/init.sql   schéma PostgreSQL
docker-compose.yml       mode développement et tests
docker-compose.prod.yml  mode démo (frontend compilé, nginx) et sauvegardes
docker-compose.https.yml ajout au mode démo : HTTPS avec Caddy
deploiement/             script de sauvegarde, Caddyfile, réglage nginx derrière Caddy
frontend/           application Vue (Vite)
  src/views/        pages (accueil, groupe, évènement, disponibilités…)
  src/components/   composants (formulaires, listes, pages d'un évènement…)
  src/services/     appels à l'API
  src/stores/       état partagé (Pinia)
  src/composables/  useTempsReel (recharge un composant quand ses données changent),
                    useChargement et useAction (chargements, envois, erreurs),
                    useTheme (clair / sombre), photo du groupe (affichage et envoi)
  src/utils/        fonctions de dates et d'affichage, avec leurs tests
```
