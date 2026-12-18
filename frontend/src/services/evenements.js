// Appels à l'API des évènements d'un groupe (voir backend/evenements.py).
import { apiFetch } from '@/services/api'

const url = (codeGrp, codeEvent = '', suite = '') =>
  `/api/groupes/${codeGrp}/evenements${codeEvent !== '' ? `/${codeEvent}` : ''}${suite}`

export const evenementsApi = {
  aVenir: (token, codeGrp) => apiFetch(url(codeGrp), { token }),
  detail: (token, codeGrp, codeEvent) => apiFetch(url(codeGrp, codeEvent), { token }),
  creer: (token, codeGrp, evenement) =>
    apiFetch(url(codeGrp), { method: 'POST', body: evenement, token }),
  // Modification partielle : horaires, heure d'arrivée, lieu ou nom.
  modifier: (token, codeGrp, codeEvent, champs) =>
    apiFetch(url(codeGrp, codeEvent), { method: 'PATCH', body: champs, token }),
  // `suivants` : aussi les dates suivantes d'un évènement récurrent.
  supprimer: (token, codeGrp, codeEvent, suivants = false) =>
    apiFetch(url(codeGrp, codeEvent, suivants ? '?suivants=true' : ''), {
      method: 'DELETE',
      token,
    }),
  // `reponse` : present ou absent. Sans commentaire, le serveur garde l'ancien.
  repondre: (token, codeGrp, codeEvent, reponse, commentaire) =>
    apiFetch(url(codeGrp, codeEvent, '/participation'), {
      method: 'PUT',
      body: { reponse, commentaire },
      token,
    }),

  // Relance ceux qui n'ont pas répondu. Renvoie { nb_relances }.
  relancer: (token, codeGrp, codeEvent) =>
    apiFetch(url(codeGrp, codeEvent, '/relance'), { method: 'POST', token }),

  // Infos pratiques libres : un titre et une description.
  ajouterInfo: (token, codeGrp, codeEvent, info) =>
    apiFetch(url(codeGrp, codeEvent, '/infos'), { method: 'POST', body: info, token }),
  modifierInfo: (token, codeGrp, codeEvent, idInfo, info) =>
    apiFetch(url(codeGrp, codeEvent, `/infos/${idInfo}`), { method: 'PUT', body: info, token }),
  supprimerInfo: (token, codeGrp, codeEvent, idInfo, options) =>
    apiFetch(url(codeGrp, codeEvent, `/infos/${idInfo}`), { ...options, method: 'DELETE', token }),

  setlist: (token, codeGrp, codeEvent) => apiFetch(url(codeGrp, codeEvent, '/setlist'), { token }),
  ajouterMorceau: (token, codeGrp, codeEvent, idSong) =>
    apiFetch(url(codeGrp, codeEvent, '/setlist'), {
      method: 'POST',
      body: { id_song: idSong },
      token,
    }),
  // Ajoute d'un coup tous les morceaux d'un répertoire.
  ajouterRepertoire: (token, codeGrp, codeEvent, idRep) =>
    apiFetch(url(codeGrp, codeEvent, `/setlist/repertoires/${idRep}`), { method: 'POST', token }),
  viderSetlist: (token, codeGrp, codeEvent) =>
    apiFetch(url(codeGrp, codeEvent, '/setlist'), { method: 'DELETE', token }),
  ordonnerSetlist: (token, codeGrp, codeEvent, ordre) =>
    apiFetch(url(codeGrp, codeEvent, '/setlist'), { method: 'PUT', body: { ordre }, token }),
  retirerMorceau: (token, codeGrp, codeEvent, idSong) =>
    apiFetch(url(codeGrp, codeEvent, `/setlist/${idSong}`), { method: 'DELETE', token }),

  materiel: (token, codeGrp, codeEvent) =>
    apiFetch(url(codeGrp, codeEvent, '/materiel'), { token }),
  ajouterMateriel: (token, codeGrp, codeEvent, idEquipement) =>
    apiFetch(url(codeGrp, codeEvent, '/materiel'), {
      method: 'POST',
      body: { id_equipement: idEquipement },
      token,
    }),
  // `champs` : { charge } ou { apporte_par: id_user | null }.
  cocherMateriel: (token, codeGrp, codeEvent, idEquipement, champs) =>
    apiFetch(url(codeGrp, codeEvent, `/materiel/${idEquipement}`), {
      method: 'PATCH',
      body: champs,
      token,
    }),
  retirerMateriel: (token, codeGrp, codeEvent, idEquipement) =>
    apiFetch(url(codeGrp, codeEvent, `/materiel/${idEquipement}`), { method: 'DELETE', token }),
}
