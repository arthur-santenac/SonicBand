// Affichage de la photo d'un groupe.
//
// La photo est protégée par le jeton de connexion : une balise <img> ne peut pas
// l'envoyer. On la télécharge donc avec le jeton, puis on l'affiche via une
// adresse locale (blob:). Chaque photo n'est téléchargée qu'une fois : son
// adresse change quand un admin la remplace.
import { ref, watch, toValue } from 'vue'
import { groupesApi } from '@/services/groupes'
import { useAuthStore } from '@/stores/auth'

const cache = new Map() // url de l'API -> Promise<adresse blob:>

function charger(url, token) {
  if (!cache.has(url)) {
    const promesse = groupesApi.photo(token, url).then((blob) => URL.createObjectURL(blob))
    // En cas d'échec, on retentera au prochain affichage.
    promesse.catch(() => cache.delete(url))
    cache.set(url, promesse)
  }
  return cache.get(url)
}

// À la déconnexion : on libère les images de l'utilisateur précédent.
export function viderPhotos() {
  for (const promesse of cache.values()) {
    promesse.then((adresse) => URL.revokeObjectURL(adresse)).catch(() => {})
  }
  cache.clear()
}

// `url` : url_photo renvoyée par l'API (ou null). Renvoie l'adresse à mettre dans <img>.
export function usePhotoGroupe(url) {
  const src = ref(null)
  const auth = useAuthStore()
  watch(
    () => toValue(url),
    async (u) => {
      src.value = null
      if (!u || !auth.token) return
      try {
        const adresse = await charger(u, auth.token)
        if (toValue(url) === u) src.value = adresse
      } catch {
        // Photo indisponible : on garde l'initiale.
      }
    },
    { immediate: true },
  )
  return src
}
