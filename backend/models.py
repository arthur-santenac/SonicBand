from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    deferred,
    mapped_column,
    relationship,
)

from backend.codes_publics import LONGUEUR_CODE, nouveau_code


class Base(DeclarativeBase):
    pass


class Utilisateur(Base):
    __tablename__ = "utilisateur"

    id_user: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom_user: Mapped[str] = mapped_column(String(255), nullable=False)
    email_user: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    # Vide pour un compte créé avec Google, tant qu'il n'a pas choisi de mot de passe.
    mdp_hash: Mapped[str | None] = mapped_column(String(255))
    # Identifiant permanent du compte Google relié.
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True)
    # Incluse dans les jetons : l'augmenter ferme toutes les sessions ouvertes.
    version_session: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    # Demander un code envoyé par e-mail en plus du mot de passe.
    double_auth: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    # Recevoir aussi les rappels d'évènements par e-mail.
    rappels_email: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    # L'adresse a été prouvée (code reçu par e-mail ou compte Google).
    email_verifie: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    # Jeton haché du lien d'abonnement au calendrier (voir calendrier.py).
    calendrier_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    # Plateforme d'écoute préférée : youtube, spotify ou apple ; None = YouTube.
    plateforme_musique: Mapped[str | None] = mapped_column(
        String(10),
        CheckConstraint("plateforme_musique IN ('youtube', 'spotify', 'apple')"),
    )
    date_crea_user: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )

    @property
    def google_lie(self) -> bool:
        return self.google_sub is not None

    @property
    def calendrier_lie(self) -> bool:
        return self.calendrier_hash is not None

    @property
    def a_mot_de_passe(self) -> bool:
        return self.mdp_hash is not None

    disponibilites: Mapped[list["Disponibilite"]] = relationship(
        back_populates="utilisateur", passive_deletes=True
    )
    equipements_associes: Mapped[list["UtilisateurEquipement"]] = relationship(
        back_populates="utilisateur", passive_deletes=True
    )
    groupes_associes: Mapped[list["UtilisateurGroupe"]] = relationship(
        back_populates="utilisateur", passive_deletes=True
    )
    votes: Mapped[list["Vote"]] = relationship(
        back_populates="utilisateur", passive_deletes=True
    )
    invitations_recues: Mapped[list["Invitation"]] = relationship(
        back_populates="utilisateur",
        foreign_keys="Invitation.id_user",
        passive_deletes=True,
    )


class TentativeConnexion(Base):
    """Essais de connexion récents pour un e-mail, qu'il ait un compte ou non."""

    __tablename__ = "tentative_connexion"

    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    nb_essais: Mapped[int] = mapped_column(Integer, nullable=False)
    dernier_essai: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class CodeVerification(Base):
    """Code envoyé par e-mail, stocké haché (voir codes.py)."""

    __tablename__ = "code_verification"
    __table_args__ = (
        CheckConstraint(
            "usage IN ('reinitialisation', 'connexion', 'activation', 'rappels', "
            "'verification')"
        ),
    )

    id_user: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE"), primary_key=True
    )
    usage: Mapped[str] = mapped_column(String(20), primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expire_le: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    nb_essais: Mapped[int] = mapped_column(Integer, nullable=False)
    nb_envois: Mapped[int] = mapped_column(Integer, nullable=False)
    premier_envoi: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Inscription(Base):
    """Inscription par e-mail en attente du code envoyé à l'adresse (voir codes.py).

    Une seule demande par adresse : une nouvelle demande remplace la précédente. Le
    compte n'est créé qu'avec le bon code et le jeton rendu à l'auteur de la demande.
    """

    __tablename__ = "inscription"

    email_insc: Mapped[str] = mapped_column(String(255), primary_key=True)
    nom_insc: Mapped[str] = mapped_column(String(255), nullable=False)
    mdp_hash_insc: Mapped[str] = mapped_column(String(255), nullable=False)
    # Empreinte du jeton rendu à celui qui a fait la demande, exigé avec le code.
    jeton_hash_insc: Mapped[str] = mapped_column(String(64), nullable=False)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expire_le: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    nb_essais: Mapped[int] = mapped_column(Integer, nullable=False)
    nb_envois: Mapped[int] = mapped_column(Integer, nullable=False)
    premier_envoi: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Disponibilite(Base):
    """Plage horaire libre d'un utilisateur, commune à tous ses groupes.

    statut vaut :
    - « ponctuelle » : la plage ne vaut que pour date_dispo ;
    - « hebdo » : planning type, la plage revient chaque semaine le même jour que
      date_dispo, à partir de date_dispo et jusqu'à date_fin_repet (incluse) si elle
      est renseignée ;
    - « retiree » : la plage hebdo id_dispo_type est retirée pour date_dispo seulement.
    Une heure de fin à 23:59 signifie « jusqu'à minuit ».
    """

    __tablename__ = "disponibilite"
    __table_args__ = (Index("disponibilite_user_date", "id_user", "date_dispo"),)

    id_dispo: Mapped[int] = mapped_column(Integer, primary_key=True)
    date_dispo: Mapped[date] = mapped_column(Date, nullable=False)
    heure_debut_dispo: Mapped[time] = mapped_column(Time, nullable=False)
    heure_fin_dispo: Mapped[time] = mapped_column(Time, nullable=False)
    statut: Mapped[str] = mapped_column(String(50), nullable=False)
    id_user: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE"), nullable=False
    )
    date_fin_repet: Mapped[date | None] = mapped_column(Date)
    id_dispo_type: Mapped[int | None] = mapped_column(
        ForeignKey("disponibilite.id_dispo", ondelete="CASCADE")
    )

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="disponibilites")


