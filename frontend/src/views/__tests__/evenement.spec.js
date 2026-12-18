import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/services/api'
import { equipementsApi } from '@/services/equipements'
import { evenementsApi } from '@/services/evenements'
import { repertoiresApi } from '@/services/repertoires'
import { codeEvenement, concert, repertoire } from '@/tests/donnees'
import { ADRESSE_QUEEN, QUEEN, monterPage } from '@/tests/monter'

const CODE_CONCERT = codeEvenement(5)
const CONCERT = `${ADRESSE_QUEEN}/evenements/concert-a-la-cave-${CODE_CONCERT}`
const MEMBRE = [{ ...QUEEN, mon_role: 'membre' }]
const AMPLI = {
  id_equipement: 1,
  nom_equipement: 'Ampli',
  proprietaire: 'Paul',
  ids_proprietaires: [1],
}
const SONO = {
  id_equipement: 2,
  nom_equipement: 'Sono',
  proprietaire: 'Queen',
  est_equipement_groupe: true,
}
let page

beforeEach(() => {
  vi.spyOn(evenementsApi, 'detail').mockResolvedValue(
    concert({ infos: [{ id_info: 1, titre: 'Logement', description: 'Hôtel' }] }),
  )
})

afterEach(() => {
  page.demonter()
  vi.restoreAllMocks()
})

