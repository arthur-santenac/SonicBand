import { describe, expect, it } from 'vitest'
import { bilanSetlist, formatDuree, lireDuree } from '../duree'

describe('durées', () => {
  it('lit et affiche mm:ss', () => {
    expect(lireDuree(' 3:45 ')).toBe(225)
    expect(lireDuree('4')).toBe(240)
    expect(lireDuree('')).toBeNull()
    for (const faux of ['3:75', '0:00', 'abc', '3:4', '-2']) expect(lireDuree(faux)).toBeUndefined()
    expect(formatDuree(225)).toBe('3:45')
    expect(formatDuree(4350)).toBe('1:12:30')
  })

  it('fait le bilan de la setlist', () => {
    const morceaux = [{ duree: 1800 }, { duree: 1950 }, { duree: null }]
    expect(bilanSetlist(morceaux, 60)).toEqual({ total: 3750, sansDuree: 1, depassement: 150 })
    expect(bilanSetlist(morceaux, null).depassement).toBe(0)
  })
})