class Equipement(Base):
    __tablename__ = "equipement"

    id_equipement: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom_equipement: Mapped[str] = mapped_column(String(255), nullable=False)
    cat_equipement: Mapped[str | None] = mapped_column(String(255))

    utilisateurs_associes: Mapped[list["UtilisateurEquipement"]] = relationship(
        back_populates="equipement", passive_deletes=True
    )
    groupes_associes: Mapped[list["GroupeEquipement"]] = relationship(
        back_populates="equipement", passive_deletes=True
    )
    evenements_associes: Mapped[list["EvenementEquipement"]] = relationship(
        back_populates="equipement", passive_deletes=True
    )


class UtilisateurEquipement(Base):
    __tablename__ = "utilisateur_equipement"

    id_user: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE"), primary_key=True
    )
    id_equipement: Mapped[int] = mapped_column(
        ForeignKey("equipement.id_equipement", ondelete="CASCADE"), primary_key=True
    )

    utilisateur: Mapped["Utilisateur"] = relationship(
        back_populates="equipements_associes"
    )
    equipement: Mapped["Equipement"] = relationship(
        back_populates="utilisateurs_associes"
    )


class Groupe(Base):
    __tablename__ = "groupe"

    id_grp: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Code public, utilisé dans les adresses à la place de l'id.
    code_grp: Mapped[str] = mapped_column(
        String(LONGUEUR_CODE), unique=True, nullable=False, default=nouveau_code
    )
    nom_grp: Mapped[str] = mapped_column(String(255), nullable=False)
    description_grp: Mapped[str | None] = mapped_column(Text)
    url_photo: Mapped[str | None] = mapped_column(String(255))
    date_crea_grp: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )

    equipements_associes: Mapped[list["GroupeEquipement"]] = relationship(
        back_populates="groupe", passive_deletes=True
    )
    membres_associes: Mapped[list["UtilisateurGroupe"]] = relationship(
        back_populates="groupe", passive_deletes=True
    )
    repertoires: Mapped[list["Repertoire"]] = relationship(
        back_populates="groupe", passive_deletes=True
    )
    evenements_associes: Mapped[list["GroupeEvenement"]] = relationship(
        back_populates="groupe", passive_deletes=True
    )
    invitations: Mapped[list["Invitation"]] = relationship(
        back_populates="groupe", passive_deletes=True
    )


class GroupePhoto(Base):
    """Photo d'un groupe, stockée dans la base comme les pièces jointes.

    `Groupe.url_photo` pointe vers la route qui la renvoie, avec un numéro de
    version : le navigateur peut la garder en cache tant qu'elle ne change pas.
    """

    __tablename__ = "groupe_photo"

    id_grp: Mapped[int] = mapped_column(
        ForeignKey("groupe.id_grp", ondelete="CASCADE"), primary_key=True
    )
    type_mime: Mapped[str] = mapped_column(String(50), nullable=False)
    contenu: Mapped[bytes] = deferred(mapped_column(LargeBinary, nullable=False))
    date_maj: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )


class GroupeEquipement(Base):
    __tablename__ = "groupe_equipement"

    id_grp: Mapped[int] = mapped_column(
        ForeignKey("groupe.id_grp", ondelete="CASCADE"), primary_key=True
    )
    id_equipement: Mapped[int] = mapped_column(
        ForeignKey("equipement.id_equipement", ondelete="CASCADE"), primary_key=True
    )

    groupe: Mapped["Groupe"] = relationship(back_populates="equipements_associes")
    equipement: Mapped["Equipement"] = relationship(back_populates="groupes_associes")


