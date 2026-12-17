"""Ajoute des comptes et des exemples de démonstration à la base configurée.

Toutes les dates sont calculées à partir de la semaine en cours : le planning de
Freddie Mercury montre dès l'ouverture les quatre états du calendrier (planning
type, plage de cette semaine seulement, plage retirée cette semaine et créneau
occupé par un évènement accepté).

Les pochettes d'albums sont des liens vers le CDN d'Apple Music : il faut une
connexion internet pendant la démo pour les afficher. Les photos de Queen et de
Barcelona viennent de backend/demo_photos ; celles des autres groupes sont
téléchargées une fois, au lancement du script (image unie si hors ligne).
"""

import struct
import zlib
from datetime import date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import engine
from backend.horloge import aujourd_hui
from backend.migrations import mettre_a_jour_schema
from backend.models import (
    Disponibilite,
    Equipement,
    Evenement,
    EvenementEquipement,
    EvenementInfo,
    EvenementMorceau,
    Groupe,
    GroupeEquipement,
    GroupeEvenement,
    GroupePhoto,
    Invitation,
    MembreFonction,
    Morceau,
    Participation,
    PieceJointe,
    Repertoire,
    RepertoireMorceau,
    Utilisateur,
    UtilisateurEquipement,
    UtilisateurGroupe,
    Vote,
)
from backend.security import hash_password

DEMO_PASSWORD = "88888888"

FONCTIONS = {
    "Freddie Mercury": ("Chant", "Piano"),
    "Montserrat Caballé": ("Chant",),
    "Brian May": ("Guitare", "Chœurs"),
    "Roger Taylor": ("Batterie", "Chœurs"),
    "John Deacon": ("Basse",),
    "Frah": ("Chant",),
    "Samaha Sam": ("Chant", "Percussions"),
    "Gaspard Augé": ("Clavier", "Lumières"),
    "Xavier de Rosnay": ("Clavier", "Son"),
}
DEMO_USERS = {
    "Freddie Mercury": "freddie.mercury@example.com",
    "Montserrat Caballé": "montserrat.caballe@example.com",
    "Brian May": "brian.may@example.com",
    "Roger Taylor": "roger.taylor@example.com",
    "John Deacon": "john.deacon@example.com",
    "Frah": "frah@example.com",
    "Samaha Sam": "samaha.sam@example.com",
    "Gaspard Augé": "gaspard.auge@example.com",
    "Xavier de Rosnay": "xavier.de.rosnay@example.com",
}
DEMO_GROUPS = ("Queen", "Barcelona", "Shaka Ponk", "Justice")

# --- Images -----------------------------------------------------------------

CDN = "https://is1-ssl.mzstatic.com/image/thumb/"


def _pochette(chemin: str) -> str:
    return f"{CDN}{chemin}/600x600bb.jpg"


POCHETTES = {
    "Sheer Heart Attack": _pochette(
        "Music221/v4/07/7e/e6/077ee613-105d-64e6-e01d-996aa3fe78fb/602527644103.jpg"
    ),
    "A Night at the Opera": _pochette(
        "Music211/v4/dd/86/92/dd86925d-484d-8ee7-3985-ef3264214269/602527644264.jpg"
    ),
    "A Day at the Races": _pochette(
        "Music221/v4/ee/13/b0/ee13b0db-920c-7a94-e5a3-bd3730359fbc/602527644196.jpg"
    ),
    "News of the World": _pochette(
        "Music211/v4/ec/17/d8/ec17d8f4-09bb-282b-6e01-8b03c95bc318/602527717470.jpg"
    ),
    "Jazz": _pochette(
        "Music221/v4/b0/28/a7/b028a7a4-9e6f-62fb-bce2-103a633449a9/602527717678.jpg"
    ),
    "The Game": _pochette(
        "Music221/v4/0e/93/88/0e9388c0-c842-56dc-311c-417e9c07db85/602527717517.jpg"
    ),
    "Hot Space": _pochette(
        "Music211/v4/ce/91/ac/ce91ac8d-99d8-b82b-6431-bef658189b28/602527717579.jpg"
    ),
    "The Works": _pochette(
        "Music221/v4/8f/a9/c8/8fa9c8f9-b178-0d83-f895-0d109144064d/602527717623.jpg"
    ),
    "A Kind of Magic": _pochette(
        "Music221/v4/1a/90/80/1a908067-75e6-55b1-000a-65c10b12e264/602527799711.jpg"
    ),
    "The Miracle": _pochette(
        "Music221/v4/b3/1a/aa/b31aaac4-b3bb-e74e-f669-bdd4c493b464/602527799841.jpg"
    ),
    "Innuendo": _pochette(
        "Music221/v4/5f/bb/d8/5fbbd89f-6c68-11af-1c5d-b10c48dbb8ff/602527800035.jpg"
    ),
    "Greatest Hits": _pochette(
        "Music211/v4/b0/ca/05/b0ca05aa-29c9-4e01-5a16-f6fa06bce05c/602527594347.jpg"
    ),
    "Barcelona": _pochette(
        "Music113/v4/6b/1d/04/6b1d0440-6bc8-dd92-b71c-0706d46f2a60/19UMGIM79001.rgb.jpg"
    ),
    "The Geeks and the Jerkin' Socks": _pochette(
        "Music221/v4/65/5d/1c/655d1c3c-8316-6486-348b-0233daa00db5/cover.jpg"
    ),
    "The White Pixel Ape": _pochette(
        "Music211/v4/97/dd/d4/97ddd4a6-1497-4595-0834-90f09ba17462/cover.jpg"
    ),
    "†": _pochette(
        "Music115/v4/62/e4/01/62e40187-e672-17e5-f31f-9aee262703a3/mzi.bifzeufu.jpg"
    ),
}

