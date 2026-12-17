// Tableau de bord de l'accueil (voir backend/tableau_de_bord.py).
import { apiFetch } from '@/services/api'

export const tableauApi = {
  // { prochaines, a_repondre, a_apporter }, tous groupes confondus.
  lire: (token) => apiFetch('/api/tableau-de-bord', { token }),
}
