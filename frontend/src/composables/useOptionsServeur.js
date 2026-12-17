// Fonctions facultatives configurées sur le serveur : { courriel, google_client_id }.
import { onMounted, ref } from 'vue'
import { authApi } from '@/services/auth'

export function useOptionsServeur() {
  const options = ref({ courriel: false, google_client_id: null })
  onMounted(async () => {
    try {
      options.value = await authApi.options()
    } catch {
      // serveur injoignable : ces fonctions restent masquées
    }
  })
  return options
}
