// Morceaux du groupe dont le titre ressemble à celui que l'on saisit : sans tenir compte des
// accents, des majuscules, de la ponctuation ni de quelques fautes de frappe.
import { normaliser } from '@/utils/evenements'

// En dessous, deux titres sont trop différents pour être proposés.
export const SEUIL_PROPOSITION = 0.7
// Au-dessus, c'est sans doute le même morceau : on le signale.
export const SEUIL_DOUBLON = 0.85

const simplifier = (titre) =>
  normaliser(titre)
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim()

// Nombre de lettres à changer, ajouter ou retirer pour passer de a à b (Levenshtein).
export function distance(a, b) {
  let precedente = Array.from({ length: b.length + 1 }, (_, j) => j)
  for (let i = 1; i <= a.length; i++) {
    const ligne = [i]
    for (let j = 1; j <= b.length; j++) {
      const cout = a[i - 1] === b[j - 1] ? 0 : 1
      ligne[j] = Math.min(precedente[j] + 1, ligne[j - 1] + 1, precedente[j - 1] + cout)
    }
    precedente = ligne
  }
  return precedente[b.length]
}

// Ressemblance de 0 (rien à voir) à 1 (même titre). Le début d'un titre compte aussi :
// « smells like » ressemble à « Smells Like Teen Spirit ».
export function ressemblance(saisie, titre) {
  const a = simplifier(saisie)
  const b = simplifier(titre)
  if (!a || !b) return 0
  if (a === b) return 1
  const entier = 1 - distance(a, b) / Math.max(a.length, b.length)
  const debut = a.length >= 4 ? 1 - distance(a, b.slice(0, a.length)) / a.length : 0
  return Math.max(entier, debut * 0.9)
}

// Les morceaux du catalogue les plus ressemblants, du plus proche au moins proche.
export function morceauxSemblables(saisie, catalogue, max = 3) {
  if (simplifier(saisie).length < 3) return []
  return catalogue
    .map((morceau) => ({ morceau, score: ressemblance(saisie, morceau.titre_song) }))
    .filter(({ score }) => score >= SEUIL_PROPOSITION)
    .sort((x, y) => y.score - x.score)
    .slice(0, max)
}