describe("pages d'un évènement", () => {
  it('infos : un admin ajoute une info pratique', async () => {
    vi.spyOn(evenementsApi, 'ajouterInfo').mockResolvedValue(
      concert({ infos: [{ id_info: 2, titre: 'Repas', description: null }] }),
    )
    page = await monterPage(`${CONCERT}/infos`)
    expect(page.racine.querySelector('h1').textContent).toContain('Concert à La Cave')
    expect(page.texte()).toContain('Logement')

    const ajout = [...page.racine.querySelectorAll('form')].at(-1)
    const titre = ajout.querySelector('input')
    titre.value = 'Repas'
    titre.dispatchEvent(new Event('input'))
    ajout.dispatchEvent(new Event('submit', { cancelable: true }))
    await vi.waitFor(() => expect(page.texte()).toContain('Repas'), { timeout: 4000 })
    expect(evenementsApi.ajouterInfo.mock.calls[0].slice(0, 3)).toEqual([
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
    ])
  })

  it("un admin change l'état d'un concert, un membre le voit", async () => {
    vi.spyOn(evenementsApi, 'modifier').mockResolvedValue(concert({ etat: 'salle_reservee' }))
    page = await monterPage(`${CONCERT}/infos`)
    await page.saisir('.etat select', 'salle_reservee')
    expect(evenementsApi.modifier).toHaveBeenCalledWith('jeton', QUEEN.code_grp, CODE_CONCERT, {
      etat: 'salle_reservee',
    })
    expect(page.racine.querySelector('.etat select').value).toBe('salle_reservee')
    page.demonter()

    evenementsApi.detail.mockResolvedValue(concert({ etat: 'salle_reservee' }))
    page = await monterPage(`${CONCERT}/infos`, { groupes: MEMBRE })
    expect(page.racine.querySelector('.etat').textContent).toBe('Salle réservée')
    expect(page.racine.querySelector('.etat select')).toBeNull()
    page.demonter()

    // Les autres sections ne répètent pas l'état.
    page = await monterPage(`${CONCERT}/setlist`)
    expect(page.racine.querySelector('.etat')).toBeNull()
  })

  it('feuille de route : tout sur une page, imprimable par un membre', async () => {
    evenementsApi.detail.mockResolvedValue(
      concert({
        heure_arrivee: '18:30',
        presents: [{ id_user: 1, nom_user: 'Paul', commentaire: null }],
        infos: [{ id_info: 1, titre: 'Contact', description: 'Zoé\n06 00 00 00 00' }],
      }),
    )
    vi.spyOn(evenementsApi, 'setlist').mockResolvedValue([
      { id_song: 1, titre_song: 'Innuendo', compositeur: 'Queen', duree: 390, position: 1 },
      { id_song: 2, titre_song: 'Lithium', compositeur: null, duree: 257, position: 2 },
    ])
    vi.spyOn(evenementsApi, 'materiel').mockResolvedValue([
      { ...AMPLI, apporte_par: { id_user: 2, nom_user: 'Arthur' }, charge: false },
    ])
    const imprimer = vi.spyOn(window, 'print').mockImplementation(() => {})
    page = await monterPage(`${CONCERT}/feuille`, { groupes: MEMBRE })
    const texte = page.texte()
    expect(page.racine.querySelector('h1').textContent).toContain('Feuille de route')
    expect(texte).toContain('18h30')
    expect(texte).toContain('Paul')
    expect(texte).toContain('06 00 00 00 00')
    expect(texte).toContain('2 morceaux · 10:47')
    expect(page.racine.querySelector('tbody').textContent).toContain('Arthur')
    await page.cliquer('Exporter en PDF')
    expect(imprimer).toHaveBeenCalled()
  })

  it('infos : un membre consulte sans formulaire', async () => {
    page = await monterPage(`${CONCERT}/infos`, { groupes: MEMBRE })
    expect(page.texte()).toContain('Hôtel')
    expect(page.racine.querySelector('form')).toBeNull()
  })

  it('setlist : un admin ajoute un morceau puis un répertoire entier', async () => {
    const ligne = { id_song: 1, titre_song: 'Innuendo', repertoires: ['Rock'], position: 1 }
    vi.spyOn(repertoiresApi, 'lister').mockResolvedValue([repertoire()])
    vi.spyOn(evenementsApi, 'setlist').mockResolvedValue([])
    vi.spyOn(evenementsApi, 'ajouterRepertoire').mockResolvedValue([ligne])
    page = await monterPage(`${CONCERT}/setlist`)
    expect(page.texte()).toContain('Aucun morceau pour le moment')
    await page.cliquer(page.racine.querySelector('.pick-list button'))

    expect(evenementsApi.ajouterRepertoire).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
      1,
    )
    expect(page.racine.querySelector('.setlist-item strong').textContent).toBe('Innuendo')
    expect(page.racine.querySelector('.bilan').textContent).toContain('1 morceau sans durée')
    // Les horaires se changent dans les infos pratiques, pas ici.
    expect(page.racine.querySelector('input[type="time"]')).toBeNull()
  })

  it('infos : un admin change les horaires avec le lieu', async () => {
    vi.spyOn(evenementsApi, 'modifier').mockResolvedValue(concert({ heure_debut: '19:30' }))
    page = await monterPage(`${CONCERT}/infos`)
    expect(page.racine.querySelector('.heure input').value).toBe('20:00')
    await page.saisir('.heure input', '19:30')
    await page.envoyer()
    expect(evenementsApi.modifier).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
      expect.objectContaining({ heure_debut: '19:30', heure_fin: '23:00' }),
    )
  })

  it('setlist : compare la durée totale à la durée visée', async () => {
    vi.spyOn(repertoiresApi, 'lister').mockResolvedValue([])
    vi.spyOn(evenementsApi, 'setlist').mockResolvedValue(
      [1, 2].map((id) => ({
        id_song: id,
        titre_song: `Titre ${id}`,
        repertoires: [],
        duree: 1900,
        position: id,
      })),
    )
    vi.spyOn(evenementsApi, 'modifier').mockResolvedValue(concert({ duree_visee: 60 }))
    page = await monterPage(`${CONCERT}/setlist`)
    const bilan = () => page.racine.querySelector('.bilan p').textContent.replace(/\s+/g, ' ')
    expect(bilan()).toContain('Durée : 1:03:20')
    await page.saisir('.bilan input', '60')
    expect(evenementsApi.modifier).toHaveBeenCalledWith('jeton', QUEEN.code_grp, CODE_CONCERT, {
      duree_visee: 60,
    })
    expect(bilan()).toContain('sur 60 min visées · dépasse de 3:20')
  })

  it('matériel : un admin ajoute et retire', async () => {
    vi.spyOn(evenementsApi, 'materiel').mockResolvedValue([AMPLI])
    vi.spyOn(equipementsApi, 'duGroupe').mockResolvedValue([AMPLI, SONO])
    vi.spyOn(evenementsApi, 'ajouterMateriel').mockResolvedValue([AMPLI, SONO])
    vi.spyOn(evenementsApi, 'retirerMateriel').mockResolvedValue([SONO])
    page = await monterPage(`${CONCERT}/materiel`)
    await page.cliquer(page.racine.querySelector('.pick-list button'))
    expect(evenementsApi.ajouterMateriel).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
      2,
    )
    expect(page.racine.querySelectorAll('.btn-remove')).toHaveLength(2)

    await page.cliquer('Retirer')
    expect(evenementsApi.retirerMateriel).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
      1,
    )
  })

  it('matériel : un membre coche et dit « Je l’apporte », un admin désigne', async () => {
    const paul = { id_user: 1, nom_user: 'Paul' }
    vi.spyOn(equipementsApi, 'duGroupe').mockResolvedValue([])
    vi.spyOn(evenementsApi, 'materiel').mockResolvedValue([AMPLI])
    vi.spyOn(evenementsApi, 'cocherMateriel')
      .mockResolvedValueOnce([{ ...AMPLI, apporte_par: paul }])
      .mockResolvedValue([{ ...AMPLI, apporte_par: paul, charge: true }])
    page = await monterPage(`${CONCERT}/materiel`, { groupes: MEMBRE })
    await page.cliquer("Je l'apporte")
    expect(evenementsApi.cocherMateriel).toHaveBeenLastCalledWith(
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
      1,
      {
        apporte_par: 1,
      },
    )
    await page.cliquer(page.racine.querySelector('.case input'))
    expect(evenementsApi.cocherMateriel).toHaveBeenLastCalledWith(
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
      1,
      {
        charge: true,
      },
    )
    expect(page.texte()).toContain('Matériel chargé (1/1)')
    page.demonter()

    page = await monterPage(`${CONCERT}/materiel`)
    await page.saisir('.materiel select', '2')
    expect(evenementsApi.cocherMateriel).toHaveBeenLastCalledWith(
      'jeton',
      QUEEN.code_grp,
      CODE_CONCERT,
      1,
      {
        apporte_par: 2,
      },
    )
  })

  it("un évènement supprimé affiche l'erreur", async () => {
    evenementsApi.detail.mockRejectedValue(new ApiError('Évènement introuvable.', 404))
    page = await monterPage(`${CONCERT}/infos`)
    expect(page.racine.querySelector('[role="alert"]').textContent).toContain(
      'Évènement introuvable.',
    )
  })
})

