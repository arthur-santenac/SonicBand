import { apiBlob, apiFetch } from '@/services/api'

const morceauUrl = (codeGrp, idRep, idSong) =>
  `/api/groupes/${codeGrp}/repertoires/${idRep}/morceaux/${idSong}`

export const repertoiresApi = {
  lister: (token, codeGrp) => apiFetch(`/api/groupes/${codeGrp}/repertoires`, { token }),
  creer: (token, codeGrp, nomRep) =>
    apiFetch(`/api/groupes/${codeGrp}/repertoires`, {
      method: 'POST',
      body: { nom_rep: nomRep },
      token,
    }),
  ajouterMorceau: (token, codeGrp, idRep, morceau) =>
    apiFetch(`/api/groupes/${codeGrp}/repertoires/${idRep}/morceaux`, {
      method: 'POST',
      body: morceau,
      token,
    }),
  renommer: (token, codeGrp, idRep, nomRep) =>
    apiFetch(`/api/groupes/${codeGrp}/repertoires/${idRep}`, {
      method: 'PATCH',
      body: { nom_rep: nomRep },
      token,
    }),
  supprimer: (token, codeGrp, idRep) =>
    apiFetch(`/api/groupes/${codeGrp}/repertoires/${idRep}`, { method: 'DELETE', token }),
  // `champs` : ceux à modifier seulement. La durée est en secondes, ou null.
  modifierMorceau: (token, codeGrp, idRep, idSong, champs) =>
    apiFetch(morceauUrl(codeGrp, idRep, idSong), { method: 'PATCH', body: champs, token }),
  retirerMorceau: (token, codeGrp, idRep, idSong, options) =>
    apiFetch(morceauUrl(codeGrp, idRep, idSong), {
      ...options,
      method: 'DELETE',
      token,
    }),
  // Ajoute un morceau déjà présent dans un autre répertoire du groupe.
  reutiliserMorceau: (token, codeGrp, idRep, idSong) =>
    apiFetch(morceauUrl(codeGrp, idRep, idSong), { method: 'POST', token }),
  ajouterPiecesJointes: (token, codeGrp, idRep, idSong, fichiers) => {
    const body = new FormData()
    for (const fichier of fichiers) body.append('fichiers', fichier)
    return apiFetch(`${morceauUrl(codeGrp, idRep, idSong)}/pieces-jointes`, {
      method: 'POST',
      body,
      token,
    })
  },
  telechargerPieceJointe: (token, codeGrp, idRep, idSong, idPj) =>
    apiBlob(`${morceauUrl(codeGrp, idRep, idSong)}/pieces-jointes/${idPj}`, { token }),
  supprimerPieceJointe: (token, codeGrp, idRep, idSong, idPj, options) =>
    apiFetch(`${morceauUrl(codeGrp, idRep, idSong)}/pieces-jointes/${idPj}`, {
      ...options,
      method: 'DELETE',
      token,
    }),
}