class UtilisateurGroupe(Base):
    """Appartenance d'un utilisateur à un groupe.

    role vaut « admin » ou « membre ». Un groupe peut avoir plusieurs admins.
    """

    __tablename__ = "utilisateur_groupe"

    id_user: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE"), primary_key=True
    )
    id_grp: Mapped[int] = mapped_column(
        ForeignKey("groupe.id_grp", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str | None] = mapped_column(String(100))
    date_rejoint: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="groupes_associes")
    groupe: Mapped["Groupe"] = relationship(back_populates="membres_associes")


class MembreFonction(Base):
    """Rôle d'un musicien dans un groupe (chant, batterie…) : une étiquette, sans droits."""

    __tablename__ = "membre_fonction"
    __table_args__ = (
        ForeignKeyConstraint(
            ["id_user", "id_grp"],
            ["utilisateur_groupe.id_user", "utilisateur_groupe.id_grp"],
            ondelete="CASCADE",
        ),
    )

    id_user: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_grp: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom_fonction: Mapped[str] = mapped_column(String(50), primary_key=True)


class Invitation(Base):
    """Invitation d'un musicien (par e-mail) à rejoindre un groupe.

    id_user est renseigné si un compte existe déjà avec cet e-mail (ou dès que la
    personne s'inscrit) ; statut vaut « en_attente », « acceptee » ou « refusee ».
    """

    __tablename__ = "invitation"
    __table_args__ = (
        CheckConstraint("statut IN ('en_attente', 'acceptee', 'refusee')"),
        Index(
            "invitation_en_attente_unique",
            "id_grp",
            "email_invit",
            unique=True,
            postgresql_where=text("statut = 'en_attente'"),
        ),
    )

    id_invit: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_grp: Mapped[int] = mapped_column(
        ForeignKey("groupe.id_grp", ondelete="CASCADE"), nullable=False
    )
    email_invit: Mapped[str] = mapped_column(String(255), nullable=False)
    id_user: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE")
    )
    invite_par: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="SET NULL")
    )
    statut: Mapped[str] = mapped_column(
        String(20), nullable=False, default="en_attente", server_default="en_attente"
    )
    date_invit: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )

    groupe: Mapped["Groupe"] = relationship(back_populates="invitations")
    utilisateur: Mapped["Utilisateur | None"] = relationship(
        back_populates="invitations_recues", foreign_keys=[id_user]
    )
    inviteur: Mapped["Utilisateur | None"] = relationship(foreign_keys=[invite_par])


class Repertoire(Base):
    __tablename__ = "repertoire"

    id_rep: Mapped[int] = mapped_column(Integer, primary_key=True)
    nom_rep: Mapped[str] = mapped_column(String(255), nullable=False)
    id_grp: Mapped[int] = mapped_column(
        ForeignKey("groupe.id_grp", ondelete="CASCADE"), nullable=False
    )

    groupe: Mapped["Groupe"] = relationship(back_populates="repertoires")
    morceaux_associes: Mapped[list["RepertoireMorceau"]] = relationship(
        back_populates="repertoire", passive_deletes=True
    )


class Evenement(Base):
    __tablename__ = "evenement"
    __table_args__ = (
        CheckConstraint(
            "etat_event IN ('idee', 'salle_non_reservee', 'salle_reservee', "
            "'planifie', 'en_preparation', 'assure')"
        ),
    )

    id_event: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Code public, utilisé dans les adresses à la place de l'id.
    code_event: Mapped[str] = mapped_column(
        String(LONGUEUR_CODE), unique=True, nullable=False, default=nouveau_code
    )
    titre_event: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str | None] = mapped_column(String(100))
    date_event: Mapped[date | None] = mapped_column(Date)
    date_fin_event: Mapped[date | None] = mapped_column(Date)
    heure_debut_event: Mapped[time | None] = mapped_column(Time)
    heure_fin_event: Mapped[time | None] = mapped_column(Time)
    lieu_event: Mapped[str | None] = mapped_column(String(255))
    heure_arrivee: Mapped[time | None] = mapped_column(Time)
    # Dates d'un évènement récurrent : toutes portent l'id de la première. Ce n'est pas
    # une clé étrangère, car la première date peut être supprimée sans les autres.
    id_serie: Mapped[int | None] = mapped_column(Integer)
    # Avancement d'un concert ; vide = non précisé.
    etat_event: Mapped[str | None] = mapped_column(String(20))
    # Durée prévue pour la setlist, en minutes.
    duree_visee: Mapped[int | None] = mapped_column(Integer)

    groupes_associes: Mapped[list["GroupeEvenement"]] = relationship(
        back_populates="evenement", passive_deletes=True
    )
    equipements_associes: Mapped[list["EvenementEquipement"]] = relationship(
        back_populates="evenement", passive_deletes=True
    )
    participations: Mapped[list["Participation"]] = relationship(
        back_populates="evenement", passive_deletes=True
    )
    morceaux_associes: Mapped[list["EvenementMorceau"]] = relationship(
        back_populates="evenement", passive_deletes=True
    )
    infos: Mapped[list["EvenementInfo"]] = relationship(
        back_populates="evenement",
        passive_deletes=True,
        order_by="EvenementInfo.id_info",
    )


