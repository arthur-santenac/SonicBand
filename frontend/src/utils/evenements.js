// Affichage des évènements (répétitions et concerts) de l'aperçu d'un groupe.
import {
  JOURS_COURTS,
  JOURS_LONGS,
  MOIS,
  formatMinutes,
  indexJour,
  parseIso,
  versMinutes,
} from '@/utils/semaine'

export const TYPES_EVENEMENT = [
  { id: 'repetition', libelle: 'Répétition' },
  { id: 'concert', libelle: 'Concert' },
  { id: 'autre', libelle: 'Autre' },
]

// Avancement d'un concert, de l'idée au concert passé.
export const ETATS_CONCERT = [
  { id: 'idee', libelle: 'Idée de date' },
  { id: 'salle_non_reservee', libelle: 'Salle non réservée' },
  { id: 'salle_reservee', libelle: 'Salle réservée' },
  { id: 'planifie', libelle: 'Planifié' },
  { id: 'en_preparation', libelle: 'En préparation' },
  { id: 'assure', libelle: 'Assuré' },
]

// Réponses possibles à un évènement.
export const REPONSES = [
  { id: 'present', libelle: 'Je viens' },
  { id: 'peut_etre', libelle: 'Peut-être' },
  { id: 'absent', libelle: 'Je ne peux pas' },
]

export const libelleEtat = (id) => ETATS_CONCERT.find((e) => e.id === id)?.libelle ?? ''

// Libellé du type : pour un évènement « autre », c'est le nom choisi par l'admin.
export function libelleType(type, titre) {
  if (type === 'concert') return 'Concert'
  if (type === 'autre') return titre || 'Autre'
  return 'Répétition'
}

// Titre affiché en haut des pages Setlist, Matériel et Infos : « Concert à La Cave ».
export function titreEvenement(ev) {
  if (ev.type === 'autre') return ev.titre
  return ev.lieu ? `${libelleType(ev.type)} à ${ev.lieu}` : libelleType(ev.type)
}

// « Samedi 14 novembre », pour l'en-tête d'un évènement.
const MOIS_LONGS = [
  'janvier',
  'février',
  'mars',
  'avril',
  'mai',
  'juin',
  'juillet',
  'août',
  'septembre',
  'octobre',
  'novembre',
  'décembre',
]

function jourLong(date) {
  return `${JOURS_LONGS[indexJour(date)]} ${date.getDate()} ${MOIS_LONGS[date.getMonth()]}`
}

export function libelleDateLongue(ev) {
  const debut = jourLong(parseIso(ev.date_debut))
  if (!ev.date_fin || ev.date_fin === ev.date_debut) return debut
  return `${debut} – ${jourLong(parseIso(ev.date_fin)).toLowerCase()}`
}

// « 18:30 » -> « 18h30 »
export function libelleHeure(hhmm) {
  return hhmm ? formatMinutes(versMinutes(hhmm)) : ''
}

// « 1 morceau », « 5 morceaux »
export function nbMorceauxTexte(n) {
  return n <= 1 ? `${n} morceau` : `${n} morceaux`
}

// Date -> « Ven 13 nov »
function jourCourt(date) {
  return `${JOURS_COURTS[indexJour(date)]} ${date.getDate()} ${MOIS[date.getMonth()]}`
}

// « Ven 13 nov », ou « Sam 14 – Dim 15 nov » sur plusieurs jours.
export function libelleJours(ev) {
  const debut = parseIso(ev.date_debut)
  if (!ev.date_fin || ev.date_fin === ev.date_debut) return jourCourt(debut)
  const fin = parseIso(ev.date_fin)
  if (debut.getMonth() === fin.getMonth() && debut.getFullYear() === fin.getFullYear()) {
    return `${JOURS_COURTS[indexJour(debut)]} ${debut.getDate()} – ${jourCourt(fin)}`
  }
  return `${jourCourt(debut)} – ${jourCourt(fin)}`
}

// « 19h – 22h », « 21h – 23h30 » ou « Toute la journée ».
export function libelleHoraire(ev) {
  if (ev.toute_journee) return 'Toute la journée'
  return `${formatMinutes(versMinutes(ev.heure_debut))} – ${formatMinutes(versMinutes(ev.heure_fin, true))}`
}

// Texte court affiché sous le nom du groupe sur l'accueil : « Répétition ven. 13 nov ».
export function resumeProchainEvenement(prochain) {
  if (!prochain) return 'Aucun événement'
  const date = parseIso(prochain.date_debut)
  const jour = JOURS_COURTS[indexJour(date)].toLowerCase()
  return `${libelleType(prochain.type, prochain.titre)} ${jour}. ${date.getDate()} ${MOIS[date.getMonth()]}`
}

// Liste de noms pour l'infobulle d'un compteur : « Paul, Arthur » ou « Personne ».
export function listeNoms(musiciens) {
  return musiciens.length ? musiciens.map((m) => m.nom_user).join(', ') : 'Personne'
}

