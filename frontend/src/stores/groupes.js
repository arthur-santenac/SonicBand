// Mes groupes et ma boîte de réception, partagés entre l'accueil, l'aperçu et l'assistant.
import { ref } from 'vue'
import { defineStore } from 'pinia'
import { groupesApi } from '@/services/groupes'
import { useAuthStore } from '@/stores/auth'
import { viderPhotos } from '@/composables/photoGroupe'

const COULEURS = ['bg-blue', 'bg-purple', 'bg-green', 'bg-red']

// Couleur stable d'une pastille, dérivée d'un id (membre) ou d'un code public (groupe).
export function couleur(cle) {
  const n =
    typeof cle === 'string'
      ? [...cle].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 0)
      : Number(cle) || 0
  return COULEURS[n % COULEURS.length]
}

export function initiale(nom) {
  return (nom?.trim().charAt(0) || '?').toUpperCase()
}

export const useGroupesStore = defineStore('groupes', () => {
  const groupes = ref([])
  const invitations = ref([])
  const charge = ref(false)
  const erreur = ref('')

  const token = () => useAuthStore().token

  async function charger() {
    erreur.value = ''
    try {
      const [mesGroupes, mesInvitations] = await Promise.all([
        groupesApi.mesGroupes(token()),
        groupesApi.mesInvitations(token()),
      ])
      groupes.value = mesGroupes
      invitations.value = mesInvitations
      charge.value = true
    } catch (err) {
      erreur.value = err.message
    }
  }

  async function creer(nom) {
    const groupe = await groupesApi.creer(token(), nom)
    groupes.value.push(groupe)
    return groupe
  }

  function mettreAJour(groupe) {
    const i = groupes.value.findIndex((g) => g.code_grp === groupe.code_grp)
    if (i === -1) groupes.value.push(groupe)
    else groupes.value[i] = groupe
  }

  async function rafraichirGroupe(codeGrp) {
    mettreAJour(await groupesApi.detail(token(), codeGrp))
  }

  async function modifier(codeGrp, champs) {
    mettreAJour(await groupesApi.modifier(token(), codeGrp, champs))
  }

  async function changerPhoto(codeGrp, photo) {
    const groupe = await groupesApi.changerPhoto(token(), codeGrp, photo)
    mettreAJour(groupe)
    return groupe
  }

  async function retirerPhoto(codeGrp) {
    mettreAJour(await groupesApi.retirerPhoto(token(), codeGrp))
  }

  function oublier(codeGrp) {
    groupes.value = groupes.value.filter((g) => g.code_grp !== codeGrp)
  }

  async function supprimer(codeGrp) {
    await groupesApi.supprimer(token(), codeGrp)
    oublier(codeGrp)
  }

  async function quitter(codeGrp) {
    await groupesApi.quitter(token(), codeGrp)
    oublier(codeGrp)
  }

  async function accepter(invitation) {
    const groupe = await groupesApi.accepter(token(), invitation.id_invit)
    invitations.value = invitations.value.filter((i) => i.id_invit !== invitation.id_invit)
    mettreAJour(groupe)
    return groupe
  }

  async function refuser(invitation) {
    await groupesApi.refuser(token(), invitation.id_invit)
    invitations.value = invitations.value.filter((i) => i.id_invit !== invitation.id_invit)
  }

  // À la déconnexion, on oublie les données de l'utilisateur précédent.
  function vider() {
    groupes.value = []
    invitations.value = []
    charge.value = false
    viderPhotos()
  }

  return {
    groupes,
    invitations,
    charge,
    erreur,
    charger,
    creer,
    rafraichirGroupe,
    modifier,
    changerPhoto,
    retirerPhoto,
    supprimer,
    quitter,
    accepter,
    refuser,
    vider,
  }
})
