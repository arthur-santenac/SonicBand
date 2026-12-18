import { apiFetch } from '@/services/api'

export const equipementsApi = {
  duGroupe: (token, codeGrp) => apiFetch(`/api/groupes/${codeGrp}/equipements`, { token }),
  ajouterAuGroupe: (token, codeGrp, nomEquipement) =>
    apiFetch(`/api/groupes/${codeGrp}/equipements`, {
      method: 'POST',
      body: { nom_equipement: nomEquipement },
      token,
    }),
  retirerDuGroupe: (token, codeGrp, idEquipement, options) =>
    apiFetch(`/api/groupes/${codeGrp}/equipements/${idEquipement}`, {
      ...options,
      method: 'DELETE',
      token,
    }),
  personnels: (token) => apiFetch('/api/equipements/personnels', { token }),
  ajouterPersonnel: (token, nomEquipement) =>
    apiFetch('/api/equipements/personnels', {
      method: 'POST',
      body: { nom_equipement: nomEquipement },
      token,
    }),
  retirerPersonnel: (token, idEquipement, options) =>
    apiFetch(`/api/equipements/personnels/${idEquipement}`, {
      ...options,
      method: 'DELETE',
      token,
    }),
}
