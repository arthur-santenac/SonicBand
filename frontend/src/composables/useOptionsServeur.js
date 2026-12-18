// Fonctions facultatives configurées sur le serveur : { courriel, google_client_id }.
// `courriel` vaut null tant que la réponse n'est pas arrivée.
import { onMounted, ref } from 'vue'
import { authApi } from '@/services/auth'

export function useOptionsServeur() {
  const options = ref({ courriel: null, google_client_id: null })
  onMounted(async () => {
    try {
      options.value = await authApi.options()
    } catch {
      // serveur injoignable : ces fonctions restent masquées
    }
  })
  return options
}
