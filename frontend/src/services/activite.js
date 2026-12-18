// Journal d'activité d'un groupe (voir backend/activite.py).
import { apiFetch } from '@/services/api'

export const activiteApi = {
  lister: (token, codeGrp, decalage = 0) =>
    apiFetch(`/api/groupes/${codeGrp}/activites?decalage=${decalage}`, { token }),
}