// Nombre de musiciens concernés par un évènement, qu'ils aient répondu ou non.
export function nbMusiciens(ev) {
  return ev.presents.length + ev.peut_etre.length + ev.absents.length + ev.sans_reponse.length
}

// Ces musiciens, par ordre alphabétique.
export function tousLesMusiciens(ev) {
  return [...ev.presents, ...ev.peut_etre, ...ev.absents, ...ev.sans_reponse].sort((a, b) =>
    a.nom_user.localeCompare(b.nom_user, 'fr'),
  )
}

// Nombre de dates d'un évènement récurrent, ou 0 tant que le formulaire est incomplet.
export function nombreDates(f) {
  if (!f.semaines || !f.dateDebut || !f.jusquAu || f.jusquAu < f.dateDebut) return 0
  const jours = Math.round((parseIso(f.jusquAu) - parseIso(f.dateDebut)) / 86_400_000)
  return Math.floor(jours / (7 * f.semaines)) + 1
}

const NB_MAX_DATES = 52 // même limite que le serveur

// Vérifie le formulaire « Fixer une date » avant l'envoi. Renvoie un message, ou '' si tout va bien.
export function erreurFormulaire(f, aujourdHui) {
  if (f.type === 'autre' && !f.titre?.trim()) return "Donne un nom à l'événement."
  if (!f.dateDebut) return 'Choisis le jour de début.'
  const fin = f.dateFin || f.dateDebut
  if (fin < f.dateDebut) return 'Le jour de fin doit être le même jour ou après le jour de début.'
  if (fin < aujourdHui) return 'Cette date est déjà passée.'
  if (!f.touteJournee) {
    if (!f.heureDebut || !f.heureFin) return "Choisis l'heure de début et de fin."
    if (fin === f.dateDebut && f.heureFin <= f.heureDebut) {
      return "L'heure de fin doit être après l'heure de début."
    }
  }
  if (f.semaines) {
    const nb = nombreDates(f)
    if (!nb) return "Choisis jusqu'à quelle date l'événement se répète."
    if (nb > NB_MAX_DATES) return `Un événement se répète ${NB_MAX_DATES} fois au maximum.`
    if (nombreDates({ semaines: f.semaines, dateDebut: f.dateDebut, jusquAu: fin }) > 1) {
      return "L'événement dure plus longtemps que l'intervalle choisi."
    }
  }
  return ''
}

// Formulaire -> corps de la requête POST /api/groupes/{id}/evenements.
export function corpsEvenement(f) {
  const corps = {
    type: f.type,
    date_debut: f.dateDebut,
    date_fin: f.dateFin && f.dateFin !== f.dateDebut ? f.dateFin : null,
    toute_journee: f.touteJournee,
    lieu: f.lieu?.trim() || null,
  }
  if (f.type === 'autre') corps.titre = f.titre.trim()
  if (!f.touteJournee) {
    corps.heure_debut = f.heureDebut
    corps.heure_fin = f.heureFin
  }
  if (f.semaines) {
    corps.semaines = f.semaines
    corps.jusqu_au = f.jusquAu
  }
  return corps
}

// Minuscules sans accents, pour la recherche : « Évènement » -> « evenement ».
export function normaliser(texte) {
  return (texte ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim()
}

// Tous les morceaux des répertoires du groupe, sans doublon (un morceau peut être dans
// plusieurs répertoires), avec le nom et l'id de ses répertoires.
export function catalogueMorceaux(repertoires) {
  const parId = new Map()
  for (const rep of repertoires) {
    for (const m of rep.morceaux) {
      const deja = parId.get(m.id_song)
      if (deja) {
        deja.repertoires.push(rep.nom_rep)
        deja.idsRep.push(rep.id_rep)
      } else {
        parId.set(m.id_song, {
          id_song: m.id_song,
          titre_song: m.titre_song,
          compositeur: m.compositeur,
          repertoires: [rep.nom_rep],
          idsRep: [rep.id_rep],
        })
      }
    }
  }
  return [...parId.values()].sort((a, b) => a.titre_song.localeCompare(b.titre_song, 'fr'))
}

// Filtre du catalogue : par répertoire, par texte (titre ou artiste), sans les morceaux exclus.
export function filtrerCatalogue(catalogue, { idRep = null, recherche = '', exclus = new Set() }) {
  const q = normaliser(recherche)
  return catalogue.filter(
    (m) =>
      !exclus.has(m.id_song) &&
      (idRep === null || m.idsRep.includes(idRep)) &&
      (!q || normaliser(`${m.titre_song} ${m.compositeur ?? ''}`).includes(q)),
  )
}

// Pour « Ajouter un répertoire » : combien de morceaux chaque répertoire ajouterait encore.
export function resumeRepertoires(repertoires, dansLaSetlist = new Set()) {
  return repertoires.map((r) => ({
    id_rep: r.id_rep,
    nom_rep: r.nom_rep,
    total: r.morceaux.length,
    restants: r.morceaux.filter((m) => !dansLaSetlist.has(m.id_song)).length,
  }))
}
