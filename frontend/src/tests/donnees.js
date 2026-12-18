// Réponses de l'API utilisées par les tests de pages.
export const ARTHUR = { id_user: 2, nom_user: 'Arthur' }
const PAUL = { id_user: 1, nom_user: 'Paul' }

// Code public d'un évènement factice (10 caractères, comme ceux du serveur).
export const codeEvenement = (id) => `Ev${String(id).padStart(3, '0')}Kd2Mx`

export const concert = (champs = {}) => ({
  id_event: 5,
  code_event: codeEvenement(champs.id_event ?? 5),
  titre: 'Concert à La Cave',
  type: 'concert',
  date_debut: '2030-11-15',
  date_fin: '2030-11-15',
  heure_debut: '20:00',
  heure_fin: '23:00',
  toute_journee: false,
  lieu: 'La Cave',
  presents: [],
  absents: [],
  sans_reponse: [ARTHUR, PAUL],
  ma_reponse: null,
  mon_commentaire: null,
  heure_arrivee: null,
  infos: [],
  nb_morceaux: 0,
  nb_equipements: 0,
  id_serie: null,
  etat: null,
  duree_visee: null,
  ...champs,
})

export const repertoire = (champs = {}) => ({
  id_rep: 1,
  nom_rep: 'Rock',
  morceaux: [
    {
      id_song: 1,
      titre_song: 'Innuendo',
      compositeur: 'Queen',
      lien_youtube: 'https://youtu.be/x',
      lien_spotify: null,
      lien_apple: null,
      url_img: null,
      duree: 390,
      position: 1,
      pieces_jointes: [
        { id_pj: 3, nom_fichier: 'partition.pdf', type_mime: 'application/pdf', taille: 2048 },
      ],
    },
  ],
  ...champs,
})
