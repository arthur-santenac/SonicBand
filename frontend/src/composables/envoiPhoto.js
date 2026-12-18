// Ajouter, changer ou retirer la photo d'un groupe (admins).
import { toValue } from 'vue'
import { useAction } from '@/composables/useAction'
import { useGroupesStore } from '@/stores/groupes'
import { reduirePhoto, verifierPhoto } from '@/utils/photo'

export function useEnvoiPhoto(codeGrp) {
  const store = useGroupesStore()
  const { enCours: envoi, erreur, lancer } = useAction()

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
    return lancer(async () => store.changerPhoto(toValue(codeGrp), await reduirePhoto(fichier)))
  }

  function retirer() {
    return lancer(() => store.retirerPhoto(toValue(codeGrp)))
  }

  return { envoi, erreur, choisir, retirer }
}