class Activite(Base):
    """Ligne du journal d'activité d'un groupe (voir activite.py)."""

    __tablename__ = "activite"
    __table_args__ = (Index("ix_activite_id_grp_date", "id_grp", "date_activite"),)

    id_activite: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_grp: Mapped[int] = mapped_column(
        ForeignKey("groupe.id_grp", ondelete="CASCADE"), nullable=False
    )
    # Nul si l'auteur a supprimé son compte.
    id_user: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    cible: Mapped[str | None] = mapped_column(String(255))
    date_activite: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class EvenementInfo(Base):
    """Info pratique d'un évènement, ajoutée par un admin : un titre et une description."""

    __tablename__ = "evenement_info"

    id_info: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_event: Mapped[int] = mapped_column(
        ForeignKey("evenement.id_event", ondelete="CASCADE"), nullable=False, index=True
    )
    titre_info: Mapped[str] = mapped_column(String(100), nullable=False)
    description_info: Mapped[str | None] = mapped_column(Text)

    evenement: Mapped["Evenement"] = relationship(back_populates="infos")


class Participation(Base):
    """Réponse d'un musicien à un évènement : « present » ou « absent »."""

    __tablename__ = "participation"
    __table_args__ = (CheckConstraint("reponse IN ('present', 'absent')"),)

    id_user: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE"), primary_key=True
    )
    id_event: Mapped[int] = mapped_column(
        ForeignKey("evenement.id_event", ondelete="CASCADE"), primary_key=True
    )
    reponse: Mapped[str] = mapped_column(String(20), nullable=False)
    commentaire: Mapped[str | None] = mapped_column(String(300))
    date_reponse: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    evenement: Mapped["Evenement"] = relationship(back_populates="participations")


class Notification(Base):
    """Rappel d'un évènement : « sans_reponse » ou « veille » (automatiques, voir
    rappels.py), « relance » (envoyée par un admin)."""

    __tablename__ = "notification"
    __table_args__ = (
        CheckConstraint("type_notif IN ('sans_reponse', 'veille', 'relance')"),
        UniqueConstraint("id_user", "id_event", "type_notif"),
    )

    id_notif: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_user: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE"), nullable=False
    )
    id_event: Mapped[int] = mapped_column(
        ForeignKey("evenement.id_event", ondelete="CASCADE"), nullable=False
    )
    type_notif: Mapped[str] = mapped_column(String(20), nullable=False)
    lue: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    date_notif: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )


class EvenementMorceau(Base):
    """Setlist d'un évènement : les morceaux à jouer, dans l'ordre (position 1, 2…)."""

    __tablename__ = "evenement_morceau"

    id_event: Mapped[int] = mapped_column(
        ForeignKey("evenement.id_event", ondelete="CASCADE"), primary_key=True
    )
    id_song: Mapped[int] = mapped_column(
        ForeignKey("morceau.id_song", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    evenement: Mapped["Evenement"] = relationship(back_populates="morceaux_associes")
    morceau: Mapped["Morceau"] = relationship()


class GroupeEvenement(Base):
    __tablename__ = "groupe_evenement"

    id_grp: Mapped[int] = mapped_column(
        ForeignKey("groupe.id_grp", ondelete="CASCADE"), primary_key=True
    )
    id_event: Mapped[int] = mapped_column(
        ForeignKey("evenement.id_event", ondelete="CASCADE"), primary_key=True
    )

    groupe: Mapped["Groupe"] = relationship(back_populates="evenements_associes")
    evenement: Mapped["Evenement"] = relationship(back_populates="groupes_associes")


class EvenementEquipement(Base):
    __tablename__ = "evenement_equipement"

    id_event: Mapped[int] = mapped_column(
        ForeignKey("evenement.id_event", ondelete="CASCADE"), primary_key=True
    )
    id_equipement: Mapped[int] = mapped_column(
        ForeignKey("equipement.id_equipement", ondelete="CASCADE"), primary_key=True
    )
    apporte_par: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="SET NULL")
    )
    charge: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )

    evenement: Mapped["Evenement"] = relationship(back_populates="equipements_associes")
    equipement: Mapped["Equipement"] = relationship(
        back_populates="evenements_associes"
    )


