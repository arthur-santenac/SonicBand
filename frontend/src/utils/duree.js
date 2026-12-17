// Durées des morceaux, en secondes côté serveur et « mm:ss » à l'écran.
export const DUREE_MAX = 99 * 60 + 59 // même limite que le serveur

// 225 -> « 3:45 », 4350 -> « 1:12:30 »
export function formatDuree(secondes) {
  const deux = (n) => String(n).padStart(2, '0')
  const h = Math.floor(secondes / 3600)
  const min = Math.floor((secondes % 3600) / 60)
  const s = deux(secondes % 60)
  return h ? `${h}:${deux(min)}:${s}` : `${min}:${s}`
}

// « 3:45 » -> 225, « 4 » -> 240 (minutes), vide -> null, incompréhensible -> undefined
export function lireDuree(texte) {
  const propre = (texte ?? '').trim()
  if (!propre) return null
  const m = propre.match(/^(\d{1,2})(?:[:.h' ]([0-5]\d))?$/)
  const secondes = m ? Number(m[1]) * 60 + Number(m[2] ?? 0) : 0
  return secondes > 0 ? secondes : undefined
}

export const ERREUR_DUREE = 'Écris la durée en minutes et secondes, par exemple 3:45.'

// Bilan d'une setlist. `visee` en minutes, ou null.
export function bilanSetlist(morceaux, visee) {
  const total = morceaux.reduce((somme, m) => somme + (m.duree ?? 0), 0)
  return {
    total,
    sansDuree: morceaux.filter((m) => !m.duree).length,
    depassement: visee ? Math.max(0, total - visee * 60) : 0,
  }
}
