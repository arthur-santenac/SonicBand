CREATE TABLE Utilisateur (
    id_user SERIAL PRIMARY KEY,
    nom_user VARCHAR(255) NOT NULL,
    email_user VARCHAR(255) UNIQUE NOT NULL,
    -- Vide pour un compte créé avec Google, tant qu'il n'a pas choisi de mot de passe.
    mdp_hash VARCHAR(255),
    -- Identifiant permanent du compte Google relié.
    google_sub VARCHAR(255) UNIQUE,
    -- Incluse dans les jetons : l'augmenter ferme toutes les sessions ouvertes.
    version_session INT NOT NULL DEFAULT 0,
    -- Demander un code envoyé par e-mail en plus du mot de passe.
    double_auth BOOLEAN NOT NULL DEFAULT FALSE,
    -- Recevoir aussi les rappels d'évènements par e-mail.
    rappels_email BOOLEAN NOT NULL DEFAULT FALSE,
    -- L'adresse a été prouvée (code reçu par e-mail ou compte Google).
    email_verifie BOOLEAN NOT NULL DEFAULT FALSE,
    -- Jeton haché du lien d'abonnement au calendrier.
    calendrier_hash VARCHAR(64) UNIQUE,
    -- Plateforme d'écoute préférée ; NULL = YouTube.
    plateforme_musique VARCHAR(10)
        CHECK (plateforme_musique IN ('youtube', 'spotify', 'apple')),
    date_crea_user TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Essais de connexion récents, pour bloquer les essais de mots de passe en série.
-- Pas de clé étrangère : les e-mails sans compte sont comptés aussi.
CREATE TABLE Tentative_Connexion (
    email VARCHAR(255) PRIMARY KEY,
    nb_essais INT NOT NULL,
    dernier_essai TIMESTAMP NOT NULL
);

-- Codes envoyés par e-mail, stockés hachés : un par utilisateur et par usage.
CREATE TABLE Code_Verification (
    id_user INT NOT NULL,
    usage VARCHAR(20) NOT NULL
        CHECK (usage IN ('reinitialisation', 'connexion', 'activation', 'rappels',
                         'verification')),
    code_hash VARCHAR(64) NOT NULL,
    expire_le TIMESTAMP NOT NULL,
    nb_essais INT NOT NULL,
    nb_envois INT NOT NULL,
    premier_envoi TIMESTAMP NOT NULL,
    PRIMARY KEY (id_user, usage),
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE
);

-- Inscription par e-mail en attente du code (une par adresse) : le compte n'est créé
-- qu'avec le bon code.
CREATE TABLE Inscription (
    email_insc VARCHAR(255) PRIMARY KEY,
    nom_insc VARCHAR(255) NOT NULL,
    mdp_hash_insc VARCHAR(255) NOT NULL,
    -- SHA-256 du jeton rendu à l'auteur de la demande, exigé avec le code.
    jeton_hash_insc VARCHAR(64) NOT NULL,
    code_hash VARCHAR(64) NOT NULL,
    expire_le TIMESTAMP NOT NULL,
    nb_essais INT NOT NULL,
    nb_envois INT NOT NULL,
    premier_envoi TIMESTAMP NOT NULL
);

CREATE TABLE Disponibilite (
    id_dispo SERIAL PRIMARY KEY,
    date_dispo DATE NOT NULL,
    heure_debut_dispo TIME NOT NULL,
    heure_fin_dispo TIME NOT NULL,
    statut VARCHAR(50) NOT NULL,
    id_user INT NOT NULL,
    -- Planning type (statut 'hebdo') : dernier jour de répétition, NULL = sans fin.
    date_fin_repet DATE,
    -- Plage retirée pour une semaine (statut 'retiree') : la plage 'hebdo' concernée.
    id_dispo_type INT,
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE,
    FOREIGN KEY (id_dispo_type) REFERENCES Disponibilite(id_dispo) ON DELETE CASCADE
);

CREATE INDEX disponibilite_user_date ON Disponibilite (id_user, date_dispo);

CREATE TABLE Equipement (
    id_equipement SERIAL PRIMARY KEY,
    nom_equipement VARCHAR(255) NOT NULL,
    cat_equipement VARCHAR(255)
);

CREATE TABLE Utilisateur_Equipement (
    id_user INT NOT NULL,
    id_equipement INT NOT NULL,
    PRIMARY KEY (id_user, id_equipement),
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE,
    FOREIGN KEY (id_equipement) REFERENCES Equipement(id_equipement) ON DELETE CASCADE
);

CREATE TABLE Groupe (
    id_grp SERIAL PRIMARY KEY,
    -- Code public (10 lettres et chiffres), utilisé dans les adresses à la place de l'id.
    code_grp VARCHAR(10) UNIQUE NOT NULL,
    nom_grp VARCHAR(255) NOT NULL,
    description_grp TEXT,
    url_photo VARCHAR(255),
    date_crea_grp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Photo d'un groupe (une au plus). Groupe.url_photo pointe vers la route qui la renvoie.
CREATE TABLE Groupe_Photo (
    id_grp INT PRIMARY KEY,
    type_mime VARCHAR(50) NOT NULL,
    contenu BYTEA NOT NULL,
    date_maj TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_grp) REFERENCES Groupe(id_grp) ON DELETE CASCADE
);

CREATE TABLE Groupe_Equipement (
    id_grp INT NOT NULL,
    id_equipement INT NOT NULL,
    PRIMARY KEY (id_grp, id_equipement),
    FOREIGN KEY (id_grp) REFERENCES Groupe(id_grp) ON DELETE CASCADE,
    FOREIGN KEY (id_equipement) REFERENCES Equipement(id_equipement) ON DELETE CASCADE
);

CREATE TABLE Utilisateur_Groupe (
    id_user INT NOT NULL,
    id_grp INT NOT NULL,
    role VARCHAR(100),
    date_rejoint TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_user, id_grp),
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE,
    FOREIGN KEY (id_grp) REFERENCES Groupe(id_grp) ON DELETE CASCADE
);

