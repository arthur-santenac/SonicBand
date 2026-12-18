import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { disponibilitesApi } from '@/services/disponibilites'
import { ADRESSE_QUEEN, QUEEN, monterPage } from '@/tests/monter'
import { ajouterJours, lundiDe, toIso } from '@/utils/semaine'

const semaine = toIso(lundiDe())
const plage = {
  id_dispo: 4,
  date: semaine,
  jour: 0,
  heure_debut: '19:00',
  heure_fin: '22:00',
  toute_journee: false,
  recurrente: true,
  retiree: false,
}
const occupation = {
  id_event: 5,
  code_event: 'Ev005Kd2Mx',
  id_grp: 1,
  code_grp: 'Qn7Rt2Lp9X',
  nom_grp: 'Queen',
  titre: 'Concert',
  date: semaine,
  jour: 2,
  debut: 1200,
  fin: 1380,
}
const SUGGESTION = {
  date: '2030-11-15',
  heure_debut: '18:30',
  heure_fin: '20:30',
  disponibles: [{ id_user: 1, nom_user: 'Paul' }],
  nb_membres: 2,
}
let page

beforeEach(() => {
  vi.spyOn(disponibilitesApi, 'semaine').mockResolvedValue({
    plages: [plage],
    occupations: [occupation],
  })
  vi.spyOn(disponibilitesApi, 'suggestions').mockResolvedValue([SUGGESTION])
  vi.spyOn(disponibilitesApi, 'duGroupe').mockResolvedValue({
    membres: [
      { id_user: 1, nom_user: 'Paul', renseigne: true },
      { id_user: 2, nom_user: 'Arthur', renseigne: false },
    ],
    creneaux: [{ date: semaine, jour: 0, debut: 1140, fin: 1320, disponibles: [1] }],
  })
})

afterEach(() => {
  page.demonter()
  vi.restoreAllMocks()
})

describe('mes disponibilités', () => {
  it('affiche mes plages et mes créneaux occupés, et change de semaine', async () => {
    page = await monterPage('/disponibilites')
    const blocs = [...page.racine.querySelectorAll('.bloc')]
    expect(blocs.map((b) => b.className)).toEqual(['bloc bloc-type', 'bloc bloc-occupe'])
    expect(blocs[0].textContent).toContain('19h – 22h')

    await page.cliquer(page.racine.querySelector('[aria-label="Semaine suivante"]'))
    expect(disponibilitesApi.semaine).toHaveBeenLastCalledWith(
      'jeton',
      toIso(ajouterJours(lundiDe(), 7)),
    )
  })

  it('choisit une semaine dans le mini-calendrier', async () => {
    page = await monterPage('/disponibilites')
    await page.cliquer(page.racine.querySelector('.week-label'))
    expect(page.racine.querySelector('.pop-semaine.courante')).not.toBeNull()
    await page.cliquer(page.racine.querySelectorAll('.pop-jour')[0])
    expect(page.racine.querySelector('.popover')).toBeNull()
  })

  it('ajoute une plage sur plusieurs jours', async () => {
    vi.spyOn(disponibilitesApi, 'ajouter').mockResolvedValue({ plages: [], occupations: [] })
    page = await monterPage('/disponibilites')
    await page.cliquer('Ajouter')
    await page.envoyer('.modale-dispos form')
    expect(page.racine.querySelector('.form-error')).not.toBeNull()

    const jours = page.racine.querySelectorAll('.chip')
    await page.cliquer(jours[1])
    await page.cliquer(jours[3])
    await page.envoyer('.modale-dispos form')
    expect(disponibilitesApi.ajouter).toHaveBeenCalledWith(
      'jeton',
      expect.objectContaining({ semaine, jours: [1, 3] }),
    )
    expect(page.racine.querySelector('.modale-dispos')).toBeNull()
    expect(page.racine.querySelectorAll('.bloc')).toHaveLength(0)
  })

  it('retire une plage du planning type pour la semaine', async () => {
    vi.spyOn(disponibilitesApi, 'retirerCetteSemaine').mockResolvedValue({
      plages: [{ ...plage, retiree: true }],
      occupations: [],
    })
    page = await monterPage('/disponibilites')
    await page.cliquer('Modifier')
    await page.cliquer('Retirer cette semaine')
    expect(disponibilitesApi.retirerCetteSemaine).toHaveBeenCalledWith('jeton', 4, semaine)
    expect(page.texte()).toContain('Planning type · retirée cette semaine')
  })
})

describe('disponibilités du groupe', () => {
  it('affiche la carte du groupe ; le formulaire est réservé aux admins', async () => {
    page = await monterPage(`${ADRESSE_QUEEN}/disponibilites?vue=groupe`)
    expect(page.racine.querySelector('.bloc').getAttribute('aria-label')).toContain(
      '1 sur 2 libres (Paul)',
    )
    expect(page.texte()).toContain('Pas encore de disponibilités : Arthur')
    expect(page.racine.querySelector('.event-form')).not.toBeNull()
    page.demonter()

    page = await monterPage(`${ADRESSE_QUEEN}/disponibilites?vue=groupe`, {
      groupes: [{ ...QUEEN, mon_role: 'membre' }],
    })
    expect(page.racine.querySelector('.event-form')).toBeNull()
    expect(page.bouton('Choisir')).toBeUndefined()
  })

  it('suggère des dates ; « Choisir » remplit le formulaire', async () => {
    page = await monterPage(`${ADRESSE_QUEEN}/disponibilites?vue=groupe`)
    const carte = page.racine.querySelector('.suggestions')
    expect(carte.textContent).toContain('Vendredi 15 novembre')
    expect(carte.textContent).toContain('1/2 libres : Paul')

    await page.cliquer('Choisir')
    const valeurs = [...page.racine.querySelectorAll('.event-form input')].map((i) => i.value)
    expect(valeurs).toEqual(expect.arrayContaining(['2030-11-15', '18:30', '20:30']))
    expect(page.racine.querySelector('.week-label').textContent).toContain('nov')

    await page.saisir('.suggestions select', '60')
    expect(disponibilitesApi.suggestions).toHaveBeenLastCalledWith('jeton', QUEEN.code_grp, 60)
  })
})
