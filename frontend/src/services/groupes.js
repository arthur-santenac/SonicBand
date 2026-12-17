// Appels à l'API des groupes, membres et invitations (voir backend/groupes.py).
import { apiBlob, apiFetch } from '@/services/api'

export const groupesApi = {
  mesGroupes: (token) => apiFetch('/api/groupes', { token }),
  creer: (token, nom) => apiFetch('/api/groupes', { method: 'POST', body: { nom }, token }),
  detail: (token, idGrp) => apiFetch(`/api/groupes/${idGrp}`, { token }),
  // `champs` : { nom, description }
  modifier: (token, idGrp, champs) =>
    apiFetch(`/api/groupes/${idGrp}`, { method: 'PATCH', body: champs, token }),
  supprimer: (token, idGrp) => apiFetch(`/api/groupes/${idGrp}`, { method: 'DELETE', token }),
  quitter: (token, idGrp) => apiFetch(`/api/groupes/${idGrp}/quitter`, { method: 'POST', token }),

  // `url` : url_photo renvoyée par l'API. Renvoie l'image (Blob).
  photo: (token, url) => apiBlob(url, { token }),
  // `photo` : image (Blob ou File), déjà réduite par utils/photo.js.
  changerPhoto: (token, idGrp, photo) => {
    const body = new FormData()
    body.append('photo', photo, 'photo.jpg')
    return apiFetch(`/api/groupes/${idGrp}/photo`, { method: 'PUT', body, token })
  },
  retirerPhoto: (token, idGrp) =>
    apiFetch(`/api/groupes/${idGrp}/photo`, { method: 'DELETE', token }),

  membres: (token, idGrp) => apiFetch(`/api/groupes/${idGrp}/membres`, { token }),
  retirerMembre: (token, idGrp, idUser) =>
    apiFetch(`/api/groupes/${idGrp}/membres/${idUser}`, { method: 'DELETE', token }),
  changerRole: (token, idGrp, idUser, role) =>
    apiFetch(`/api/groupes/${idGrp}/membres/${idUser}`, {
      method: 'PATCH',
      body: { role },
      token,
    }),

  // Rôles de musicien (chant, batterie…) : chacun les siens, un admin ceux de tous.
  changerFonctions: (token, idGrp, idUser, fonctions) =>
    apiFetch(`/api/groupes/${idGrp}/membres/${idUser}/fonctions`, {
      method: 'PUT',
      body: { fonctions },
      token,
    }),

  inviter: (token, idGrp, email) =>
    apiFetch(`/api/groupes/${idGrp}/invitations`, { method: 'POST', body: { email }, token }),
  annulerInvitation: (token, idGrp, idInvit) =>
    apiFetch(`/api/groupes/${idGrp}/invitations/${idInvit}`, { method: 'DELETE', token }),

  mesInvitations: (token) => apiFetch('/api/invitations', { token }),
  accepter: (token, idInvit) =>
    apiFetch(`/api/invitations/${idInvit}/accepter`, { method: 'POST', token }),
  refuser: (token, idInvit) =>
    apiFetch(`/api/invitations/${idInvit}/refuser`, { method: 'POST', token }),
}
