// Chargement de données du serveur : indicateur, message d'erreur, et réponses tardives ignorées.
//
//   const { chargement, erreur, charger, ignorerEnCours } = useChargement(
//     () => api.lister(token, codeGrp),
//     (data) => (liste.value = data),
//   )
//   charger()                       // affiche l'indicateur
//   charger({ silencieux: true })   // temps réel : garde l'affichage
//
// Seule la réponse du dernier appel est prise en compte. Après une modification dont le
// serveur a renvoyé le résultat, `ignorerEnCours` évite qu'un rechargement parti avant
// elle ne l'écrase.
import { ref } from 'vue'

export function useChargement(lire, appliquer) {
  const chargement = ref(true)
  const erreur = ref('')
  let sequence = 0

  async function charger({ silencieux = false } = {}) {
    const n = ++sequence
    if (!silencieux) chargement.value = true
    erreur.value = ''
    try {
      const data = await lire()
      if (n === sequence) appliquer(data)
    } catch (err) {
      if (n === sequence) erreur.value = err.message
    } finally {
      if (n === sequence) chargement.value = false
    }
  }

  function ignorerEnCours() {
    sequence += 1
    chargement.value = false
  }

  return { chargement, erreur, charger, ignorerEnCours }
}
