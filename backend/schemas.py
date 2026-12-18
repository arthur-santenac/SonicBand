from datetime import date, datetime, time, timedelta
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


def _longueur_bcrypt(v: str) -> str:
    if len(v.encode("utf-8")) > 72:
        raise ValueError("Le mot de passe ne doit pas dépasser 72 octets.")
    return v


MotDePasse = Annotated[str, Field(min_length=8), AfterValidator(_longueur_bcrypt)]
Code = Annotated[str, Field(pattern=r"^[0-9]{6}$")]
# Une date extrême ferait échouer les calculs (« lendemain » du 31/12/9999).
DateSaisie = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2100, 12, 31))]


class NomIn(BaseModel):
    """Nom affiché aux autres membres."""

    nom: str = Field(min_length=1, max_length=255)

    @field_validator("nom")
    @classmethod
    def nom_non_vide(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le nom ne peut pas être vide.")
        return v


class RegisterIn(NomIn):
    email: EmailStr
    mot_de_passe: MotDePasse


class InscriptionOut(BaseModel):
    """Demande d'inscription enregistrée : un code a été envoyé à cette adresse.

    `jeton_demande` est à renvoyer avec le code : lui seul prouve qu'on est l'auteur
    de la demande.
    """

    email: str
    jeton_demande: str


class EmailIn(BaseModel):
    email: EmailStr


class InscriptionJetonIn(EmailIn):
    # Absent ou faux : même refus qu'un mauvais code, pas d'erreur de validation.
    jeton_demande: str = Field(default="", max_length=100)


class InscriptionCodeIn(InscriptionJetonIn):
    code: Code


class LoginIn(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(min_length=1)


class ChangementMotDePasseIn(BaseModel):
    actuel: str = Field(min_length=1)
    nouveau: MotDePasse


class SuppressionCompteIn(BaseModel):
    """Preuve que c'est bien le titulaire : son mot de passe, ou Google sans mot de passe."""

    mot_de_passe: str | None = Field(default=None, min_length=1)
    credential: str | None = Field(default=None, min_length=1, max_length=5000)


class OubliIn(BaseModel):
    email: EmailStr


class ReinitialisationIn(BaseModel):
    email: EmailStr
    code: Code
    mot_de_passe: MotDePasse


class UtilisateurOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_user: int
    nom_user: str
    email_user: str
    date_crea_user: datetime | None = None


class CompteOut(UtilisateurOut):
    """Son propre compte : contient des réglages que les autres ne voient pas."""

    double_auth: bool
    google_lie: bool
    a_mot_de_passe: bool
    rappels_email: bool
    calendrier_lie: bool
    email_verifie: bool
    plateforme_musique: str | None = None


Plateforme = Literal["youtube", "spotify", "apple"]


class PlateformeIn(BaseModel):
    """Plateforme d'écoute préférée ; null pour revenir à YouTube."""

    plateforme: Plateforme | None


class LienCalendrierOut(BaseModel):
    """Adresse relative : le serveur ne connaît pas toujours son adresse publique."""

    chemin: str


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    utilisateur: CompteOut


class CodeRequisOut(BaseModel):
    """Le mot de passe est bon, mais le compte demande aussi un code."""

    jeton_code: str


class JetonCodeIn(BaseModel):
    jeton_code: str


class ConnexionCodeIn(JetonCodeIn):
    code: Code


class GoogleIn(BaseModel):
    """Jeton signé remis par le bouton Google."""

    credential: str = Field(min_length=1, max_length=5000)


class GoogleLierIn(GoogleIn):
    mot_de_passe: str = Field(min_length=1)


class RappelsIn(BaseModel):
    rappels_email: bool
    code: Code | None = None  # demandé pour activer


class OptionsOut(BaseModel):
    """Fonctions facultatives configurées sur ce serveur."""

    courriel: bool
    google_client_id: str | None


class CodeIn(BaseModel):
    code: Code


class DoubleAuthIn(CodeIn):
    active: bool


class GroupeIn(BaseModel):
    nom: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("nom")
    @classmethod
    def nom_non_vide(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le nom du groupe est obligatoire.")
        return v

    @field_validator("description")
    @classmethod
    def description_nettoyee(cls, v: str | None) -> str | None:
        return (v or "").strip() or None


class GroupeOut(BaseModel):
    id_grp: int
    code_grp: str
    nom_grp: str
    description_grp: str | None = None
    url_photo: str | None = None
    date_crea_grp: datetime | None = None
    nb_membres: int
    mon_role: str
    prochain_evenement: "ProchainEvenementOut | None" = None


class RoleIn(BaseModel):
    """Nouveau rôle d'un musicien dans le groupe."""

    role: Literal["admin", "membre"]


class MembreOut(BaseModel):
    id_user: int
    nom_user: str
    email_user: str
    role: str
    date_rejoint: datetime | None = None
    fonctions: list[str] = []


class FonctionsIn(BaseModel):
    """Rôles de musicien : suggestions ou texte libre."""

    fonctions: list[str] = Field(max_length=10)

    @field_validator("fonctions")
    @classmethod
    def fonctions_nettoyees(cls, value: list[str]) -> list[str]:
        par_nom: dict[str, str] = {}
        for nom in (v.strip() for v in value):
            if not 1 <= len(nom) <= 50:
                raise ValueError("Un rôle fait entre 1 et 50 caractères.")
            par_nom.setdefault(nom.lower(), nom)
        return list(par_nom.values())


class FonctionsOut(BaseModel):
    fonctions: list[str]


class InvitationEnvoyeeOut(BaseModel):
    """Invitation en attente, vue depuis le groupe (« Invitation envoyée »)."""

    id_invit: int
    email_invit: str
    nom_user: str | None = None
    date_invit: datetime | None = None


class MembresGroupeOut(BaseModel):
    membres: list[MembreOut]
    invitations: list[InvitationEnvoyeeOut]


class InvitationIn(BaseModel):
    email: EmailStr


class InvitationRecueOut(BaseModel):
    """Invitation affichée dans la boîte de réception de l'utilisateur invité."""

    id_invit: int
    id_grp: int
    code_grp: str
    nom_grp: str
    url_photo: str | None = None
    invite_par: str | None = None
    date_invit: datetime | None = None


class RepertoireIn(BaseModel):
    nom_rep: str = Field(min_length=1, max_length=255)

    @field_validator("nom_rep")
    @classmethod
    def nom_repertoire_non_vide(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Le nom du répertoire est obligatoire.")
        return value


def _hote_valide(url: str, hotes: tuple[str, ...]) -> bool:
    """Lien https vers l'un de ces sites (« evil.com/open.spotify.com » est refusé)."""
    try:
        decoupe = urlsplit(url)
    except ValueError:
        return False
    return decoupe.scheme == "https" and (decoupe.hostname or "") in hotes


DureeMorceau = Annotated[int, Field(ge=1, le=99 * 60 + 59, description="En secondes")]


class MorceauIn(BaseModel):
    titre_song: str = Field(min_length=1, max_length=255)
    compositeur: str | None = Field(default=None, max_length=255)
    lien_youtube: str | None = Field(default=None, max_length=255)
    lien_spotify: str | None = Field(default=None, max_length=255)
    lien_apple: str | None = Field(default=None, max_length=255)
    url_img: str | None = Field(default=None, max_length=255)
    duree: DureeMorceau | None = None

    @field_validator("titre_song")
    @classmethod
    def titre_non_vide(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Le titre du morceau est obligatoire.")
        return value

    @field_validator(
        "compositeur", "lien_youtube", "lien_spotify", "lien_apple", "url_img"
    )
    @classmethod
    def optional_values_trimmed(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @field_validator("lien_youtube", "url_img")
    @classmethod
    def lien_web(cls, value: str | None) -> str | None:
        """Refuse « javascript: », qui s'exécuterait au clic d'un autre membre."""
        if value and not value.lower().startswith(("https://", "http://")):
            raise ValueError("Le lien doit commencer par https://.")
        return value

    @field_validator("lien_spotify")
    @classmethod
    def lien_spotify_valide(cls, value: str | None) -> str | None:
        if value and not _hote_valide(value, ("open.spotify.com", "spotify.link")):
            raise ValueError("Ce n'est pas un lien Spotify.")
        return value

    @field_validator("lien_apple")
    @classmethod
    def lien_apple_valide(cls, value: str | None) -> str | None:
        if value and not _hote_valide(value, ("music.apple.com",)):
            raise ValueError("Ce n'est pas un lien Apple Music.")
        return value


class MorceauUpdate(MorceauIn):
    """Seuls les champs envoyés sont modifiés ; null efface un champ facultatif."""

    titre_song: str = Field(default="", min_length=1, max_length=255)


class EquipementIn(BaseModel):
    nom_equipement: str = Field(min_length=1, max_length=255)

    @field_validator("nom_equipement")
    @classmethod
    def nom_non_vide(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Le nom de l'équipement est obligatoire.")
        return value


class EquipementOut(BaseModel):
    id_equipement: int
    nom_equipement: str
    proprietaire: str | None = None
    est_equipement_groupe: bool = False
    # Musiciens à qui appartient un équipement personnel (liste du groupe).
    ids_proprietaires: list[int] = []


class PieceJointeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_pj: int
    nom_fichier: str
    type_mime: str
    taille: int
    date_ajout: datetime | None = None


class MorceauOut(BaseModel):
    id_song: int
    titre_song: str
    compositeur: str | None = None
    lien_youtube: str | None = None
    lien_spotify: str | None = None
    lien_apple: str | None = None
    url_img: str | None = None
    duree: int | None = None
    position: int | None = None
    pieces_jointes: list[PieceJointeOut] = []


class DateTableauOut(BaseModel):
    """Évènement à venir, dans le tableau de bord de l'accueil."""

    id_grp: int
    code_grp: str
    nom_grp: str
    id_event: int
    code_event: str
    titre: str
    type: str
    date_debut: date
    date_fin: date
    heure_debut: str
    heure_fin: str
    toute_journee: bool
    lieu: str | None = None
    ma_reponse: str | None = None


class MaterielTableauOut(BaseModel):
    """Matériel que l'utilisateur doit apporter à un évènement à venir."""

    id_equipement: int
    nom_equipement: str
    charge: bool
    evenement: DateTableauOut


class TableauDeBordOut(BaseModel):
    prochaines: list[DateTableauOut]
    a_repondre: list[DateTableauOut]
    a_apporter: list[MaterielTableauOut]


class ActiviteOut(BaseModel):
    """Ligne du journal d'activité. `auteur` est nul si son compte a été supprimé."""

    id_activite: int
    action: str
    cible: str | None = None
    auteur: str | None = None
    date: datetime


class ResultatMusiqueOut(BaseModel):
    """Morceau trouvé dans le catalogue d'Apple (voir musique.py)."""

    titre: str
    artiste: str | None = None
    album: str | None = None
    duree: int | None = None  # en secondes
    pochette: str | None = None
    lien_apple: str | None = None


class RepertoireOut(BaseModel):
    id_rep: int
    nom_rep: str
    morceaux: list[MorceauOut]


DEBUT_JOURNEE = time(0, 0)
FIN_JOURNEE = time(23, 59)


class _HorairesIn(BaseModel):
    toute_journee: bool = False
    heure_debut: time | None = None
    heure_fin: time | None = None

    def _plusieurs_jours(self) -> bool:
        return False

    @model_validator(mode="after")
    def horaires_coherents(self):
        if self.toute_journee:
            self.heure_debut, self.heure_fin = DEBUT_JOURNEE, FIN_JOURNEE
            return self
        if self.heure_debut is None or self.heure_fin is None:
            raise ValueError("Les heures de début et de fin sont obligatoires.")
        self.heure_debut = self.heure_debut.replace(
            second=0, microsecond=0, tzinfo=None
        )
        self.heure_fin = self.heure_fin.replace(second=0, microsecond=0, tzinfo=None)
        if self.heure_fin <= self.heure_debut and not self._plusieurs_jours():
            raise ValueError("L'heure de fin doit être après l'heure de début.")
        return self


class DisponibiliteIn(_HorairesIn):
    """Ajout d'une plage sur un ou plusieurs jours de la semaine affichée."""

    semaine: DateSaisie
    jours: list[int] = Field(min_length=1, max_length=7)
    repeter: bool = False

    @field_validator("jours")
    @classmethod
    def jours_valides(cls, value: list[int]) -> list[int]:
        if any(j < 0 or j > 6 for j in value):
            raise ValueError("Jour invalide.")
        return sorted(set(value))


class DisponibiliteUpdate(_HorairesIn):
    semaine: DateSaisie
    jour: int = Field(ge=0, le=6)


class PlageOut(BaseModel):
    id_dispo: int
    date: date
    jour: int
    heure_debut: str
    heure_fin: str
    toute_journee: bool
    recurrente: bool
    retiree: bool


class OccupationOut(BaseModel):
    """Créneau pris par un évènement auquel l'utilisateur a répondu « Je viens »."""

    id_event: int
    code_event: str
    id_grp: int
    code_grp: str
    nom_grp: str
    titre: str
    type: str
    date: date
    jour: int
    debut: int
    fin: int


class SemaineDispoOut(BaseModel):
    semaine: date
    plages: list[PlageOut]
    occupations: list[OccupationOut] = []


class MembreDispoOut(BaseModel):
    id_user: int
    nom_user: str
    renseigne: bool


class CreneauGroupeOut(BaseModel):
    """Créneau d'un jour où le même ensemble de membres est libre."""

    date: date
    jour: int
    debut: int
    fin: int
    disponibles: list[int]


class DisponibilitesGroupeOut(BaseModel):
    semaine: date
    membres: list[MembreDispoOut]
    creneaux: list[CreneauGroupeOut]


TypeEvenement = Literal["repetition", "concert", "autre"]
EtatConcert = Literal[
    "idee",
    "salle_non_reservee",
    "salle_reservee",
    "planifie",
    "en_preparation",
    "assure",
]
Reponse = Literal["present", "absent"]


def _texte(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


NB_MAX_DATES = 52


class EvenementIn(_HorairesIn):
    """« Fixer une date » : répétition, concert ou autre évènement (réservé aux admins).

    Pour un évènement « autre », le nom est obligatoire (ex. « Enregistrement studio »).
    Avec `semaines`, l'évènement se répète toutes les 1 ou 2 semaines jusqu'à `jusqu_au`.
    """

    type: TypeEvenement
    date_debut: DateSaisie
    date_fin: DateSaisie | None = None
    lieu: str | None = Field(default=None, max_length=255)
    titre: str | None = Field(default=None, max_length=255)
    semaines: Literal[1, 2] | None = None
    jusqu_au: DateSaisie | None = None

    @field_validator("lieu", "titre")
    @classmethod
    def texte_nettoye(cls, value: str | None) -> str | None:
        return _texte(value)

    def _plusieurs_jours(self) -> bool:
        return self.date_fin is not None and self.date_fin > self.date_debut

    @model_validator(mode="after")
    def dates_coherentes(self):
        if self.date_fin is not None and self.date_fin < self.date_debut:
            raise ValueError(
                "Le jour de fin doit être le même jour ou après le jour de début."
            )
        if self.date_fin == self.date_debut:
            self.date_fin = None
        if self.type == "autre" and not self.titre:
            raise ValueError("Donne un nom à l'événement.")
        if self.semaines is not None:
            self._verifier_repetition()
        return self

    def _verifier_repetition(self) -> None:
        if self.jusqu_au is None or self.jusqu_au < self.date_debut:
            raise ValueError("Choisis jusqu'à quelle date l'événement se répète.")
        if (self.date_fin or self.date_debut) >= self.date_debut + self._intervalle:
            raise ValueError("L'événement dure plus longtemps que l'intervalle choisi.")
        if len(self.decalages()) > NB_MAX_DATES:
            raise ValueError(f"Un événement se répète {NB_MAX_DATES} fois au maximum.")

    @property
    def _intervalle(self) -> timedelta:
        return timedelta(weeks=self.semaines or 0)

    def decalages(self) -> list[timedelta]:
        """Écart entre la première date et chaque date de l'évènement."""
        if self.semaines is None or self.jusqu_au is None:
            return [timedelta(0)]
        nb = (self.jusqu_au - self.date_debut) // self._intervalle + 1
        return [self._intervalle * i for i in range(nb)]


class EvenementUpdate(BaseModel):
    """Modification partielle d'un évènement : seuls les champs envoyés changent."""

    heure_arrivee: time | None = None
    titre: str | None = Field(default=None, max_length=255)
    lieu: str | None = Field(default=None, max_length=255)
    toute_journee: bool | None = None
    heure_debut: time | None = None
    heure_fin: time | None = None
    etat: EtatConcert | None = None
    duree_visee: int | None = Field(default=None, ge=1, le=1440)

    @field_validator("titre", "lieu")
    @classmethod
    def texte_evenement(cls, value: str | None) -> str | None:
        return _texte(value)

    @field_validator("heure_arrivee", "heure_debut", "heure_fin")
    @classmethod
    def heure_sans_secondes(cls, value: time | None) -> time | None:
        return value.replace(second=0, microsecond=0, tzinfo=None) if value else None


class InfoEvenementIn(BaseModel):
    """Info pratique libre d'un évènement (ex. « Logement » : « Hôtel Ibis »)."""

    titre: str = Field(max_length=100)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("titre", "description")
    @classmethod
    def texte_info(cls, value: str | None) -> str | None:
        return _texte(value)

    @field_validator("titre")
    @classmethod
    def titre_obligatoire(cls, value: str | None) -> str:
        if not value:
            raise ValueError("Donne un titre à l'info.")
        return value


class InfoEvenementOut(BaseModel):
    id_info: int
    titre: str
    description: str | None = None


class MusicienOut(BaseModel):
    id_user: int
    nom_user: str


class ReponseOut(MusicienOut):
    commentaire: str | None = None


class SuggestionOut(BaseModel):
    """Créneau proposé au groupe, avec les musiciens qui seraient libres."""

    date: date
    heure_debut: str
    heure_fin: str
    disponibles: list[MusicienOut]
    nb_membres: int


class EvenementOut(BaseModel):
    id_event: int
    code_event: str
    titre: str
    type: str
    date_debut: date
    date_fin: date
    heure_debut: str
    heure_fin: str
    toute_journee: bool
    lieu: str | None = None
    presents: list[ReponseOut]
    absents: list[ReponseOut]
    sans_reponse: list[MusicienOut]
    ma_reponse: str | None = None
    mon_commentaire: str | None = None
    heure_arrivee: str | None = None
    infos: list[InfoEvenementOut] = []
    nb_morceaux: int = 0
    nb_equipements: int = 0
    id_serie: int | None = None
    etat: str | None = None
    duree_visee: int | None = None


class ParticipationIn(BaseModel):
    """Sans `commentaire`, celui d'une réponse inchangée est gardé."""

    reponse: Reponse
    commentaire: str | None = Field(default=None, max_length=300)

    @field_validator("commentaire")
    @classmethod
    def commentaire_nettoye(cls, value: str | None) -> str | None:
        return _texte(value)


class ProchainEvenementOut(BaseModel):
    id_event: int
    code_event: str
    type: str
    titre: str
    date_debut: date


class SetlistAjoutIn(BaseModel):
    id_song: int


class SetlistOrdreIn(BaseModel):
    """Nouvel ordre de la setlist : tous ses morceaux, du premier au dernier."""

    ordre: list[int]


class SetlistMorceauOut(BaseModel):
    id_song: int
    titre_song: str
    compositeur: str | None = None
    duree: int | None = None
    position: int
    repertoires: list[str]


class MaterielAjoutIn(BaseModel):
    id_equipement: int


class MaterielOut(BaseModel):
    id_equipement: int
    nom_equipement: str
    proprietaire: str | None = None
    est_equipement_groupe: bool = False
    # Musiciens à qui appartient un équipement personnel (liste du groupe).
    ids_proprietaires: list[int] = []
    apporte_par: MusicienOut | None = None
    charge: bool = False


class MaterielUpdate(BaseModel):
    """Seuls les champs envoyés changent ; `apporte_par` null : plus personne."""

    apporte_par: int | None = None
    charge: bool | None = None


class NotificationOut(BaseModel):
    """Rappel d'un évènement, dans la boîte de réception."""

    id_notif: int
    type: str
    lue: bool
    id_event: int
    code_event: str
    titre: str
    date_debut: date
    id_grp: int
    code_grp: str
    nom_grp: str


class RelanceOut(BaseModel):
    nb_relances: int