-- Rôles d'un musicien dans un groupe (chant, batterie…) : des étiquettes, sans droits.
CREATE TABLE Membre_Fonction (
    id_user INT NOT NULL,
    id_grp INT NOT NULL,
    nom_fonction VARCHAR(50) NOT NULL,
    PRIMARY KEY (id_user, id_grp, nom_fonction),
    FOREIGN KEY (id_user, id_grp)
        REFERENCES Utilisateur_Groupe(id_user, id_grp) ON DELETE CASCADE
);

CREATE TABLE Repertoire (
    id_rep SERIAL PRIMARY KEY,
    nom_rep VARCHAR(255) NOT NULL,
    id_grp INT NOT NULL,
    FOREIGN KEY (id_grp) REFERENCES Groupe(id_grp) ON DELETE CASCADE
);

CREATE TABLE Evenement (
    id_event SERIAL PRIMARY KEY,
    -- Code public (10 lettres et chiffres), utilisé dans les adresses à la place de l'id.
    code_event VARCHAR(10) UNIQUE NOT NULL,
    titre_event VARCHAR(255) NOT NULL,
    type VARCHAR(100),
    date_event DATE,
    -- Dernier jour d'un évènement sur plusieurs jours (NULL = même jour que date_event).
    date_fin_event DATE,
    heure_debut_event TIME,
    heure_fin_event TIME,
    lieu_event VARCHAR(255),
    -- Heure à laquelle les musiciens doivent arriver (les autres infos sont dans Evenement_Info).
    heure_arrivee TIME,
    -- Dates d'un évènement récurrent : toutes portent l'id de la première. Ce n'est pas une
    -- clé étrangère, car la première date peut être supprimée sans les autres.
    id_serie INT,
    -- Avancement d'un concert ; NULL = non précisé.
    etat_event VARCHAR(20) CHECK (etat_event IN (
        'idee', 'salle_non_reservee', 'salle_reservee', 'planifie', 'en_preparation', 'assure'
    )),
    -- Durée prévue pour la setlist, en minutes.
    duree_visee INT
);

CREATE TABLE Groupe_Evenement (
    id_grp INT NOT NULL,
    id_event INT NOT NULL,
    PRIMARY KEY (id_grp, id_event),
    FOREIGN KEY (id_grp) REFERENCES Groupe(id_grp) ON DELETE CASCADE,
    FOREIGN KEY (id_event) REFERENCES Evenement(id_event) ON DELETE CASCADE
);

-- Réponse d'un musicien à un évènement : « Je viens » (present) ou « Je ne peux pas » (absent).
CREATE TABLE Participation (
    id_user INT NOT NULL,
    id_event INT NOT NULL,
    reponse VARCHAR(20) NOT NULL CHECK (reponse IN ('present', 'absent')),
    commentaire VARCHAR(300),
    date_reponse TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_user, id_event),
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE,
    FOREIGN KEY (id_event) REFERENCES Evenement(id_event) ON DELETE CASCADE
);

-- Rappels affichés dans la boîte de réception (une seule fois par type et par évènement).
CREATE TABLE Notification (
    id_notif SERIAL PRIMARY KEY,
    id_user INT NOT NULL,
    id_event INT NOT NULL,
    type_notif VARCHAR(20) NOT NULL
        CHECK (type_notif IN ('sans_reponse', 'veille', 'relance')),
    lue BOOLEAN NOT NULL DEFAULT FALSE,
    date_notif TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (id_user, id_event, type_notif),
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE,
    FOREIGN KEY (id_event) REFERENCES Evenement(id_event) ON DELETE CASCADE
);

CREATE TABLE Evenement_Equipement (
    id_event INT NOT NULL,
    id_equipement INT NOT NULL,
    -- Musicien qui l'apporte, et matériel déjà chargé ou non.
    apporte_par INT,
    charge BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (id_event, id_equipement),
    FOREIGN KEY (apporte_par) REFERENCES Utilisateur(id_user) ON DELETE SET NULL,
    FOREIGN KEY (id_event) REFERENCES Evenement(id_event) ON DELETE CASCADE,
    FOREIGN KEY (id_equipement) REFERENCES Equipement(id_equipement) ON DELETE CASCADE
);

