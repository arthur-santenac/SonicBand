// Appels à l'API des évènements d'un groupe (voir backend/evenements.py).
import { apiFetch } from '@/services/api'

export const evenementsApi = {
  aVenir: (token, idGrp) => apiFetch(`/api/groupes/${idGrp}/evenements`, { token }),
  creer: (token, idGrp, evenement) =>
    apiFetch(`/api/groupes/${idGrp}/evenements`, { method: 'POST', body: evenement, token }),
  supprimer: (token, idGrp, idEvent) =>
    apiFetch(`/api/groupes/${idGrp}/evenements/${idEvent}`, { method: 'DELETE', token }),
  repondre: (token, idGrp, idEvent, reponse) =>
    apiFetch(`/api/groupes/${idGrp}/evenements/${idEvent}/participation`, {
      method: 'PUT',
      body: { reponse },
      token,
    }),
}
