import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope } from 'vue'
import {
  DELAI_ANNULATION,
  annulerSuppression,
  enAttente,
  erreurSuppression,
  masque,
  useSuppressionDifferee,
} from '@/composables/useSuppressionDifferee'

const suppression = (cle, champs = {}) => ({
  cle,
  texte: 'Supprimé.',
  envoyer: vi.fn().mockResolvedValue(null),
  apres: vi.fn(),
  ...champs,
})

describe('useSuppressionDifferee', () => {
  let portee, supprimerPlusTard

  beforeEach(() => {
    vi.useFakeTimers()
    portee = effectScope()
    ;({ supprimerPlusTard } = portee.run(useSuppressionDifferee))
  })

  afterEach(() => {
    portee.stop()
    erreurSuppression.value = ''
    vi.useRealTimers()
  })

  it("masque tout de suite et n'envoie qu'après le délai", async () => {
    const s = suppression('a')
    supprimerPlusTard(s)
    expect(masque('a')).toBe(true)
    await vi.advanceTimersByTimeAsync(DELAI_ANNULATION - 1)
    expect(s.envoyer).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)
    expect(s.envoyer).toHaveBeenCalledExactlyOnceWith({ keepalive: false })
    expect(s.apres).toHaveBeenCalledOnce()
    expect(masque('a')).toBe(false)
  })

  it("annuler remontre l'élément et n'envoie rien", async () => {
    const s = suppression('a')
    supprimerPlusTard(s)
    annulerSuppression()
    expect(masque('a')).toBe(false)
    await vi.advanceTimersByTimeAsync(DELAI_ANNULATION)
    expect(s.envoyer).not.toHaveBeenCalled()
  })

  it("un échec remontre l'élément avec le message", async () => {
    const s = suppression('a', { envoyer: vi.fn().mockRejectedValue(new Error('Raté')) })
    supprimerPlusTard(s)
    await vi.advanceTimersByTimeAsync(DELAI_ANNULATION)
    expect(s.apres).not.toHaveBeenCalled()
    expect(masque('a')).toBe(false)
    expect(erreurSuppression.value).toBe('Raté')
  })

  it('une nouvelle suppression envoie la précédente', async () => {
    const [a, b] = [suppression('a'), suppression('b')]
    supprimerPlusTard(a)
    supprimerPlusTard(b)
    expect(a.envoyer).toHaveBeenCalledOnce()
    expect(enAttente.value.cle).toBe('b')
    await vi.advanceTimersByTimeAsync(DELAI_ANNULATION)
    expect(b.envoyer).toHaveBeenCalledOnce()
  })

  it("quitter l'écran envoie sans attendre", () => {
    const s = suppression('a')
    supprimerPlusTard(s)
    portee.stop()
    expect(s.envoyer).toHaveBeenCalledOnce()
  })

  it("fermer l'onglet envoie une requête qui survit à la page", () => {
    const s = suppression('a')
    supprimerPlusTard(s)
    window.dispatchEvent(new Event('pagehide'))
    expect(s.envoyer).toHaveBeenCalledWith({ keepalive: true })
  })
})
