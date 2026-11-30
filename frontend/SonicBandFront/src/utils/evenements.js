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
]

export function libelleType(type) {
  return type === 'concert' ? 'Concert' : 'Répétition'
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
  return `${libelleType(prochain.type)} ${jour}. ${date.getDate()} ${MOIS[date.getMonth()]}`
}

// Liste de noms pour l'infobulle d'un compteur : « Paul, Arthur » ou « Personne ».
export function listeNoms(musiciens) {
  return musiciens.length ? musiciens.map((m) => m.nom_user).join(', ') : 'Personne'
}

// Vérifie le formulaire « Fixer une date » avant l'envoi. Renvoie un message, ou '' si tout va bien.
export function erreurFormulaire(f, aujourdHui) {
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
  if (!f.touteJournee) {
    corps.heure_debut = f.heureDebut
    corps.heure_fin = f.heureFin
  }
  return corps
}
