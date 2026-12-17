import { describe, expect, it } from 'vitest'
import { distance, morceauxSemblables, ressemblance, SEUIL_DOUBLON } from '../ressemblance'

const catalogue = [
  { id_song: 1, titre_song: 'Smells Like Teen Spirit' },
  { id_song: 2, titre_song: 'Lithium' },
  { id_song: 3, titre_song: 'Ça plane pour moi' },
  { id_song: 4, titre_song: 'Come as You Are' },
]

describe('ressemblance des titres', () => {
  it('compte les lettres à changer', () => {
    expect(distance('lithium', 'litium')).toBe(1)
    expect(distance('', 'abc')).toBe(3)
  })

  it('ignore accents, majuscules et ponctuation', () => {
    expect(ressemblance('ca plane pour moi !', 'Ça plane pour moi')).toBe(1)
    expect(ressemblance('LITHIUM', 'Lithium')).toBe(1)
  })

  it('tolère les fautes de frappe et un début de titre', () => {
    expect(ressemblance('Smels like ten spirit', 'Smells Like Teen Spirit')).toBeGreaterThan(
      SEUIL_DOUBLON,
    )
    expect(morceauxSemblables('smells like', catalogue).map((r) => r.morceau.id_song)).toEqual([1])
    expect(morceauxSemblables('Litium', catalogue)[0].morceau.id_song).toBe(2)
  })

  it('ne propose rien de trop différent ou de trop court', () => {
    expect(morceauxSemblables('Bohemian Rhapsody', catalogue)).toEqual([])
    expect(morceauxSemblables('Li', catalogue)).toEqual([])
  })
})
