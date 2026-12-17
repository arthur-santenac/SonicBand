// Pièces jointes d'un morceau : limites, vérification et affichage.

// Mêmes limites que le backend (backend/repertoires.py).
export const TAILLE_MAX_MO = 10
export const NB_MAX_PJ = 10

// « 2 Ko », « 3,4 Mo »
export function tailleLisible(octets) {
  if (octets < 1024) return `${octets} o`
  if (octets < 1024 * 1024) return `${Math.round(octets / 1024)} Ko`
  return `${(octets / (1024 * 1024)).toFixed(1).replace('.', ',')} Mo`
}

export function iconeFichier(pj) {
  const type = pj.type_mime || ''
  const nom = (pj.nom_fichier || '').toLowerCase()
  if (type.startsWith('audio/')) return '🎵'
  if (type.startsWith('video/')) return '🎬'
  if (type.startsWith('image/')) return '🖼️'
  if (type === 'application/pdf' || nom.endsWith('.pdf')) return '📄'
  return '📎'
}

// Vérifie les fichiers côté navigateur avant l'envoi ; renvoie un message d'erreur ou ''.
export function verifierFichiers(fichiers, deja = 0) {
  if (deja + fichiers.length > NB_MAX_PJ) {
    return `Un morceau peut avoir au plus ${NB_MAX_PJ} pièces jointes.`
  }
  const tropGros = fichiers.find((f) => f.size > TAILLE_MAX_MO * 1024 * 1024)
  if (tropGros) return `« ${tropGros.name} » dépasse ${TAILLE_MAX_MO} Mo.`
  const vide = fichiers.find((f) => f.size === 0)
  if (vide) return `« ${vide.name} » est vide.`
  return ''
}

// Propose au navigateur d'enregistrer un contenu déjà téléchargé.
export function enregistrerFichier(blob, nom) {
  const url = URL.createObjectURL(blob)
  const lien = document.createElement('a')
  lien.href = url
  lien.download = nom
  document.body.appendChild(lien)
  lien.click()
  lien.remove()
  setTimeout(() => URL.revokeObjectURL(url), 10_000)
}
