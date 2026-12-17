import { describe, expect, it } from 'vitest'
import { useChargement } from '@/composables/useChargement'

// Chaque appel attend qu'on lui réponde : reponses[i].resolve(…) ou .reject(…).
function preparer() {
  const reponses = []
  const recus = []
  const outils = useChargement(
    () => new Promise((resolve, reject) => reponses.push({ resolve, reject })),
    (data) => recus.push(data),
  )
  return { ...outils, reponses, recus }
}

describe('useChargement', () => {
  it('applique la réponse et arrête le chargement', async () => {
    const { charger, chargement, erreur, reponses, recus } = preparer()
    const fini = charger()
    expect(chargement.value).toBe(true)
    reponses[0].resolve('a')
    await fini
    expect([recus, chargement.value, erreur.value]).toEqual([['a'], false, ''])
  })

  it('ignore une réponse tardive, même en erreur', async () => {
    const { charger, chargement, erreur, reponses, recus } = preparer()
    const premier = charger()
    const second = charger()
    reponses[0].reject(new Error('trop tard'))
    await premier
    expect([chargement.value, erreur.value]).toEqual([true, ''])
    reponses[1].resolve('b')
    await second
    expect([recus, chargement.value]).toEqual([['b'], false])
  })

  it("en silencieux, n'affiche pas l'indicateur mais signale l'erreur", async () => {
    const { charger, chargement, erreur, reponses, ignorerEnCours } = preparer()
    ignorerEnCours()
    const fini = charger({ silencieux: true })
    expect(chargement.value).toBe(false)
    reponses[0].reject(new Error('panne'))
    await fini
    expect(erreur.value).toBe('panne')
  })

  it('ignorerEnCours écarte le chargement en cours', async () => {
    const { charger, chargement, reponses, recus, ignorerEnCours } = preparer()
    const fini = charger()
    ignorerEnCours()
    expect(chargement.value).toBe(false)
    reponses[0].resolve('ancien')
    await fini
    expect(recus).toEqual([])
  })
})
