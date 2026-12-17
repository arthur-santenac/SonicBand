// Demande de confirmation, affichée par ConfirmationModale (placée une fois dans AppLayout).
//
//   if (!(await confirmer({ titre: 'Retirer Arthur ?', bouton: 'Retirer' }))) return
import { shallowRef } from 'vue'

// { titre, texte, bouton, repondre } tant qu'une question est posée, sinon null.
export const demande = shallowRef(null)

export function confirmer({ titre, texte = '', bouton = 'Supprimer' }) {
  demande.value?.repondre(false)
  return new Promise((resolve) => {
    demande.value = {
      titre,
      texte,
      bouton,
      repondre(reponse) {
        demande.value = null
        resolve(reponse)
      },
    }
  })
}