# Photo de chaque groupe (téléchargée) et couleur de secours hors ligne.
PHOTOS_GROUPES = {
    "Queen": ("Greatest Hits", (116, 35, 40)),
    "Barcelona": ("Barcelona", (48, 83, 145)),
    "Shaka Ponk": ("The Geeks and the Jerkin' Socks", (211, 92, 40)),
    "Justice": ("†", (45, 45, 55)),
}


def _image_unie(couleur: tuple[int, int, int]) -> bytes:
    def chunk(nom: bytes, contenu: bytes) -> bytes:
        donnees = nom + contenu
        return (
            struct.pack(">I", len(contenu))
            + donnees
            + struct.pack(">I", zlib.crc32(donnees) & 0xFFFFFFFF)
        )

    dimension = 48
    pixels = bytearray()
    for y in range(dimension):
        pixels.append(0)
        for x in range(dimension):
            nuance = 1 if (x // 8 + y // 8) % 2 else 0.72
            pixels.extend(
                (
                    int(couleur[0] * nuance),
                    int(couleur[1] * nuance),
                    int(couleur[2] * nuance),
                    255,
                )
            )
    en_tete = struct.pack(">2I5B", dimension, dimension, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", en_tete)
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )


DOSSIER_PHOTOS = Path(__file__).parent / "demo_photos"
PHOTOS_LOCALES = {
    "Queen": DOSSIER_PHOTOS / "queen.jpg",
    "Barcelona": DOSSIER_PHOTOS / "barcelona.jpg",
}


def _photo_groupe(nom_groupe: str) -> tuple[str, bytes]:
    """Photo du groupe : fichier de backend/demo_photos s'il existe, sinon pochette
    téléchargée, sinon image unie (hors ligne)."""
    locale = PHOTOS_LOCALES.get(nom_groupe)
    if locale is not None and locale.is_file():
        return "image/jpeg", locale.read_bytes()
    album, couleur = PHOTOS_GROUPES[nom_groupe]
    try:
        requete = Request(POCHETTES[album], headers={"User-Agent": "SonicBand-demo"})
        with urlopen(requete, timeout=8) as reponse:
            contenu = reponse.read(5 * 1024 * 1024)
        if contenu.startswith(b"\xff\xd8"):
            return "image/jpeg", contenu
    except OSError:
        pass
    return "image/png", _image_unie(couleur)


# --- Répertoires ------------------------------------------------------------


def _youtube(video: str) -> str:
    return f"https://www.youtube.com/watch?v={video}"


def _recherche_youtube(texte: str) -> str:
    return f"https://www.youtube.com/results?search_query={quote_plus(texte)}"


# Albums de Queen : (album, année, [(titre, auteur, identifiant du clip officiel)]).
# Sans clip officiel, le lien ouvre une recherche YouTube.
ALBUMS_QUEEN = (
    (
        "Sheer Heart Attack",
        1974,
        (
            ("Killer Queen", "Freddie Mercury", "2ZBtPf7FOoM"),
            ("Now I'm Here", "Brian May", None),
            ("Stone Cold Crazy", "Queen", None),
        ),
    ),
    (
        "A Night at the Opera",
        1975,
        (
            ("Bohemian Rhapsody", "Freddie Mercury", "fJ9rUzIMcZQ"),
            ("You're My Best Friend", "John Deacon", None),
            ("'39", "Brian May", None),
            ("Love of My Life", "Freddie Mercury", None),
            ("I'm in Love with My Car", "Roger Taylor", None),
        ),
    ),
    (
        "A Day at the Races",
        1976,
        (
            ("Somebody to Love", "Freddie Mercury", "kijpcUv-b8M"),
            ("Tie Your Mother Down", "Brian May", None),
            ("Good Old-Fashioned Lover Boy", "Freddie Mercury", None),
        ),
    ),
    (
        "News of the World",
        1977,
        (
            ("We Will Rock You", "Brian May", "-tJYN-eG1zk"),
            ("We Are the Champions", "Freddie Mercury", "04854XqcfCY"),
            ("Spread Your Wings", "John Deacon", None),
        ),
    ),
    (
        "Jazz",
        1978,
        (
            ("Don't Stop Me Now", "Freddie Mercury", "HgzGwKwLmgM"),
            ("Bicycle Race", "Freddie Mercury", None),
            ("Fat Bottomed Girls", "Brian May", None),
        ),
    ),
    (
        "The Game",
        1980,
        (
            ("Another One Bites the Dust", "John Deacon", "rY0WxgSXdEE"),
            ("Crazy Little Thing Called Love", "Freddie Mercury", "zO6D_BAuYCI"),
            ("Play the Game", "Freddie Mercury", None),
            ("Save Me", "Brian May", None),
        ),
    ),
    ("Hot Space", 1982, (("Under Pressure", "Queen & David Bowie", "a01QQZyl-_I"),)),
    (
        "The Works",
        1984,
        (
            ("Radio Ga Ga", "Roger Taylor", "azdwsXLmrHE"),
            ("I Want to Break Free", "John Deacon", "f4Mc-NYPHaQ"),
            ("Hammer to Fall", "Brian May", None),
            ("It's a Hard Life", "Freddie Mercury", None),
        ),
    ),
    (
        "A Kind of Magic",
        1986,
        (
            ("A Kind of Magic", "Roger Taylor", "0p_1QSUsbsM"),
            ("Who Wants to Live Forever", "Brian May", "_Jtpf8N5IDE"),
            ("One Vision", "Queen", None),
            ("Princes of the Universe", "Freddie Mercury", None),
            ("Friends Will Be Friends", "Freddie Mercury & John Deacon", None),
        ),
    ),
    (
        "The Miracle",
        1989,
        (
            ("I Want It All", "Queen", "hFDcoX7s6rE"),
            ("Breakthru", "Queen", None),
            ("The Miracle", "Queen", None),
        ),
    ),
    (
        "Innuendo",
        1991,
        (
            ("Innuendo", "Queen", "g2N0TkfrQhY"),
            ("The Show Must Go On", "Queen", "t99KH0TR-J4"),
            ("These Are the Days of Our Lives", "Queen", None),
            ("I'm Going Slightly Mad", "Queen", None),
        ),
    ),
)

SET_LIVE_AID = (
    "Bohemian Rhapsody",
    "Radio Ga Ga",
    "Hammer to Fall",
    "Crazy Little Thing Called Love",
    "We Will Rock You",
    "We Are the Champions",
)

# Durées approximatives. « '39 » n'en a pas, pour montrer le morceau signalé.
DUREES = {
    "Killer Queen": "3:00",
    "Now I'm Here": "4:10",
    "Stone Cold Crazy": "2:12",
    "Bohemian Rhapsody": "5:55",
    "You're My Best Friend": "2:52",
    "Love of My Life": "3:39",
    "I'm in Love with My Car": "3:05",
    "Somebody to Love": "4:56",
    "Tie Your Mother Down": "4:48",
    "Good Old-Fashioned Lover Boy": "2:54",
    "We Will Rock You": "2:02",
    "We Are the Champions": "2:59",
    "Spread Your Wings": "4:34",
    "Don't Stop Me Now": "3:29",
    "Bicycle Race": "3:01",
    "Fat Bottomed Girls": "4:16",
    "Another One Bites the Dust": "3:35",
    "Crazy Little Thing Called Love": "2:42",
    "Play the Game": "3:30",
    "Save Me": "3:48",
    "Under Pressure": "4:04",
    "Radio Ga Ga": "5:48",
    "I Want to Break Free": "3:20",
    "Hammer to Fall": "4:28",
    "It's a Hard Life": "4:08",
    "A Kind of Magic": "4:24",
    "Who Wants to Live Forever": "5:15",
    "One Vision": "5:10",
    "Princes of the Universe": "3:32",
    "Friends Will Be Friends": "4:07",
    "I Want It All": "4:41",
    "Breakthru": "4:08",
    "The Miracle": "5:02",
    "Innuendo": "6:30",
    "The Show Must Go On": "4:35",
    "These Are the Days of Our Lives": "4:15",
    "I'm Going Slightly Mad": "4:22",
    "Barcelona": "5:37",
    "How Can I Go On": "3:51",
    "Guide Me Home": "2:49",
    "The Golden Boy": "6:04",
    "La Japonaise": "4:50",
    "My Name Is Stain": "3:10",
    "I'm Picky": "3:20",
    "Wanna Get Free": "3:40",
    "Genesis": "3:54",
    "D.A.N.C.E.": "4:02",
    "DVNO": "3:56",
    "Phantom": "4:22",
}

# Autres groupes : un répertoire, chaque morceau avec la pochette de son album.
REPERTOIRES_AUTRES = {
    "Barcelona": (
        "Barcelona (1988)",
        "Freddie Mercury & Montserrat Caballé",
        (
            ("Barcelona", "Freddie Mercury & Mike Moran", "Barcelona"),
            ("How Can I Go On", "Freddie Mercury & Mike Moran", "Barcelona"),
            ("Guide Me Home", "Freddie Mercury & Mike Moran", "Barcelona"),
            ("The Golden Boy", "Freddie Mercury & Mike Moran", "Barcelona"),
            ("La Japonaise", "Freddie Mercury & Mike Moran", "Barcelona"),
        ),
    ),
    "Shaka Ponk": (
        "Set principal",
        "Shaka Ponk",
        (
            ("My Name Is Stain", "Shaka Ponk", "The Geeks and the Jerkin' Socks"),
            ("I'm Picky", "Shaka Ponk", "The Geeks and the Jerkin' Socks"),
            ("Wanna Get Free", "Shaka Ponk", "The White Pixel Ape"),
        ),
    ),
    "Justice": (
        "† (2007)",
        "Justice",
        (
            ("Genesis", "Gaspard Augé & Xavier de Rosnay", "†"),
            ("D.A.N.C.E.", "Gaspard Augé & Xavier de Rosnay", "†"),
            ("DVNO", "Gaspard Augé & Xavier de Rosnay", "†"),
            ("Phantom", "Gaspard Augé & Xavier de Rosnay", "†"),
        ),
    ),
}

# Notes de répétition jointes à quelques morceaux (texte écrit pour la démo).
NOTES = {
    "Queen:Bohemian Rhapsody": (
        "structure-bohemian-rhapsody.txt",
        "Bohemian Rhapsody - notes de répétition\n\n"
        "1. Intro a cappella (voix superposées)\n"
        "2. Ballade piano\n"
        "3. Solo de guitare\n"
        "4. Passage opéra : caler les choeurs au clic\n"
        "5. Partie rock : départ batterie sur le temps\n"
        "6. Outro piano, gong final\n\n"
        "À travailler : les transitions 3 -> 4 et 4 -> 5.\n",
    ),
    "Queen:Radio Ga Ga": (
        "setlist-live-aid.txt",
        "Set Live Aid (environ 21 minutes)\n\n"
        + "\n".join(f"{i}. {titre}" for i, titre in enumerate(SET_LIVE_AID, 1))
        + "\n\nRadio Ga Ga : faire taper le public dans les mains au refrain.\n",
    ),
    "Queen:We Will Rock You": (
        "rythme-we-will-rock-you.txt",
        "We Will Rock You : motif « boum boum clap » en boucle, sans batterie.\n"
        "Le solo de guitare enchaîne directement sur We Are the Champions.\n",
    ),
    "Barcelona:Barcelona": (
        "notes-orchestre.txt",
        "Barcelona : prévoir la piste orchestre en retour.\n"
        "Duo : Montserrat prend le premier couplet, Freddie répond.\n",
    ),
    "Justice:D.A.N.C.E.": (
        "conduite-live.txt",
        "D.A.N.C.E. : enchaîner depuis Genesis, croix lumineuse allumée au drop.\n",
    ),
}

# --- Planning ----------------------------------------------------------------
# Jours : 0 = lundi … 6 = dimanche. « 00:00 »–« 23:59 » = toute la journée.
# hebdo : planning type, qui commence 4 semaines avant la semaine en cours.
# ponctuelle : (décalage en jours depuis le lundi de la semaine en cours, début, fin).
# retiree : (indice de la plage hebdo, semaine : 0 = celle-ci, 1 = la suivante).
PLANNINGS = {
    "Freddie Mercury": {
        "hebdo": (
            (0, "18:00", "22:00"),
            (2, "18:00", "22:00"),
            (4, "18:00", "23:00"),
            (5, "10:00", "16:00"),
        ),
        "ponctuelle": (
            (3, "14:00", "18:00"),
            (6, "00:00", "23:59"),
            (8, "20:00", "23:00"),
            (10, "14:00", "18:00"),
        ),
        "retiree": ((1, 0), (0, 1)),
    },
    "Brian May": {
        "hebdo": (
            (0, "19:00", "23:00"),
            (2, "17:00", "22:00"),
            (4, "18:00", "23:00"),
            (6, "14:00", "20:00"),
        ),
        "ponctuelle": ((3, "15:00", "19:00"), (9, "18:00", "22:00")),
        "retiree": ((3, 0),),
    },
    "Roger Taylor": {
        "hebdo": (
            (0, "18:00", "21:30"),
            (1, "19:00", "23:00"),
            (4, "19:00", "23:00"),
            (5, "09:00", "13:00"),
        ),
        "ponctuelle": ((2, "20:00", "23:00"), (3, "16:00", "20:00")),
        "retiree": ((1, 1),),
    },
    "John Deacon": {
        "hebdo": ((0, "18:30", "22:00"), (2, "19:00", "22:00"), (5, "10:00", "18:00")),
        "ponctuelle": ((4, "20:00", "23:00"), (6, "10:00", "12:00")),
        "retiree": ((2, 1),),
    },
    "Montserrat Caballé": {
        "hebdo": ((1, "10:00", "13:00"), (3, "18:00", "22:00"), (5, "13:00", "18:00")),
        "ponctuelle": ((6, "15:00", "19:00"), (7, "00:00", "23:59")),
        "retiree": (),
    },
    "Frah": {
        "hebdo": ((1, "18:00", "22:00"), (3, "18:00", "22:00")),
        "ponctuelle": ((5, "14:00", "19:00"),),
        "retiree": ((1, 0),),
    },
    "Samaha Sam": {
        "hebdo": ((1, "19:00", "23:00"), (3, "17:00", "21:00")),
        "ponctuelle": ((6, "00:00", "23:59"),),
        "retiree": (),
    },
    "Gaspard Augé": {
        "hebdo": ((0, "20:00", "23:59"), (4, "14:00", "20:00")),
        "ponctuelle": ((2, "10:00", "14:00"),),
        "retiree": ((0, 0),),
    },
    "Xavier de Rosnay": {
        "hebdo": ((0, "21:00", "23:59"), (4, "15:00", "19:00"), (6, "12:00", "18:00")),
        "ponctuelle": ((3, "19:00", "23:00"),),
        "retiree": (),
    },
}

# --- Évènements ---------------------------------------------------------------
# (groupe, type, titre, jour depuis le lundi, début, fin, lieu, adresse,
#  réponses {membre: "present" | "peut_etre" | "absent"}, setlist)
TOUS_QUEEN = ("Freddie Mercury", "Brian May", "Roger Taylor", "John Deacon")
EVENEMENTS = (
    (
        "Queen",
        "concert",
        "Concert à l'Olympia",
        -10,
        "20:30",
        "23:00",
        "L'Olympia",
        "28 boulevard des Capucines, 75009 Paris",
        {nom: "present" for nom in TOUS_QUEEN},
        SET_LIVE_AID,
    ),
    (
        "Queen",
        "repetition",
        "Répétition du set Live Aid",
        4,
        "19:00",
        "22:00",
        "Studio La Fabrique",
        "12 rue de la Musique, 75011 Paris",
        {
            "Freddie Mercury": "present",
            "Brian May": "present",
            "John Deacon": "present",
            "Roger Taylor": "absent",
        },
        SET_LIVE_AID,
    ),
    (
        "Queen",
        "repetition",
        "Répétition acoustique",
        9,
        "18:30",
        "21:30",
        "Studio La Fabrique",
        "12 rue de la Musique, 75011 Paris",
        {"Freddie Mercury": "present", "Brian May": "present"},
        (
            "Love of My Life",
            "'39",
            "Crazy Little Thing Called Love",
            "Who Wants to Live Forever",
        ),
    ),
    (
        "Queen",
        "autre",
        "Séance photo pochette",
        12,
        "14:00",
        "17:00",
        "Studio photo Lumière",
        "5 passage du Désir, 75010 Paris",
        {"Brian May": "present", "Roger Taylor": "peut_etre"},
        (),
    ),
    (
        "Queen",
        "concert",
        "Concert au Zénith de Paris",
        19,
        "20:30",
        "23:00",
        "Zénith de Paris",
        "211 avenue Jean Jaurès, 75019 Paris",
        {**{nom: "present" for nom in TOUS_QUEEN}, "John Deacon": "peut_etre"},
        SET_LIVE_AID + ("Don't Stop Me Now", "The Show Must Go On"),
    ),
    (
        "Barcelona",
        "repetition",
        "Répétition avec l'orchestre",
        5,
        "13:00",
        "16:00",
        "Conservatoire, salle Debussy",
        "14 rue de Madrid, 75008 Paris",
        {"Freddie Mercury": "present", "Montserrat Caballé": "present"},
        ("Barcelona", "Guide Me Home", "How Can I Go On"),
    ),
    (
        "Barcelona",
        "concert",
        "Concert au Théâtre du Châtelet",
        24,
        "20:00",
        "22:30",
        "Théâtre du Châtelet",
        "1 place du Châtelet, 75001 Paris",
        {"Freddie Mercury": "present"},
        ("Barcelona", "La Japonaise", "The Golden Boy", "How Can I Go On"),
    ),
    (
        "Shaka Ponk",
        "repetition",
        "Répétition",
        3,
        "18:00",
        "21:00",
        "Studio Shaka",
        "8 rue Oberkampf, 75011 Paris",
        {"Frah": "present", "Samaha Sam": "present"},
        ("My Name Is Stain", "I'm Picky", "Wanna Get Free"),
    ),
    (
        "Shaka Ponk",
        "concert",
        "Concert au Bataclan",
        16,
        "20:00",
        "23:00",
        "Le Bataclan",
        "50 boulevard Voltaire, 75011 Paris",
        {"Frah": "present"},
        ("I'm Picky", "My Name Is Stain", "Wanna Get Free"),
    ),
    (
        "Justice",
        "repetition",
        "Calage lumières",
        1,
        "15:00",
        "19:00",
        "Studio Ed Banger",
        "3 rue du Faubourg, 75010 Paris",
        {"Gaspard Augé": "present", "Xavier de Rosnay": "present"},
        ("Genesis", "D.A.N.C.E."),
    ),
    (
        "Justice",
        "concert",
        "Concert au Zénith de Lille",
        11,
        "20:00",
        "22:30",
        "Zénith de Lille",
        "1 boulevard des Cités Unies, 59777 Lille",
        {"Gaspard Augé": "present", "Xavier de Rosnay": "absent"},
        ("Genesis", "D.A.N.C.E.", "DVNO", "Phantom"),
    ),
)

# Commentaires joints aux réponses : (titre de l'évènement, membre) -> texte.
COMMENTAIRES = {
    ("Répétition du set Live Aid", "Roger Taylor"): "En studio toute la soirée.",
    ("Séance photo pochette", "Roger Taylor"): "J'arrive peut-être vers 15 h.",
    ("Concert au Zénith de Paris", "John Deacon"): "Je confirme la semaine prochaine.",
}

# Suivi des concerts, et durée visée de la setlist en minutes.
ETATS = {
    "Concert à l'Olympia": "assure",
    "Concert au Zénith de Paris": "en_preparation",
    "Concert au Théâtre du Châtelet": "salle_reservee",
    "Concert au Bataclan": "planifie",
    "Concert au Zénith de Lille": "salle_non_reservee",
}
DUREES_VISEES = {"Concert au Zénith de Paris": 30, "Concert à l'Olympia": 25}

# Évènement récurrent : une répétition de Queen chaque semaine, quatre fois.
REPETITION_HEBDO = (
    "Répétition du jeudi",
    10,
    "19:00",
    "21:30",
    "Studio La Fabrique",
    4,
)

# --- Matériel -------------------------------------------------------------------
# Comme dans l'application, chaque équipement appartient soit à un groupe, soit à un
# musicien. La page Matériel d'un groupe montre les deux : le matériel du groupe et
# celui que ses membres apportent.
EQUIPEMENTS_GROUPES = {
    "Queen": (
        ("Sono façade", "Sonorisation"),
        ("Console de mixage 32 pistes", "Sonorisation"),
        ("Retours de scène", "Sonorisation"),
        ("Piano à queue du studio", "Claviers"),
        ("Gong", "Percussions"),
    ),
    "Barcelona": (
        ("Piano à queue", "Claviers"),
        ("Pupitres pour l'orchestre", "Accessoires"),
        ("Micros d'ambiance", "Sonorisation"),
    ),
    "Shaka Ponk": (
        ("Écran géant et projecteur", "Vidéo"),
        ("Batterie de scène", "Percussions"),
        ("Retours de scène", "Sonorisation"),
    ),
    "Justice": (
        ("Croix lumineuse", "Lumières"),
        ("Mur d'amplis Marshall", "Sonorisation"),
        ("Console de mixage", "Sonorisation"),
    ),
}

EQUIPEMENTS_PERSONNELS = {
    "Freddie Mercury": (
        "Micro Shure SM58",
        "Pied de micro coupé",
        "Piano numérique de voyage",
    ),
    "Brian May": ("Guitare Red Special", "Ampli Vox AC30", "Pédale Treble Booster"),
    "Roger Taylor": ("Cymbales Zildjian", "Caisse claire Ludwig", "Baguettes"),
    "John Deacon": ("Basse Fender Precision", "Ampli basse"),
    "Montserrat Caballé": ("Partitions annotées", "Micro de chant"),
    "Frah": ("Micro sans fil", "Ears monitors"),
    "Samaha Sam": ("Micro sans fil", "Pédale d'effets voix"),
    "Gaspard Augé": ("Synthétiseur Korg MS-20", "Boîte à rythmes"),
    "Xavier de Rosnay": ("Ordinateur portable avec Ableton Live", "Contrôleur MIDI"),
}

# Matériel du groupe demandé pour chaque évènement.
EQUIPEMENT_EVENEMENT = {
    "Queen": ("Sono façade", "Retours de scène", "Gong"),
    "Barcelona": ("Piano à queue", "Pupitres pour l'orchestre"),
    "Shaka Ponk": ("Écran géant et projecteur", "Retours de scène"),
    "Justice": ("Croix lumineuse", "Mur d'amplis Marshall"),
}

# Qui apporte quoi, et ce qui est déjà chargé : (évènement, matériel, membre, chargé).
CHECKLIST = (
    ("Concert au Zénith de Paris", "Sono façade", "Roger Taylor", True),
    ("Concert au Zénith de Paris", "Retours de scène", "John Deacon", False),
    ("Répétition du set Live Aid", "Sono façade", "Brian May", False),
    ("Concert au Bataclan", "Écran géant et projecteur", "Frah", True),
)

# (membre, groupe:titre, note sur 5)
VOTES = (
    ("Freddie Mercury", "Queen:Bohemian Rhapsody", 5),
    ("Brian May", "Queen:Bohemian Rhapsody", 5),
    ("Roger Taylor", "Queen:Bohemian Rhapsody", 4),
    ("John Deacon", "Queen:Bohemian Rhapsody", 5),
    ("Freddie Mercury", "Queen:Don't Stop Me Now", 5),
    ("Brian May", "Queen:Don't Stop Me Now", 4),
    ("Roger Taylor", "Queen:Radio Ga Ga", 5),
    ("John Deacon", "Queen:Another One Bites the Dust", 5),
    ("Brian May", "Queen:We Will Rock You", 5),
    ("Freddie Mercury", "Queen:Somebody to Love", 5),
    ("Roger Taylor", "Queen:Under Pressure", 4),
    ("Montserrat Caballé", "Barcelona:Barcelona", 5),
    ("Frah", "Shaka Ponk:I'm Picky", 4),
    ("Gaspard Augé", "Justice:D.A.N.C.E.", 5),
)


def _heure(texte: str) -> time:
    heures, minutes = map(int, texte.split(":"))
    return time(heures, minutes)


def _secondes(texte: str) -> int:
    minutes, secondes = map(int, texte.split(":"))
    return minutes * 60 + secondes


def _ajouter_repetition_hebdo(db: Session, groupe: Groupe, lundi: date) -> None:
    titre, jour, debut, fin, lieu, nb = REPETITION_HEBDO
    dates = [
        Evenement(
            titre_event=titre,
            type="repetition",
            date_event=lundi + timedelta(days=jour, weeks=semaine),
            heure_debut_event=_heure(debut),
            heure_fin_event=_heure(fin),
            lieu_event=lieu,
        )
        for semaine in range(nb)
    ]
    db.add_all(dates)
    db.flush()
    for evenement in dates:
        evenement.id_serie = dates[0].id_event
        db.add(GroupeEvenement(id_grp=groupe.id_grp, id_event=evenement.id_event))


def _ajouter_disponibilites(db: Session, utilisateur: Utilisateur, lundi: date) -> None:
    planning = PLANNINGS[utilisateur.nom_user]
    debut_planning_type = lundi - timedelta(weeks=4)
    hebdos = [
        Disponibilite(
            id_user=utilisateur.id_user,
            date_dispo=debut_planning_type + timedelta(days=jour),
            heure_debut_dispo=_heure(debut),
            heure_fin_dispo=_heure(fin),
            statut="hebdo",
        )
        for jour, debut, fin in planning["hebdo"]
    ]
    db.add_all(hebdos)
    db.add_all(
        Disponibilite(
            id_user=utilisateur.id_user,
            date_dispo=lundi + timedelta(days=decalage),
            heure_debut_dispo=_heure(debut),
            heure_fin_dispo=_heure(fin),
            statut="ponctuelle",
        )
        for decalage, debut, fin in planning["ponctuelle"]
    )
    db.flush()
    for indice, semaine in planning["retiree"]:
        plage = hebdos[indice]
        db.add(
            Disponibilite(
                id_user=utilisateur.id_user,
                date_dispo=lundi
                + timedelta(weeks=semaine, days=plage.date_dispo.weekday()),
                heure_debut_dispo=plage.heure_debut_dispo,
                heure_fin_dispo=plage.heure_fin_dispo,
                statut="retiree",
                id_dispo_type=plage.id_dispo,
            )
        )


def _ajouter_morceau(
    db: Session,
    repertoire: Repertoire,
    position: int,
    titre: str,
    auteur: str,
    url_img: str,
    lien: str,
) -> Morceau:
    morceau = Morceau(
        titre_song=titre,
        compositeur=auteur,
        url_img=url_img,
        lien_youtube=lien,
        duree_song=_secondes(DUREES[titre]) if titre in DUREES else None,
    )
    db.add(morceau)
    db.flush()
    db.add(
        RepertoireMorceau(
            id_rep=repertoire.id_rep, id_song=morceau.id_song, position=position
        )
    )
    return morceau


def _ajouter_repertoires(db: Session, groupes: dict[str, Groupe]) -> dict[str, Morceau]:
    morceaux: dict[str, Morceau] = {}

    # Queen : le set du concert en premier (répertoire ouvert par défaut), puis un
    # répertoire par album. Le set réutilise les morceaux des albums.
    set_concert = Repertoire(nom_rep="Set Live Aid", id_grp=groupes["Queen"].id_grp)
    db.add(set_concert)
    db.flush()
    for album, annee, titres in ALBUMS_QUEEN:
        repertoire = Repertoire(
            nom_rep=f"{album} ({annee})", id_grp=groupes["Queen"].id_grp
        )
        db.add(repertoire)
        db.flush()
        for position, (titre, auteur, video) in enumerate(titres, start=1):
            lien = _youtube(video) if video else _recherche_youtube(f"Queen {titre}")
            morceaux[f"Queen:{titre}"] = _ajouter_morceau(
                db, repertoire, position, titre, auteur, POCHETTES[album], lien
            )
    for position, titre in enumerate(SET_LIVE_AID, start=1):
        db.add(
            RepertoireMorceau(
                id_rep=set_concert.id_rep,
                id_song=morceaux[f"Queen:{titre}"].id_song,
                position=position,
            )
        )

    for nom_groupe, (nom_rep, artiste, titres) in REPERTOIRES_AUTRES.items():
        repertoire = Repertoire(nom_rep=nom_rep, id_grp=groupes[nom_groupe].id_grp)
        db.add(repertoire)
        db.flush()
        for position, (titre, auteur, album) in enumerate(titres, start=1):
            morceaux[f"{nom_groupe}:{titre}"] = _ajouter_morceau(
                db,
                repertoire,
                position,
                titre,
                auteur,
                POCHETTES[album],
                _recherche_youtube(f"{artiste} {titre}"),
            )

    for cle, (nom_fichier, texte) in NOTES.items():
        contenu = texte.encode("utf-8")
        db.add(
            PieceJointe(
                id_song=morceaux[cle].id_song,
                nom_fichier=nom_fichier,
                type_mime="text/plain",
                taille=len(contenu),
                contenu=contenu,
            )
        )
    return morceaux


def seed_demo_data() -> bool:
    mettre_a_jour_schema(engine)
    jour = aujourd_hui()
    lundi = jour - timedelta(days=jour.weekday())

    with Session(engine) as db:
        emails = list(DEMO_USERS.values())
        users_existants = list(
            db.scalars(select(Utilisateur).where(Utilisateur.email_user.in_(emails)))
        )
        if users_existants:
            if len(users_existants) == len(DEMO_USERS):
                return False
            raise RuntimeError(
                "Certains comptes de démonstration existent déjà. "
                "Aucune donnée n'a été ajoutée."
            )

        groupes_existants = list(
            db.scalars(select(Groupe).where(Groupe.nom_grp.in_(DEMO_GROUPS)))
        )
        if groupes_existants:
            raise RuntimeError(
                "Un ou plusieurs groupes Queen, Barcelona, Shaka Ponk ou Justice "
                "existent déjà. Aucune donnée n'a été ajoutée."
            )

        utilisateurs = {
            nom: Utilisateur(
                nom_user=nom,
                email_user=email,
                mdp_hash=hash_password(DEMO_PASSWORD),
            )
            for nom, email in DEMO_USERS.items()
        }
        db.add_all(utilisateurs.values())
        db.flush()

        groupes = {
            nom: Groupe(nom_grp=nom, description_grp=description)
            for nom, description in {
                "Queen": "Freddie, Brian, Roger et John : répétitions, concerts et "
                "tout le répertoire de 1974 à 1991.",
                "Barcelona": "Projet commun de Freddie Mercury et Montserrat Caballé, "
                "avec orchestre.",
                "Shaka Ponk": "Rock électro et singes numériques : répétitions et concerts.",
                "Justice": "Duo électro : calages lumières et concerts.",
            }.items()
        }
        db.add_all(groupes.values())
        db.flush()
        # La photo est mise en cache un an par le navigateur, selon son adresse :
        # une version nouvelle à chaque lancement évite d'afficher une ancienne photo.
        version = int(datetime.now().timestamp() * 1000)
        for nom, groupe in groupes.items():
            type_mime, contenu = _photo_groupe(nom)
            groupe.url_photo = f"/api/groupes/{groupe.id_grp}/photo?v={version}"
            db.add(
                GroupePhoto(id_grp=groupe.id_grp, type_mime=type_mime, contenu=contenu)
            )

        membres = {
            "Queen": (
                ("Freddie Mercury", "admin"),
                ("Brian May", "membre"),
                ("Roger Taylor", "membre"),
                ("John Deacon", "membre"),
            ),
            "Barcelona": (
                ("Freddie Mercury", "admin"),
                ("Montserrat Caballé", "membre"),
            ),
            "Shaka Ponk": (
                ("Frah", "admin"),
                ("Samaha Sam", "membre"),
            ),
            "Justice": (
                ("Gaspard Augé", "admin"),
                ("Xavier de Rosnay", "membre"),
            ),
        }
        for nom_groupe, membres_groupe in membres.items():
            for nom_user, role in membres_groupe:
                db.add(
                    UtilisateurGroupe(
                        id_user=utilisateurs[nom_user].id_user,
                        id_grp=groupes[nom_groupe].id_grp,
                        role=role,
                    )
                )
                db.flush()
                db.add_all(
                    MembreFonction(
                        id_user=utilisateurs[nom_user].id_user,
                        id_grp=groupes[nom_groupe].id_grp,
                        nom_fonction=nom,
                    )
                    for nom in FONCTIONS[nom_user]
                )

        for utilisateur in utilisateurs.values():
            _ajouter_disponibilites(db, utilisateur, lundi)

        # Matériel des groupes, indexé par groupe puis par nom (pour les évènements).
        equipements: dict[str, dict[str, Equipement]] = {}
        for nom_groupe, liste in EQUIPEMENTS_GROUPES.items():
            equipements[nom_groupe] = {}
            for nom, categorie in liste:
                equipement = Equipement(nom_equipement=nom, cat_equipement=categorie)
                db.add(equipement)
                db.flush()
                equipements[nom_groupe][nom] = equipement
                db.add(
                    GroupeEquipement(
                        id_grp=groupes[nom_groupe].id_grp,
                        id_equipement=equipement.id_equipement,
                    )
                )
        # Matériel personnel : à chaque musicien ses propres lignes.
        for nom_user, noms in EQUIPEMENTS_PERSONNELS.items():
            for nom in noms:
                equipement = Equipement(nom_equipement=nom)
                db.add(equipement)
                db.flush()
                db.add(
                    UtilisateurEquipement(
                        id_user=utilisateurs[nom_user].id_user,
                        id_equipement=equipement.id_equipement,
                    )
                )

        morceaux = _ajouter_repertoires(db, groupes)
        _ajouter_repetition_hebdo(db, groupes["Queen"], lundi)
        checklist = {(e, m): (qui, charge) for e, m, qui, charge in CHECKLIST}

        for (
            nom_groupe,
            type_event,
            titre,
            jour,
            debut,
            fin,
            lieu,
            adresse,
            reponses,
            setlist,
        ) in EVENEMENTS:
            date_event = lundi + timedelta(days=jour)
            heure_debut = _heure(debut)
            evenement = Evenement(
                titre_event=titre,
                type=type_event,
                date_event=date_event,
                heure_debut_event=heure_debut,
                heure_fin_event=_heure(fin),
                heure_arrivee=(
                    datetime.combine(date_event, heure_debut)
                    - timedelta(minutes=90 if type_event == "concert" else 15)
                ).time(),
                lieu_event=lieu,
                etat_event=ETATS.get(titre),
                duree_visee=DUREES_VISEES.get(titre),
            )
            db.add(evenement)
            db.flush()
            db.add(
                GroupeEvenement(
                    id_grp=groupes[nom_groupe].id_grp, id_event=evenement.id_event
                )
            )
            a_apporter = (
                "Instrument, câbles, bouchons d'oreilles et tenue de scène."
                if type_event == "concert"
                else "Instrument, câbles et bouteille d'eau."
            )
            db.add_all(
                [
                    EvenementInfo(
                        id_event=evenement.id_event,
                        titre_info="Adresse",
                        description_info=adresse,
                    ),
                    EvenementInfo(
                        id_event=evenement.id_event,
                        titre_info="À apporter",
                        description_info=a_apporter,
                    ),
                ]
            )
            for nom in EQUIPEMENT_EVENEMENT[nom_groupe]:
                porteur, charge = checklist.get((titre, nom), (None, False))
                db.add(
                    EvenementEquipement(
                        id_event=evenement.id_event,
                        id_equipement=equipements[nom_groupe][nom].id_equipement,
                        apporte_par=porteur and utilisateurs[porteur].id_user,
                        charge=charge,
                    )
                )
            for position, titre_morceau in enumerate(setlist, start=1):
                db.add(
                    EvenementMorceau(
                        id_event=evenement.id_event,
                        id_song=morceaux[f"{nom_groupe}:{titre_morceau}"].id_song,
                        position=position,
                    )
                )
            for nom_user, reponse in reponses.items():
                db.add(
                    Participation(
                        id_user=utilisateurs[nom_user].id_user,
                        id_event=evenement.id_event,
                        reponse=reponse,
                        commentaire=COMMENTAIRES.get((titre, nom_user)),
                    )
                )

        db.add(
            Invitation(
                id_grp=groupes["Queen"].id_grp,
                email_invit=DEMO_USERS["Montserrat Caballé"],
                id_user=utilisateurs["Montserrat Caballé"].id_user,
                invite_par=utilisateurs["Freddie Mercury"].id_user,
                statut="en_attente",
            )
        )
        db.add_all(
            Vote(
                id_user=utilisateurs[nom_user].id_user,
                id_song=morceaux[cle].id_song,
                note=note,
            )
            for nom_user, cle, note in VOTES
        )
        db.commit()
        return True


def main() -> None:
    if seed_demo_data():
        print("Données de démonstration ajoutées.")
        print(f"Mot de passe commun des comptes démo : {DEMO_PASSWORD}")
        for nom, email in DEMO_USERS.items():
            print(f"  {nom} : {email}")
    else:
        print("Les comptes de démonstration existent déjà ; aucune modification.")


if __name__ == "__main__":
    main()
