import { describe, expect, it } from 'vitest'
import { ref } from 'vue'
import { useAction } from '@/composables/useAction'

// Action dont on choisit la fin, pour observer l'état pendant l'envoi.
function actionEnAttente() {
  let reussir, echouer
  const promesse = new Promise((resolve, reject) => {
    reussir = resolve
    echouer = reject
  })
  return { action: () => promesse, reussir, echouer }
}

describe('useAction', () => {
  it("verrouille pendant l'envoi, puis libère et renvoie true", async () => {
    const { enCours, erreur, lancer } = useAction()
    const { action, reussir } = actionEnAttente()
    expect(enCours.value).toBe(false)

    const resultat = lancer(action)
    expect(enCours.value).toBe(true)
    reussir()
    expect(await resultat).toBe(true)
    expect(enCours.value).toBe(false)
    expect(erreur.value).toBe('')
  })

  it("garde le message d'un échec, libère et renvoie false", async () => {
    const { enCours, erreur, lancer } = useAction()
    const { action, echouer } = actionEnAttente()

    const resultat = lancer(action)
    echouer(new Error('Groupe introuvable.'))
    expect(await resultat).toBe(false)
    expect(erreur.value).toBe('Groupe introuvable.')
    expect(enCours.value).toBe(false)
  })

  it("efface l'erreur précédente dès le départ, sans attendre la réponse", async () => {
    const { erreur, lancer } = useAction()
    await lancer(() => Promise.reject(new Error('Raté')))
    const { action, reussir } = actionEnAttente()

    const resultat = lancer(action)
    expect(erreur.value).toBe('')
    reussir()
    await resultat
  })

  it('verrouille un seul élément quand on donne sa clé', async () => {
    const { enCours, lancer } = useAction()
    const { action, reussir } = actionEnAttente()

    const resultat = lancer(action, 7)
    expect(enCours.value).toBe(7)
    reussir()
    await resultat
    expect(enCours.value).toBe(false)
  })

  it('partage une erreur entre plusieurs verrous indépendants', async () => {
    const erreur = ref('')
    const ajout = useAction(erreur)
    const suppression = useAction(erreur)
    const { action, reussir } = actionEnAttente()

    const resultat = ajout.lancer(action)
    await suppression.lancer(() => Promise.reject(new Error('Raté')))
    expect(erreur.value).toBe('Raté')
    expect(ajout.enCours.value).toBe(true)
    expect(suppression.enCours.value).toBe(false)
    reussir()
    await resultat
  })

  it("garde l'erreur posée par une action qui se termine normalement", async () => {
    const { erreur, lancer } = useAction()
    await lancer(async () => {
      erreur.value = 'Ajouté, mais sans ses pièces jointes.'
    })
    expect(erreur.value).toBe('Ajouté, mais sans ses pièces jointes.')
  })
})
