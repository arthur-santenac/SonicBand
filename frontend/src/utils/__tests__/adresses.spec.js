import { describe, expect, it } from 'vitest'
import { codeDe, lienEvenement, lienGroupe, segment } from '../adresses'

const CODE = 'k3F9xQ2pLm'

describe('segment', () => {
  it('met le nom simplifié devant le code', () => {
    expect(segment('Queen', CODE)).toBe('queen-k3F9xQ2pLm')
  })

  it('retire les accents et remplace les autres caractères par un tiret', () => {
    expect(segment('Les Élèves  du Conservatoire !', CODE)).toBe(
      'les-eleves-du-conservatoire-k3F9xQ2pLm',
    )
    expect(segment("AC/DC & Cie — l'été", CODE)).toBe('ac-dc-cie-l-ete-k3F9xQ2pLm')
  })

  it('ne garde que le code quand le nom est vide ou sans lettre', () => {
    expect(segment('', CODE)).toBe(CODE)
    expect(segment(null, CODE)).toBe(CODE)
    expect(segment('!!! ???', CODE)).toBe(CODE)
  })

  it('coupe un nom très long à 40 caractères, sans tiret au bout', () => {
    const resultat = segment('a'.repeat(39) + ' bcdef', CODE)
    expect(resultat).toBe(`${'a'.repeat(39)}-${CODE}`)
    expect(segment('x'.repeat(100), CODE)).toBe(`${'x'.repeat(40)}-${CODE}`)
  })
})

describe('codeDe', () => {
  it('lit le code après le dernier tiret', () => {
    expect(codeDe('queen-k3F9xQ2pLm')).toBe(CODE)
    expect(codeDe('le-nom-change-k3F9xQ2pLm')).toBe(CODE)
    expect(codeDe(CODE)).toBe(CODE)
  })

  it('renvoie null pour un code invalide', () => {
    expect(codeDe('queen-abc')).toBeNull()
    expect(codeDe('1')).toBeNull()
    expect(codeDe('queen-k3F9xQ2pL!')).toBeNull()
    expect(codeDe('queen-k3F9xQ2pLmX')).toBeNull()
    expect(codeDe('')).toBeNull()
    expect(codeDe(undefined)).toBeNull()
  })
})

describe('liens', () => {
  const groupe = { nom_grp: 'Queen', code_grp: CODE }
  const evenement = { titre: 'Concert à Paris', code_event: 'Ab12Cd34Ef' }

  it('lienGroupe construit la route du groupe', () => {
    expect(lienGroupe(groupe)).toEqual({ name: 'group', params: { groupe: 'queen-k3F9xQ2pLm' } })
    expect(lienGroupe(groupe, { name: 'group-equipment' })).toEqual({
      name: 'group-equipment',
      params: { groupe: 'queen-k3F9xQ2pLm' },
    })
    expect(lienGroupe(groupe, { query: { tab: 'membres' } })).toEqual({
      name: 'group',
      params: { groupe: 'queen-k3F9xQ2pLm' },
      query: { tab: 'membres' },
    })
  })

  it("lienEvenement construit la route d'une section", () => {
    expect(lienEvenement(groupe, evenement, 'setlist')).toEqual({
      name: 'event',
      params: {
        groupe: 'queen-k3F9xQ2pLm',
        evenement: 'concert-a-paris-Ab12Cd34Ef',
        section: 'setlist',
      },
    })
    expect(lienEvenement(groupe, evenement).params.section).toBe('infos')
  })
})
