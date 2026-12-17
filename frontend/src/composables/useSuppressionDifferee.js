// Suppression que l'on peut annuler : l'élément est masqué, et la requête ne part qu'après
// quelques secondes. BarreAnnuler (placée une fois dans AppLayout) affiche « Annuler ».
//
//   const { masque, supprimerPlusTard } = useSuppressionDifferee()
//   liste.filter((x) => !masque(`info-${x.id}`))
//   supprimerPlusTard({
//     cle: `info-${x.id}`,
//     texte: 'Info retirée.',
//     envoyer: (options) => api.supprimer(token, x.id, options),
//     apres: () => retirerDeLaListe(x),   // la suppression a réussi
//   })
//
// Un rechargement peut renvoyer l'élément tant que la requête n'est pas partie : c'est le
// masque qui le cache, pas la liste. `options` ({ keepalive }) est à passer à l'API, pour que
// la requête aboutisse même si l'onglet se ferme.
import { onScopeDispose, reactive, ref, shallowRef } from 'vue'

export const DELAI_ANNULATION = 6000

const masques = reactive(new Set())
let minuterie = null

// Suppression que l'on peut encore annuler : { cle, texte, envoyer, apres }, sinon null.
export const enAttente = shallowRef(null)
export const erreurSuppression = ref('')

export const masque = (cle) => masques.has(cle)

export function annulerSuppression() {
  clearTimeout(minuterie)
  if (enAttente.value) masques.delete(enAttente.value.cle)
  enAttente.value = null
}

// Envoie tout de suite la suppression en attente, s'il y en a une.
export async function validerSuppression({ keepalive = false } = {}) {
  clearTimeout(minuterie)
  const suppression = enAttente.value
  if (!suppression) return
  enAttente.value = null
  try {
    await suppression.envoyer({ keepalive })
    await suppression.apres?.()
  } catch (err) {
    erreurSuppression.value = err.message
  } finally {
    masques.delete(suppression.cle)
  }
}

window.addEventListener('pagehide', () => validerSuppression({ keepalive: true }))

export function useSuppressionDifferee() {
  const cles = new Set()

  function supprimerPlusTard(suppression) {
    validerSuppression() // une seule annulation possible à la fois
    erreurSuppression.value = ''
    cles.add(suppression.cle)
    masques.add(suppression.cle)
    enAttente.value = suppression
    minuterie = setTimeout(validerSuppression, DELAI_ANNULATION)
  }

  // L'écran se ferme : on ne pourrait plus voir l'élément revenir.
  onScopeDispose(() => {
    if (cles.has(enAttente.value?.cle)) validerSuppression()
  })

  return { masque, supprimerPlusTard }
}
