import { afterEach, describe, expect, it } from 'vitest'
import { confirmer, demande } from '@/composables/useConfirmation'

afterEach(() => demande.value?.repondre(false))

describe('confirmer', () => {
  it('pose la question puis renvoie la réponse', async () => {
    const reponse = confirmer({ titre: 'Retirer Arthur ?', bouton: 'Retirer' })
    expect(demande.value).toMatchObject({ titre: 'Retirer Arthur ?', texte: '', bouton: 'Retirer' })
    demande.value.repondre(true)
    expect(await reponse).toBe(true)
    expect(demande.value).toBeNull()
  })

  it('utilise « Supprimer » comme bouton par défaut', () => {
    confirmer({ titre: 'Supprimer ?' })
    expect(demande.value.bouton).toBe('Supprimer')
  })

  it('une nouvelle question annule la précédente', async () => {
    const premiere = confirmer({ titre: 'Première ?' })
    confirmer({ titre: 'Seconde ?' })
    expect(await premiere).toBe(false)
    expect(demande.value.titre).toBe('Seconde ?')
  })
})
