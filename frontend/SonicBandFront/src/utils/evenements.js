// Affichage des évènements (répétitions et concerts) de l'aperçu d'un groupe.
import { JOURS_COURTS, parseIso, versMinutes, formatMinutes } from '@/utils/semaine'

const MOIS = [
  'janv',
  'févr',
  'mars',
  'avr',
  'mai',
  'juin',
  'juil',
  'août',
  'sept',
  'oct',
  'nov',
  'déc',
]

export const TYPES_EVENEMENT = [
  { id: 'repetition', libelle: 'Répétition' },
  { id: 'concert', libelle: 'Concert' },
  { id: 'autre', libelle: 'Autre' },
]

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
const JOURS = ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi']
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
  const j = JOURS[date.getDay()]
  return `${j.charAt(0).toUpperCase()}${j.slice(1)} ${date.getDate()} ${MOIS_LONGS[date.getMonth()]}`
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
  return `${JOURS_COURTS[(date.getDay() + 6) % 7]} ${date.getDate()} ${MOIS[date.getMonth()]}`
}

// « Ven 13 nov », ou « Sam 14 – Dim 15 nov » sur plusieurs jours.
export function libelleJours(ev) {
  const debut = parseIso(ev.date_debut)
  if (!ev.date_fin || ev.date_fin === ev.date_debut) return jourCourt(debut)
  const fin = parseIso(ev.date_fin)
  if (debut.getMonth() === fin.getMonth() && debut.getFullYear() === fin.getFullYear()) {
    return `${JOURS_COURTS[(debut.getDay() + 6) % 7]} ${debut.getDate()} – ${jourCourt(fin)}`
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
  const jour = JOURS_COURTS[(date.getDay() + 6) % 7].toLowerCase()
  return `${libelleType(prochain.type, prochain.titre)} ${jour}. ${date.getDate()} ${MOIS[date.getMonth()]}`
}

// Liste de noms pour l'infobulle d'un compteur : « Paul, Arthur » ou « Personne ».
export function listeNoms(musiciens) {
  return musiciens.length ? musiciens.map((m) => m.nom_user).join(', ') : 'Personne'
}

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
