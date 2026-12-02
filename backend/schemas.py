"""Schémas Pydantic des requêtes et réponses de l'API."""

from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class RegisterIn(BaseModel):
    nom: str = Field(min_length=1, max_length=255)
    email: EmailStr
    mot_de_passe: str = Field(min_length=8)

    @field_validator("nom")
    @classmethod
    def nom_non_vide(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le nom ne peut pas être vide.")
        return v

    @field_validator("mot_de_passe")
    @classmethod
    def longueur_bcrypt(cls, v: str) -> str:
        # bcrypt ne prend en compte que les 72 premiers octets.
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Le mot de passe ne doit pas dépasser 72 octets.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(min_length=1)


class UtilisateurOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_user: int
    nom_user: str
    email_user: str
    date_crea_user: datetime | None = None


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    utilisateur: UtilisateurOut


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


class GroupeOut(BaseModel):
    id_grp: int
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


class MorceauIn(BaseModel):
    titre_song: str = Field(min_length=1, max_length=255)
    compositeur: str | None = Field(default=None, max_length=255)
    lien_youtube: str | None = Field(default=None, max_length=255)
    url_img: str | None = Field(default=None, max_length=255)

    @field_validator("titre_song")
    @classmethod
    def titre_non_vide(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Le titre du morceau est obligatoire.")
        return value

    @field_validator("compositeur", "lien_youtube", "url_img")
    @classmethod
    def optional_values_trimmed(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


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
    url_img: str | None = None
    position: int | None = None
    pieces_jointes: list[PieceJointeOut] = []


class RepertoireOut(BaseModel):
    id_rep: int
    nom_rep: str
    morceaux: list[MorceauOut]

# --- Disponibilités -------------------------------------------------------------

# Une plage « toute la journée » va de 00:00 à 23:59 (23:59 = jusqu'à minuit).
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
        self.heure_debut = self.heure_debut.replace(second=0, microsecond=0, tzinfo=None)
        self.heure_fin = self.heure_fin.replace(second=0, microsecond=0, tzinfo=None)
        if self.heure_fin <= self.heure_debut and not self._plusieurs_jours():
            raise ValueError("L'heure de fin doit être après l'heure de début.")
        return self


class DisponibiliteIn(_HorairesIn):
    """Ajout d'une plage sur un ou plusieurs jours de la semaine affichée."""

    semaine: date  # n'importe quel jour de la semaine affichée
    jours: list[int] = Field(min_length=1, max_length=7)  # 0 = lundi … 6 = dimanche
    repeter: bool = False  # planning type (chaque semaine)

    @field_validator("jours")
    @classmethod
    def jours_valides(cls, value: list[int]) -> list[int]:
        if any(j < 0 or j > 6 for j in value):
            raise ValueError("Jour invalide.")
        return sorted(set(value))


class DisponibiliteUpdate(_HorairesIn):
    semaine: date
    jour: int = Field(ge=0, le=6)


class PlageOut(BaseModel):
    id_dispo: int
    date: date
    jour: int
    heure_debut: str  # « HH:MM »
    heure_fin: str
    toute_journee: bool
    recurrente: bool  # True = planning type
    retiree: bool  # plage du planning type retirée pour cette semaine


class OccupationOut(BaseModel):
    """Créneau pris par un évènement auquel l'utilisateur a répondu « Je viens »."""

    id_event: int
    id_grp: int
    nom_grp: str
    titre: str
    type: str
    date: date
    jour: int  # 0 = lundi
    debut: int  # minutes depuis minuit
    fin: int  # minutes depuis minuit (1440 = minuit)


class SemaineDispoOut(BaseModel):
    semaine: date  # lundi de la semaine
    plages: list[PlageOut]
    # Évènements acceptés : l'utilisateur n'est pas disponible sur ces créneaux.
    occupations: list[OccupationOut] = []


class MembreDispoOut(BaseModel):
    id_user: int
    nom_user: str
    renseigne: bool  # False = n'a encore saisi aucune disponibilité


class CreneauGroupeOut(BaseModel):
    """Créneau d'un jour où le même ensemble de membres est libre."""

    date: date
    jour: int
    debut: int  # minutes depuis minuit
    fin: int  # minutes depuis minuit (1440 = minuit)
    disponibles: list[int]  # id_user des membres libres


class DisponibilitesGroupeOut(BaseModel):
    semaine: date
    membres: list[MembreDispoOut]
    creneaux: list[CreneauGroupeOut]


# --- Évènements -----------------------------------------------------------------

TypeEvenement = Literal["repetition", "concert", "autre"]
Reponse = Literal["present", "absent"]


def _texte(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


class EvenementIn(_HorairesIn):
    """« Fixer une date » : répétition, concert ou autre évènement (réservé aux admins).

    Pour un évènement « autre », le nom est obligatoire (ex. « Enregistrement studio »).
    """

    type: TypeEvenement
    date_debut: date
    date_fin: date | None = None  # None = même jour que date_debut
    lieu: str | None = Field(default=None, max_length=255)
    titre: str | None = Field(default=None, max_length=255)

    @field_validator("lieu", "titre")
    @classmethod
    def texte_nettoye(cls, value: str | None) -> str | None:
        return _texte(value)

    def _plusieurs_jours(self) -> bool:
        # Sur plusieurs jours, l'heure de fin peut être avant l'heure de début
        # (ex. du samedi 20h au dimanche 2h).
        return self.date_fin is not None and self.date_fin > self.date_debut

    @model_validator(mode="after")
    def dates_coherentes(self):
        if self.date_fin is not None and self.date_fin < self.date_debut:
            raise ValueError("Le jour de fin doit être le même jour ou après le jour de début.")
        if self.date_fin == self.date_debut:
            self.date_fin = None
        if self.type == "autre" and not self.titre:
            raise ValueError("Donne un nom à l'événement.")
        return self


class EvenementUpdate(BaseModel):
    """Modification partielle d'un évènement : seuls les champs envoyés changent."""

    heure_arrivee: time | None = None
    titre: str | None = Field(default=None, max_length=255)
    lieu: str | None = Field(default=None, max_length=255)
    toute_journee: bool | None = None
    heure_debut: time | None = None
    heure_fin: time | None = None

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


class EvenementOut(BaseModel):
    id_event: int
    titre: str
    type: str  # « repetition », « concert » ou « autre »
    date_debut: date
    date_fin: date  # = date_debut pour un évènement d'un seul jour
    heure_debut: str  # « HH:MM »
    heure_fin: str
    toute_journee: bool
    lieu: str | None = None
    presents: list[MusicienOut]
    absents: list[MusicienOut]
    sans_reponse: list[MusicienOut]
    ma_reponse: str | None = None  # « present », « absent » ou None
    # Infos pratiques
    heure_arrivee: str | None = None  # « HH:MM »
    infos: list[InfoEvenementOut] = []
    nb_morceaux: int = 0
    nb_equipements: int = 0


class ParticipationIn(BaseModel):
    reponse: Reponse


class ProchainEvenementOut(BaseModel):
    id_event: int
    type: str
    titre: str
    date_debut: date


# --- Setlist et matériel d'un évènement -------------------------------------------


class SetlistAjoutIn(BaseModel):
    id_song: int


class SetlistOrdreIn(BaseModel):
    """Nouvel ordre de la setlist : tous ses morceaux, du premier au dernier."""

    ordre: list[int]


class SetlistMorceauOut(BaseModel):
    id_song: int
    titre_song: str
    compositeur: str | None = None
    position: int
    repertoires: list[str]


class MaterielAjoutIn(BaseModel):
    id_equipement: int


class MaterielOut(BaseModel):
    id_equipement: int
    nom_equipement: str
    proprietaire: str | None = None
    est_equipement_groupe: bool = False
