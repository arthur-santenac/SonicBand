// Journal d'activité d'un groupe (voir backend/activite.py).
import { apiFetch } from '@/services/api'

export const activiteApi = {
  lister: (token, idGrp, decalage = 0) =>
    apiFetch(`/api/groupes/${idGrp}/activites?decalage=${decalage}`, { token }),
}