CREATE TABLE Morceau (
    id_song SERIAL PRIMARY KEY,
    titre_song VARCHAR(255) NOT NULL,
    compositeur VARCHAR(255),
    -- YouTube ou tout autre lien d'écoute.
    lien_youtube VARCHAR(255),
    lien_spotify VARCHAR(255),
    lien_apple VARCHAR(255),
    url_img VARCHAR(255),
    -- Durée en secondes.
    duree_song INT,
    date_crea_song TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Fichiers joints à un morceau (partition, tablature, maquette audio, paroles…).
-- Le contenu est stocké dans la base, 10 Mo maximum par fichier (vérifié par l'API).
CREATE TABLE Piece_Jointe (
    id_pj SERIAL PRIMARY KEY,
    id_song INT NOT NULL,
    nom_fichier VARCHAR(255) NOT NULL,
    type_mime VARCHAR(255) NOT NULL,
    taille INT NOT NULL,
    contenu BYTEA NOT NULL,
    date_ajout TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_song) REFERENCES Morceau(id_song) ON DELETE CASCADE
);

CREATE INDEX ix_piece_jointe_id_song ON Piece_Jointe (id_song);

CREATE TABLE Repertoire_Morceau (
    id_rep INT NOT NULL,
    id_song INT NOT NULL,
    position INT,
    PRIMARY KEY (id_rep, id_song),
    FOREIGN KEY (id_rep) REFERENCES Repertoire(id_rep) ON DELETE CASCADE,
    FOREIGN KEY (id_song) REFERENCES Morceau(id_song) ON DELETE CASCADE
);

-- Setlist d'un évènement (concert, répétition ou autre) : morceaux dans l'ordre.
-- Infos pratiques d'un évènement, ajoutées par les admins : un titre et une description.
-- Journal d'activité d'un groupe : qui a fait quoi (voir backend/activite.py).
CREATE TABLE Activite (
    id_activite SERIAL PRIMARY KEY,
    id_grp INT NOT NULL,
    -- NULL si l'auteur a supprimé son compte.
    id_user INT,
    action VARCHAR(40) NOT NULL,
    cible VARCHAR(255),
    date_activite TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_grp) REFERENCES Groupe(id_grp) ON DELETE CASCADE,
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE SET NULL
);
CREATE INDEX ix_activite_id_grp_date ON Activite (id_grp, date_activite);

CREATE TABLE Evenement_Info (
    id_info SERIAL PRIMARY KEY,
    id_event INT NOT NULL,
    titre_info VARCHAR(100) NOT NULL,
    description_info TEXT,
    FOREIGN KEY (id_event) REFERENCES Evenement(id_event) ON DELETE CASCADE
);
CREATE INDEX ix_evenement_info_id_event ON Evenement_Info (id_event);

CREATE TABLE Evenement_Morceau (
    id_event INT NOT NULL,
    id_song INT NOT NULL,
    position INT NOT NULL,
    PRIMARY KEY (id_event, id_song),
    FOREIGN KEY (id_event) REFERENCES Evenement(id_event) ON DELETE CASCADE,
    FOREIGN KEY (id_song) REFERENCES Morceau(id_song) ON DELETE CASCADE
);

CREATE TABLE Vote (
    id_vote SERIAL PRIMARY KEY,
    note INT CHECK (note >= 0 AND note <= 5),
    id_user INT NOT NULL,
    id_song INT NOT NULL,
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE,
    FOREIGN KEY (id_song) REFERENCES Morceau(id_song) ON DELETE CASCADE
);

-- Invitations à rejoindre un groupe (boîte de réception).
-- id_user est renseigné si un compte existe avec cet e-mail (ou à l'inscription).
CREATE TABLE Invitation (
    id_invit SERIAL PRIMARY KEY,
    id_grp INT NOT NULL,
    email_invit VARCHAR(255) NOT NULL,
    id_user INT,
    invite_par INT,
    statut VARCHAR(20) NOT NULL DEFAULT 'en_attente'
        CHECK (statut IN ('en_attente', 'acceptee', 'refusee')),
    date_invit TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_grp) REFERENCES Groupe(id_grp) ON DELETE CASCADE,
    FOREIGN KEY (id_user) REFERENCES Utilisateur(id_user) ON DELETE CASCADE,
    FOREIGN KEY (invite_par) REFERENCES Utilisateur(id_user) ON DELETE SET NULL
);

-- Une seule invitation en attente par e-mail et par groupe (e-mails stockés en minuscules).
CREATE UNIQUE INDEX invitation_en_attente_unique
    ON Invitation (id_grp, email_invit) WHERE statut = 'en_attente';

-- Rôles dans un groupe : 'admin' ou 'membre'. Un groupe peut avoir plusieurs admins.
ALTER TABLE Utilisateur_Groupe
    ADD CONSTRAINT utilisateur_groupe_role_valide CHECK (role IN ('admin', 'membre'));