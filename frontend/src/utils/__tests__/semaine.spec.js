import { describe, expect, it } from 'vitest'
import {
  couleurHeatmap,
  formatMinutes,
  formatPlage,
  grilleMois,
  indexJour,
  joursDeLaSemaine,
  libelleMois,
  libelleSemaine,
  lundiDe,
  toIso,
  versMinutes,
} from '../semaine'

describe('semaine', () => {
  it('trouve le lundi de la semaine', () => {
    expect(toIso(lundiDe(new Date(2026, 10, 15)))).toBe('2026-11-09') // dimanche
    expect(toIso(lundiDe(new Date(2026, 10, 9)))).toBe('2026-11-09') // lundi
  })

  it('numérote les jours à partir du lundi', () => {
    expect(indexJour(new Date(2026, 10, 9))).toBe(0) // lundi
    expect(indexJour(new Date(2026, 10, 15))).toBe(6) // dimanche
  })

  it('nomme la semaine comme la maquette', () => {
    expect(libelleSemaine(new Date(2026, 10, 9))).toBe('9 – 15 nov')
    expect(libelleSemaine(new Date(2026, 10, 30))).toBe('30 nov – 6 déc')
  })

  it('liste les 7 jours', () => {
    const jours = joursDeLaSemaine(new Date(2026, 10, 9))
    expect(jours.map((j) => `${j.court} ${j.numero}`)).toEqual([
      'Lun 9',
      'Mar 10',
      'Mer 11',
      'Jeu 12',
      'Ven 13',
      'Sam 14',
      'Dim 15',
    ])
  })

  it('convertit et affiche les heures', () => {
    expect(versMinutes('19:30')).toBe(1170)
    expect(versMinutes('23:59', true)).toBe(1440)
    expect(formatMinutes(1140)).toBe('19h')
    expect(formatPlage(1170, 1350)).toBe('19h30 – 22h30')
    expect(formatPlage(0, 1440)).toBe('Toute la journée')
  })

  it('fonce le bleu avec le nombre de musiciens libres', () => {
    const clair = couleurHeatmap(1, 4).background
    const moyen = couleurHeatmap(2, 4).background
    const fonce = couleurHeatmap(4, 4).background
    expect(fonce).toBe('rgb(45, 98, 200)')
    const bleu = (c) => Number(c.match(/\d+/g)[0])
    expect(bleu(clair)).toBeGreaterThan(bleu(moyen))
    expect(bleu(moyen)).toBeGreaterThan(bleu(fonce))
  })

  it('en mode sombre, part du bleu nuit et garde un texte clair', () => {
    expect(couleurHeatmap(1, 4, true)).toEqual({ background: 'rgb(38, 50, 74)', color: 'white' })
    expect(couleurHeatmap(4, 4, true).background).toBe('rgb(45, 98, 200)')
  })

  it('nomme le mois du mini-calendrier', () => {
    expect(libelleMois(new Date(2026, 11, 1))).toBe('Décembre 2026')
  })

  it('construit la grille du mois, lundi -> dimanche', () => {
    const grille = grilleMois(2026, 11) // décembre 2026 : du 1er (mardi) au 31 (jeudi)
    expect(grille.map((l) => l.iso)).toEqual([
      '2026-11-30',
      '2026-12-07',
      '2026-12-14',
      '2026-12-21',
      '2026-12-28',
    ])
    expect(grille.every((l) => l.jours.length === 7)).toBe(true)
    expect(grille[0].jours[0]).toMatchObject({ iso: '2026-11-30', numero: 30, horsMois: true })
    expect(grille[0].jours[1]).toMatchObject({ iso: '2026-12-01', horsMois: false })
    // pas de ligne entière composée de jours du mois suivant
    expect(grille.at(-1).jours.some((j) => !j.horsMois)).toBe(true)
  })

  it('ne garde que 4 lignes pour un février qui tient sur 4 semaines', () => {
    expect(grilleMois(2027, 1)).toHaveLength(4) // février 2027 : lundi 1er au dimanche 28
  })
})