describe('équipement du groupe', () => {
  beforeEach(() => {
    vi.spyOn(equipementsApi, 'duGroupe').mockResolvedValue([AMPLI, SONO])
    vi.spyOn(equipementsApi, 'personnels').mockResolvedValue([AMPLI])
  })

  it('liste, ajoute et supprime ; mes équipements ne sont pas répétés dans ceux du groupe', async () => {
    vi.spyOn(equipementsApi, 'ajouterAuGroupe').mockResolvedValue(SONO)
    vi.spyOn(equipementsApi, 'retirerPersonnel').mockResolvedValue(null)
    page = await monterPage(`${ADRESSE_QUEEN}/equipment`)
    const noms = [...page.racine.querySelectorAll('.item-name')].map((e) => e.textContent)
    expect(noms).toEqual(['Sono', 'Ampli'])

    await page.cliquer('+ Ajouter un équipement du groupe')
    await page.saisir('#equipment-name', 'Table de mixage')
    await page.envoyer()
    expect(equipementsApi.ajouterAuGroupe).toHaveBeenCalledWith(
      'jeton',
      QUEEN.code_grp,
      'Table de mixage',
    )
    expect(page.racine.querySelector('#equipment-name')).toBeNull()

    await page.cliquer(page.racine.querySelector('.my-equipment-section .btn-text-danger'))
    expect(equipementsApi.retirerPersonnel).not.toHaveBeenCalled()
    window.dispatchEvent(new Event('pagehide'))
    expect(equipementsApi.retirerPersonnel).toHaveBeenCalledWith('jeton', 1, { keepalive: true })
  })
})
