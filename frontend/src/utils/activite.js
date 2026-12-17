// Phrases du journal d'activité d'un groupe (voir backend/activite.py).

const PHRASES = {
  evenement_cree: (c) => `a fixé « ${c} »`,
  evenement_modifie: (c) => `a modifié « ${c} »`,
  evenement_supprime: (c) => `a supprimé « ${c} »`,
  infos_modifiees: (c) => `a modifié les infos pratiques de « ${c} »`,
  setlist_modifiee: (c) => `a modifié la setlist de « ${c} »`,
  materiel_modifie: (c) => `a mis à jour le matériel de « ${c} »`,
  repertoire_cree: (c) => `a créé le répertoire « ${c} »`,
  repertoire_renomme: (c) => `a renommé un répertoire en « ${c} »`,
  repertoire_supprime: (c) => `a supprimé le répertoire « ${c} »`,
  morceau_ajoute: (c) => `a ajouté ${c}`,
  morceau_modifie: (c) => `a modifié « ${c} »`,
  morceau_retire: (c) => `a retiré ${c}`,
  fichiers_modifies: (c) => `a changé les pièces jointes de « ${c} »`,
  equipement_ajoute: (c) => `a ajouté « ${c} » au matériel du groupe`,
  equipement_retire: (c) => `a retiré « ${c} » du matériel du groupe`,
  groupe_modifie: () => 'a modifié le nom ou la description du groupe',
  photo_modifiee: () => 'a changé la photo du groupe',
  photo_retiree: () => 'a retiré la photo du groupe',
  membre_invite: (c) => `a invité ${c}`,
  invitation_annulee: (c) => `a annulé l'invitation de ${c}`,
  membre_rejoint: () => 'a rejoint le groupe',
  membre_parti: () => 'a quitté le groupe',
  membre_retire: (c) => `a retiré ${c} du groupe`,
  admin_nomme: (c) => `a nommé ${c} admin`,
  admin_retire: (c) => `a retiré le rôle d'admin à ${c}`,
}

export function phraseActivite(a) {
  const auteur = a.auteur ?? 'Un ancien membre'
  const phrase = PHRASES[a.action]
  return `${auteur} ${phrase ? phrase(a.cible ?? '') : 'a fait une modification'}`
}

const jour = (d) => d.toDateString()

// « Aujourd'hui », « Hier » ou « lundi 14 décembre », pour regrouper le journal par jour.
export function libelleJour(date, maintenant = new Date()) {
  const d = new Date(date)
  const hier = new Date(maintenant)
  hier.setDate(hier.getDate() - 1)
  if (jour(d) === jour(maintenant)) return "Aujourd'hui"
  if (jour(d) === jour(hier)) return 'Hier'
  const texte = d.toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })
  return texte.charAt(0).toUpperCase() + texte.slice(1)
}

export const libelleHeureActivite = (date) =>
  new Date(date).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })

// [{ jour, activites }] dans l'ordre de la liste.
export function parJour(activites, maintenant = new Date()) {
  const groupes = []
  for (const a of activites) {
    const libelle = libelleJour(a.date, maintenant)
    if (groupes.at(-1)?.jour !== libelle) groupes.push({ jour: libelle, activites: [] })
    groupes.at(-1).activites.push(a)
  }
  return groupes
}
