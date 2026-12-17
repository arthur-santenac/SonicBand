// Export calendrier et lien d'abonnement (voir backend/calendrier.py).
import { apiBlob, apiFetch, urlAbsolue } from '@/services/api'

export const calendrierApi = {
  telecharger: (token) => apiBlob('/api/auth/calendrier.ics', { token }),
  // Renvoie l'adresse complète du nouveau lien ; l'ancien ne marche plus.
  creerLien: async (token) => {
    const { chemin } = await apiFetch('/api/auth/calendrier', { method: 'POST', token })
    return urlAbsolue(chemin)
  },
  supprimerLien: (token) => apiFetch('/api/auth/calendrier', { method: 'DELETE', token }),
}
