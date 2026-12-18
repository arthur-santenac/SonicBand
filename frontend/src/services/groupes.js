// Appels à l'API des groupes, membres et invitations (voir backend/groupes.py).
import { apiBlob, apiFetch } from '@/services/api'

export const groupesApi = {
  mesGroupes: (token) => apiFetch('/api/groupes', { token }),
  creer: (token, nom) => apiFetch('/api/groupes', { method: 'POST', body: { nom }, token }),
  detail: (token, codeGrp) => apiFetch(`/api/groupes/${codeGrp}`, { token }),
  // `champs` : { nom, description }
  modifier: (token, codeGrp, champs) =>
    apiFetch(`/api/groupes/${codeGrp}`, { method: 'PATCH', body: champs, token }),
  supprimer: (token, codeGrp) => apiFetch(`/api/groupes/${codeGrp}`, { method: 'DELETE', token }),
  quitter: (token, codeGrp) =>
    apiFetch(`/api/groupes/${codeGrp}/quitter`, { method: 'POST', token }),

  // `url` : url_photo renvoyée par l'API. Renvoie l'image (Blob).
  photo: (token, url) => apiBlob(url, { token }),
  // `photo` : image (Blob ou File), déjà réduite par utils/photo.js.
  changerPhoto: (token, codeGrp, photo) => {
    const body = new FormData()
    body.append('photo', photo, 'photo.jpg')
    return apiFetch(`/api/groupes/${codeGrp}/photo`, { method: 'PUT', body, token })
  },
  retirerPhoto: (token, codeGrp) =>
    apiFetch(`/api/groupes/${codeGrp}/photo`, { method: 'DELETE', token }),

  membres: (token, codeGrp) => apiFetch(`/api/groupes/${codeGrp}/membres`, { token }),
  retirerMembre: (token, codeGrp, idUser) =>
    apiFetch(`/api/groupes/${codeGrp}/membres/${idUser}`, { method: 'DELETE', token }),
  changerRole: (token, codeGrp, idUser, role) =>
    apiFetch(`/api/groupes/${codeGrp}/membres/${idUser}`, {
      method: 'PATCH',
      body: { role },
      token,
    }),

  // Rôles de musicien (chant, batterie…) : chacun les siens, un admin ceux de tous.
  changerFonctions: (token, codeGrp, idUser, fonctions) =>
    apiFetch(`/api/groupes/${codeGrp}/membres/${idUser}/fonctions`, {
      method: 'PUT',
      body: { fonctions },
      token,
    }),

  inviter: (token, codeGrp, email) =>
    apiFetch(`/api/groupes/${codeGrp}/invitations`, { method: 'POST', body: { email }, token }),
  annulerInvitation: (token, codeGrp, idInvit) =>
    apiFetch(`/api/groupes/${codeGrp}/invitations/${idInvit}`, { method: 'DELETE', token }),

  mesInvitations: (token) => apiFetch('/api/invitations', { token }),
  accepter: (token, idInvit) =>
    apiFetch(`/api/invitations/${idInvit}/accepter`, { method: 'POST', token }),
  refuser: (token, idInvit) =>
    apiFetch(`/api/invitations/${idInvit}/refuser`, { method: 'POST', token }),
}
