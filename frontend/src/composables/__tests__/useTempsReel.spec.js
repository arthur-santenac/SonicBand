import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope, nextTick, ref } from 'vue'
import { DELAI_REGROUPEMENT, concerne, useTempsReel } from '@/composables/useTempsReel'
import { prevenir, urlTempsReel } from '@/services/tempsReel'

describe('concerne', () => {
  it('garde les changements du groupe affiché et ceux hors groupe', () => {
    expect(concerne({ type: 'maj', code_grp: 'QueenCode1' }, 'QueenCode1')).toBe(true)
    expect(concerne({ type: 'maj', code_grp: null }, 'QueenCode1')).toBe(true)
    expect(concerne({ type: 'maj', code_grp: 'AutreCode5' }, null)).toBe(true)
  })

  it('ignore les autres groupes et les messages qui ne sont pas des mises à jour', () => {
    expect(concerne({ type: 'maj', code_grp: 'AutreCode4' }, 'QueenCode1')).toBe(false)
    expect(concerne({ type: 'pret' }, 'QueenCode1')).toBe(false)
  })
})

describe('urlTempsReel', () => {
  it('passe de http à ws et de https à wss', () => {
    expect(urlTempsReel('', 'http://localhost:8080/home')).toBe(
      'ws://localhost:8080/api/temps-reel',
    )
    expect(urlTempsReel('https://api.exemple.fr', 'http://x/')).toBe(
      'wss://api.exemple.fr/api/temps-reel',
    )
  })
})

describe('useTempsReel', () => {
  let scope

  beforeEach(() => {
    vi.useFakeTimers()
    scope = effectScope()
  })

  afterEach(() => {
    scope.stop()
    vi.useRealTimers()
  })

  it('regroupe une rafale de changements en un seul rechargement', () => {
    const recharger = vi.fn()
    scope.run(() => useTempsReel(recharger, { codeGrp: () => 'QueenCode1' }))

    prevenir({ type: 'maj', code_grp: 'QueenCode1' })
    prevenir({ type: 'maj', code_grp: 'QueenCode1' })
    prevenir({ type: 'maj', code_grp: 'AutreCode7' }) // autre groupe : ignoré
    expect(recharger).not.toHaveBeenCalled()
    vi.advanceTimersByTime(DELAI_REGROUPEMENT)
    expect(recharger).toHaveBeenCalledTimes(1)
  })

  it("n'est plus appelé une fois le composant démonté", () => {
    const recharger = vi.fn()
    scope.run(() => useTempsReel(recharger))
    scope.stop()
    prevenir({ type: 'maj', code_grp: null })
    vi.advanceTimersByTime(DELAI_REGROUPEMENT)
    expect(recharger).not.toHaveBeenCalled()
  })

  it("attend la fin d'un envoi en cours avant de recharger", async () => {
    const recharger = vi.fn()
    const occupe = ref(true)
    scope.run(() => useTempsReel(recharger, { occupe: () => occupe.value }))

    prevenir({ type: 'maj', code_grp: null })
    vi.advanceTimersByTime(DELAI_REGROUPEMENT)
    expect(recharger).not.toHaveBeenCalled()
    occupe.value = false
    await nextTick()
    expect(recharger).toHaveBeenCalledTimes(1)
  })
})