class Morceau(Base):
    __tablename__ = "morceau"

    id_song: Mapped[int] = mapped_column(Integer, primary_key=True)
    titre_song: Mapped[str] = mapped_column(String(255), nullable=False)
    compositeur: Mapped[str | None] = mapped_column(String(255))
    lien_youtube: Mapped[str | None] = mapped_column(String(255))  # ou un autre site
    lien_spotify: Mapped[str | None] = mapped_column(String(255))
    lien_apple: Mapped[str | None] = mapped_column(String(255))
    url_img: Mapped[str | None] = mapped_column(String(255))
    duree_song: Mapped[int | None] = mapped_column(Integer)  # en secondes
    date_crea_song: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )

    repertoires_associes: Mapped[list["RepertoireMorceau"]] = relationship(
        back_populates="morceau", passive_deletes=True
    )
    votes: Mapped[list["Vote"]] = relationship(
        back_populates="morceau", passive_deletes=True
    )
    pieces_jointes: Mapped[list["PieceJointe"]] = relationship(
        back_populates="morceau", passive_deletes=True, order_by="PieceJointe.id_pj"
    )


class PieceJointe(Base):
    """Fichier joint à un morceau : partition, tablature, enregistrement, paroles…

    Le contenu est stocké dans la base (pas de dossier à partager entre conteneurs).
    Il n'est chargé que pour le téléchargement.
    """

    __tablename__ = "piece_jointe"

    id_pj: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_song: Mapped[int] = mapped_column(
        ForeignKey("morceau.id_song", ondelete="CASCADE"), nullable=False, index=True
    )
    nom_fichier: Mapped[str] = mapped_column(String(255), nullable=False)
    type_mime: Mapped[str] = mapped_column(String(255), nullable=False)
    taille: Mapped[int] = mapped_column(Integer, nullable=False)
    contenu: Mapped[bytes] = deferred(mapped_column(LargeBinary, nullable=False))
    date_ajout: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )

    morceau: Mapped["Morceau"] = relationship(back_populates="pieces_jointes")


class RepertoireMorceau(Base):
    __tablename__ = "repertoire_morceau"

    id_rep: Mapped[int] = mapped_column(
        ForeignKey("repertoire.id_rep", ondelete="CASCADE"), primary_key=True
    )
    id_song: Mapped[int] = mapped_column(
        ForeignKey("morceau.id_song", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int | None] = mapped_column(Integer)

    repertoire: Mapped["Repertoire"] = relationship(back_populates="morceaux_associes")
    morceau: Mapped["Morceau"] = relationship(back_populates="repertoires_associes")


class Vote(Base):
    __tablename__ = "vote"
    __table_args__ = (CheckConstraint("note >= 0 AND note <= 5"),)

    id_vote: Mapped[int] = mapped_column(Integer, primary_key=True)
    note: Mapped[int | None] = mapped_column(Integer)
    id_user: Mapped[int] = mapped_column(
        ForeignKey("utilisateur.id_user", ondelete="CASCADE"), nullable=False
    )
    id_song: Mapped[int] = mapped_column(
        ForeignKey("morceau.id_song", ondelete="CASCADE"), nullable=False
    )

    utilisateur: Mapped["Utilisateur"] = relationship(back_populates="votes")
    morceau: Mapped["Morceau"] = relationship(back_populates="votes")


__all__ = [
    "Activite",
    "Base",
    "Disponibilite",
    "Equipement",
    "Evenement",
    "EvenementEquipement",
    "EvenementMorceau",
    "Groupe",
    "GroupeEquipement",
    "GroupeEvenement",
    "Invitation",
    "Morceau",
    "Participation",
    "PieceJointe",
    "Repertoire",
    "RepertoireMorceau",
    "Utilisateur",
    "UtilisateurEquipement",
    "UtilisateurGroupe",
    "Vote",
]
