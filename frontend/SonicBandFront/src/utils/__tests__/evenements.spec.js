import { describe, expect, it } from 'vitest'
import {
  corpsEvenement,
  erreurFormulaire,
  libelleHoraire,
  libelleJours,
  listeNoms,
  resumeProchainEvenement,
} from '../evenements'

describe('libelleJours', () => {
  it('affiche un seul jour', () => {
    expect(libelleJours({ date_debut: '2026-11-13', date_fin: '2026-11-13' })).toBe('Ven 13 nov')
  })

  it('affiche plusieurs jours du même mois', () => {
    expect(libelleJours({ date_debut: '2026-11-14', date_fin: '2026-11-15' })).toBe(
      'Sam 14 – Dim 15 nov',
    )
  })

  it('affiche plusieurs jours sur deux mois', () => {
    expect(libelleJours({ date_debut: '2026-11-30', date_fin: '2026-12-01' })).toBe(
      'Lun 30 nov – Mar 1 déc',
    )
  })
})

describe('libelleHoraire', () => {
  it('formate les heures comme la maquette', () => {
    expect(libelleHoraire({ heure_debut: '21:00', heure_fin: '23:30' })).toBe('21h – 23h30')
  })

  it('affiche toute la journée', () => {
    expect(libelleHoraire({ toute_journee: true })).toBe('Toute la journée')
  })
})

describe('resumeProchainEvenement', () => {
  it("résume l'évènement pour l'accueil", () => {
    expect(resumeProchainEvenement({ type: 'repetition', date_debut: '2026-11-13' })).toBe(
      'Répétition ven. 13 nov',
    )
    expect(resumeProchainEvenement(null)).toBe('Aucun événement')
  })
})

describe('listeNoms', () => {
  it('liste les noms ou « Personne »', () => {
    expect(listeNoms([{ nom_user: 'Paul' }, { nom_user: 'Arthur' }])).toBe('Paul, Arthur')
    expect(listeNoms([])).toBe('Personne')
  })
})

describe('formulaire « Fixer une date »', () => {
  const base = {
    type: 'repetition',
    dateDebut: '2026-12-04',
    dateFin: '2026-12-04',
    touteJournee: false,
    heureDebut: '19:00',
    heureFin: '22:00',
    lieu: ' Studio Nord ',
  }

  it('accepte un formulaire valide', () => {
    expect(erreurFormulaire(base, '2026-11-30')).toBe('')
    expect(corpsEvenement(base)).toEqual({
      type: 'repetition',
      date_debut: '2026-12-04',
      date_fin: null,
      toute_journee: false,
      heure_debut: '19:00',
      heure_fin: '22:00',
      lieu: 'Studio Nord',
    })
  })

  it('refuse une date passée ou des heures inversées', () => {
    expect(erreurFormulaire(base, '2026-12-05')).toMatch('déjà passée')
    expect(erreurFormulaire({ ...base, heureFin: '18:00' }, '2026-11-30')).toMatch("L'heure de fin")
    expect(erreurFormulaire({ ...base, dateFin: '2026-12-03' }, '2026-11-30')).toMatch(
      'jour de fin',
    )
  })

  it("autorise une fin avant le début sur plusieurs jours et n'envoie pas d'heures toute la journée", () => {
    const nuit = { ...base, dateFin: '2026-12-05', heureDebut: '20:00', heureFin: '02:00' }
    expect(erreurFormulaire(nuit, '2026-11-30')).toBe('')
    const journee = corpsEvenement({ ...base, touteJournee: true, lieu: '' })
    expect(journee).not.toHaveProperty('heure_debut')
    expect(journee.lieu).toBeNull()
  })
})
