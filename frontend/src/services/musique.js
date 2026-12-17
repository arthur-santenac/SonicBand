// Recherche de morceaux dans le catalogue d'Apple, par le serveur (voir backend/musique.py).
import { apiFetch } from '@/services/api'

export const musiqueApi = {
  // Renvoie [{ titre, artiste, album, duree, pochette, lien_apple }].
  rechercher: (token, texte) =>
    apiFetch(`/api/musique/recherche?q=${encodeURIComponent(texte)}`, { token }),
}
