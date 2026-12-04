// Ajouter, changer ou retirer la photo d'un groupe (admins).
import { ref, toValue } from 'vue'
import { useGroupesStore } from '@/stores/groupes'
import { reduirePhoto, verifierPhoto } from '@/utils/photo'

export function useEnvoiPhoto(idGrp) {
  const store = useGroupesStore()
  const envoi = ref(false)
  const erreur = ref('')

  async function executer(action) {
    erreur.value = ''
    envoi.value = true
    try {
      await action()
      return true
    } catch (err) {
      erreur.value = err.message
      return false
    } finally {
      envoi.value = false
    }
  }

  // À brancher sur le @change d'un <input type="file">.
  async function choisir(event) {
    const input = event.target
    const fichier = input.files?.[0]
    input.value = '' // on peut rechoisir le même fichier
    if (!fichier) return false
    const probleme = verifierPhoto(fichier)
    if (probleme) {
      erreur.value = probleme
      return false
    }
    return executer(async () => store.changerPhoto(toValue(idGrp), await reduirePhoto(fichier)))
  }

  function retirer() {
    return executer(() => store.retirerPhoto(toValue(idGrp)))
  }

  return { envoi, erreur, choisir, retirer }
}
