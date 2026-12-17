import { apiBlob, apiFetch } from '@/services/api'

const morceauUrl = (idGrp, idRep, idSong) =>
  `/api/groupes/${idGrp}/repertoires/${idRep}/morceaux/${idSong}`

export const repertoiresApi = {
  lister: (token, idGrp) => apiFetch(`/api/groupes/${idGrp}/repertoires`, { token }),
  creer: (token, idGrp, nomRep) =>
    apiFetch(`/api/groupes/${idGrp}/repertoires`, {
      method: 'POST',
      body: { nom_rep: nomRep },
      token,
    }),
  ajouterMorceau: (token, idGrp, idRep, morceau) =>
    apiFetch(`/api/groupes/${idGrp}/repertoires/${idRep}/morceaux`, {
      method: 'POST',
      body: morceau,
      token,
    }),
  renommer: (token, idGrp, idRep, nomRep) =>
    apiFetch(`/api/groupes/${idGrp}/repertoires/${idRep}`, {
      method: 'PATCH',
      body: { nom_rep: nomRep },
      token,
    }),
  supprimer: (token, idGrp, idRep) =>
    apiFetch(`/api/groupes/${idGrp}/repertoires/${idRep}`, { method: 'DELETE', token }),
  // `champs` : ceux à modifier seulement. La durée est en secondes, ou null.
  modifierMorceau: (token, idGrp, idRep, idSong, champs) =>
    apiFetch(morceauUrl(idGrp, idRep, idSong), { method: 'PATCH', body: champs, token }),
  retirerMorceau: (token, idGrp, idRep, idSong, options) =>
    apiFetch(morceauUrl(idGrp, idRep, idSong), {
      ...options,
      method: 'DELETE',
      token,
    }),
  // Ajoute un morceau déjà présent dans un autre répertoire du groupe.
  reutiliserMorceau: (token, idGrp, idRep, idSong) =>
    apiFetch(morceauUrl(idGrp, idRep, idSong), { method: 'POST', token }),
  ajouterPiecesJointes: (token, idGrp, idRep, idSong, fichiers) => {
    const body = new FormData()
    for (const fichier of fichiers) body.append('fichiers', fichier)
    return apiFetch(`${morceauUrl(idGrp, idRep, idSong)}/pieces-jointes`, {
      method: 'POST',
      body,
      token,
    })
  },
  telechargerPieceJointe: (token, idGrp, idRep, idSong, idPj) =>
    apiBlob(`${morceauUrl(idGrp, idRep, idSong)}/pieces-jointes/${idPj}`, { token }),
  supprimerPieceJointe: (token, idGrp, idRep, idSong, idPj, options) =>
    apiFetch(`${morceauUrl(idGrp, idRep, idSong)}/pieces-jointes/${idPj}`, {
      ...options,
      method: 'DELETE',
      token,
    }),
}
