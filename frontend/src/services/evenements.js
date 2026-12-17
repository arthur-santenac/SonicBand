// Appels à l'API des évènements d'un groupe (voir backend/evenements.py).
import { apiFetch } from '@/services/api'

const url = (idGrp, idEvent = '', suite = '') =>
  `/api/groupes/${idGrp}/evenements${idEvent !== '' ? `/${idEvent}` : ''}${suite}`

export const evenementsApi = {
  aVenir: (token, idGrp) => apiFetch(url(idGrp), { token }),
  detail: (token, idGrp, idEvent) => apiFetch(url(idGrp, idEvent), { token }),
  creer: (token, idGrp, evenement) =>
    apiFetch(url(idGrp), { method: 'POST', body: evenement, token }),
  // Modification partielle : horaires, heure d'arrivée, lieu ou nom.
  modifier: (token, idGrp, idEvent, champs) =>
    apiFetch(url(idGrp, idEvent), { method: 'PATCH', body: champs, token }),
  // `suivants` : aussi les dates suivantes d'un évènement récurrent.
  supprimer: (token, idGrp, idEvent, suivants = false) =>
    apiFetch(url(idGrp, idEvent, suivants ? '?suivants=true' : ''), { method: 'DELETE', token }),
  // `reponse` : present, peut_etre ou absent. Sans commentaire, le serveur garde l'ancien.
  repondre: (token, idGrp, idEvent, reponse, commentaire) =>
    apiFetch(url(idGrp, idEvent, '/participation'), {
      method: 'PUT',
      body: { reponse, commentaire },
      token,
    }),

  // Relance ceux qui n'ont pas répondu. Renvoie { nb_relances }.
  relancer: (token, idGrp, idEvent) =>
    apiFetch(url(idGrp, idEvent, '/relance'), { method: 'POST', token }),

  // Infos pratiques libres : un titre et une description.
  ajouterInfo: (token, idGrp, idEvent, info) =>
    apiFetch(url(idGrp, idEvent, '/infos'), { method: 'POST', body: info, token }),
  modifierInfo: (token, idGrp, idEvent, idInfo, info) =>
    apiFetch(url(idGrp, idEvent, `/infos/${idInfo}`), { method: 'PUT', body: info, token }),
  supprimerInfo: (token, idGrp, idEvent, idInfo, options) =>
    apiFetch(url(idGrp, idEvent, `/infos/${idInfo}`), { ...options, method: 'DELETE', token }),

  setlist: (token, idGrp, idEvent) => apiFetch(url(idGrp, idEvent, '/setlist'), { token }),
  ajouterMorceau: (token, idGrp, idEvent, idSong) =>
    apiFetch(url(idGrp, idEvent, '/setlist'), {
      method: 'POST',
      body: { id_song: idSong },
      token,
    }),
  // Ajoute d'un coup tous les morceaux d'un répertoire.
  ajouterRepertoire: (token, idGrp, idEvent, idRep) =>
    apiFetch(url(idGrp, idEvent, `/setlist/repertoires/${idRep}`), { method: 'POST', token }),
  viderSetlist: (token, idGrp, idEvent) =>
    apiFetch(url(idGrp, idEvent, '/setlist'), { method: 'DELETE', token }),
  ordonnerSetlist: (token, idGrp, idEvent, ordre) =>
    apiFetch(url(idGrp, idEvent, '/setlist'), { method: 'PUT', body: { ordre }, token }),
  retirerMorceau: (token, idGrp, idEvent, idSong) =>
    apiFetch(url(idGrp, idEvent, `/setlist/${idSong}`), { method: 'DELETE', token }),

  materiel: (token, idGrp, idEvent) => apiFetch(url(idGrp, idEvent, '/materiel'), { token }),
  ajouterMateriel: (token, idGrp, idEvent, idEquipement) =>
    apiFetch(url(idGrp, idEvent, '/materiel'), {
      method: 'POST',
      body: { id_equipement: idEquipement },
      token,
    }),
  // `champs` : { charge } ou { apporte_par: id_user | null }.
  cocherMateriel: (token, idGrp, idEvent, idEquipement, champs) =>
    apiFetch(url(idGrp, idEvent, `/materiel/${idEquipement}`), {
      method: 'PATCH',
      body: champs,
      token,
    }),
  retirerMateriel: (token, idGrp, idEvent, idEquipement) =>
    apiFetch(url(idGrp, idEvent, `/materiel/${idEquipement}`), { method: 'DELETE', token }),
}
