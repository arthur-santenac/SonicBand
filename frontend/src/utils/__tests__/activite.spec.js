import { describe, expect, it } from 'vitest'
import { libelleJour, parJour, phraseActivite } from '../activite'

describe("journal d'activité", () => {
  it('écrit une phrase lisible', () => {
    expect(phraseActivite({ auteur: 'Paul', action: 'evenement_cree', cible: 'Concert' })).toBe(
      'Paul a fixé « Concert »',
    )
    expect(phraseActivite({ auteur: null, action: 'membre_parti', cible: null })).toBe(
      'Un ancien membre a quitté le groupe',
    )
    expect(phraseActivite({ auteur: 'Zoé', action: 'inconnue' })).toBe(
      'Zoé a fait une modification',
    )
  })

  it('regroupe par jour', () => {
    const maintenant = new Date(2030, 0, 15, 12)
    expect(libelleJour(new Date(2030, 0, 15, 8), maintenant)).toBe("Aujourd'hui")
    expect(libelleJour(new Date(2030, 0, 14, 23), maintenant)).toBe('Hier')
    expect(libelleJour(new Date(2030, 0, 7, 9), maintenant)).toBe('Lundi 7 janvier')
    const jours = parJour(
      [
        { id_activite: 3, date: new Date(2030, 0, 15, 9) },
        { id_activite: 2, date: new Date(2030, 0, 15, 8) },
        { id_activite: 1, date: new Date(2030, 0, 14, 8) },
      ],
      maintenant,
    )
    expect(jours.map((j) => [j.jour, j.activites.length])).toEqual([
      ["Aujourd'hui", 2],
      ['Hier', 1],
    ])
  })
})
