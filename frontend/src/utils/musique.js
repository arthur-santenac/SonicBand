// Liens d'écoute d'un morceau, dans l'ordre de la plateforme préférée de l'utilisateur.

export const PLATEFORMES = [
  { id: 'youtube', libelle: 'YouTube', champ: 'lien_youtube' },
  { id: 'spotify', libelle: 'Spotify', champ: 'lien_spotify' },
  { id: 'apple', libelle: 'Apple Music', champ: 'lien_apple' },
]

const RECHERCHE = {
  youtube: (q) => `https://www.youtube.com/results?search_query=${q}`,
  spotify: (q) => `https://open.spotify.com/search/${q}`,
  apple: (q) => `https://music.apple.com/fr/search?term=${q}`,
}

// Nom lisible du site d'un lien saisi à la main (YouTube, Deezer…).
export function libelleLien(url) {
  try {
    const hote = new URL(url).hostname.replace(/^www\./, '')
    if (hote.includes('youtu')) return 'YouTube'
    if (hote.includes('spotify')) return 'Spotify'
    if (hote.includes('apple')) return 'Apple Music'
    if (hote.includes('deezer')) return 'Deezer'
    if (hote.includes('soundcloud')) return 'SoundCloud'
    return hote
  } catch {
    return 'Lien'
  }
}

const ordre = (preferee) =>
  [...PLATEFORMES].sort((a, b) => (b.id === preferee) - (a.id === preferee))

// [{ libelle, url }] des liens du morceau, la plateforme préférée d'abord.
export function liensEcoute(morceau, preferee) {
  return ordre(preferee)
    .filter((p) => /^https?:\/\//i.test(morceau[p.champ] ?? ''))
    .map((p) => ({ libelle: libelleLien(morceau[p.champ]), url: morceau[p.champ] }))
}

// Sans lien : la recherche du morceau sur la plateforme préférée (YouTube par défaut).
export function rechercheEcoute(morceau, preferee) {
  const plateforme = PLATEFORMES.find((p) => p.id === preferee) ?? PLATEFORMES[0]
  const texte = [morceau.titre_song, morceau.compositeur].filter(Boolean).join(' ')
  return { libelle: plateforme.libelle, url: RECHERCHE[plateforme.id](encodeURIComponent(texte)) }
}
