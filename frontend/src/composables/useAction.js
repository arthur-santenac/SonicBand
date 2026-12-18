// Envoi au serveur déclenché par l'utilisateur : verrou pendant l'envoi et message d'erreur.
//
//   const { enCours, erreur, lancer } = useAction()
//   const ok = await lancer(async () => { … })       // enCours vaut true
//   lancer(async () => { … }, evenement.code_event)  // enCours vaut ce code : verrou par élément
//
// `enCours` vaut false hors envoi. `lancer` efface l'erreur précédente dès le départ et
// renvoie true si l'action a réussi. On peut passer une `erreur` déjà créée quand plusieurs
// verrous partagent le même message.
import { ref } from 'vue'

export function useAction(erreur = ref('')) {
  const enCours = ref(false)

  async function lancer(action, cle = true) {
    erreur.value = ''
    enCours.value = cle
    try {
      await action()
      return true
    } catch (err) {
      erreur.value = err.message
      return false
    } finally {
      enCours.value = false
    }
  }

  return { enCours, erreur, lancer }
}
