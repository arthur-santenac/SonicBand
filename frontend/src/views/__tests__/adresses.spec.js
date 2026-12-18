import { afterEach, describe, expect, it, vi } from 'vitest'
import { evenementsApi } from '@/services/evenements'
import { codeEvenement, concert } from '@/tests/donnees'
import { ADRESSE_QUEEN, QUEEN, attendre, monterPage } from '@/tests/monter'

const CONCERT = `${ADRESSE_QUEEN}/evenements/concert-a-la-cave-${codeEvenement(5)}`

describe('adresses des groupes', () => {
  let page

  afterEach(() => {
    page.demonter()
    vi.restoreAllMocks()
  })

  it.each([
    '/groups/abc',
    '/groups/1',
    '/groups/abc/equipment',
    `${ADRESSE_QUEEN}/evenements/abc/infos`,
    '/groups/1/evenements/5/infos',
  ])('%s affiche « Groupe introuvable » sans lien cassé', async (adresse) => {
    page = await monterPage(adresse)
    expect(page.racine.querySelector('h1').textContent).toBe('Groupe introuvable')
    expect(page.racine.innerHTML).not.toContain('NaN')
    expect(page.router.currentRoute.value.fullPath).toBe(adresse)
  })

  it("un code inconnu affiche « Groupe introuvable » sans appeler l'API", async () => {
    vi.spyOn(evenementsApi, 'aVenir')
    page = await monterPage('/groups/queen-Zz9Yy8Xx7W')
    expect(page.texte()).toContain('Groupe introuvable')
    expect(evenementsApi.aVenir).not.toHaveBeenCalled()
  })

  it('une autre adresse inconnue affiche « Page introuvable »', async () => {
    page = await monterPage('/nimporte-quoi')
    expect(page.racine.querySelector('h1').textContent).toBe('Page introuvable')
  })

  it("la pastille du groupe est active sur les pages d'un évènement", async () => {
    vi.spyOn(evenementsApi, 'detail').mockReturnValue(new Promise(() => {}))
    page = await monterPage(`${CONCERT}/infos`)
    expect(page.racine.querySelector('.sidebar-bubble.active').title).toBe('Queen')
  })

  it("les liens vers le groupe portent son nom et son code, pas l'id", async () => {
    page = await monterPage('/home')
    const pastille = page.racine.querySelector('.sidebar-bubble[title="Queen"]')
    expect(pastille.getAttribute('href')).toBe(ADRESSE_QUEEN)
  })

  it("un ancien nom dans l'adresse est remplacé par le nom actuel", async () => {
    vi.spyOn(evenementsApi, 'aVenir').mockResolvedValue([])
    page = await monterPage(`/groups/ancien-nom-${QUEEN.code_grp}?tab=apercu#haut`)
    await attendre()
    expect(page.router.currentRoute.value.fullPath).toBe(`${ADRESSE_QUEEN}?tab=apercu#haut`)
    expect(page.racine.querySelector('h1').textContent).toBe('Queen')
  })

  it("un ancien titre d'évènement est remplacé par le titre actuel", async () => {
    vi.spyOn(evenementsApi, 'detail').mockResolvedValue(concert())
    page = await monterPage(
      `/groups/vieux-${QUEEN.code_grp}/evenements/x-${codeEvenement(5)}/infos`,
    )
    await attendre()
    expect(page.router.currentRoute.value.fullPath).toBe(`${CONCERT}/infos`)
    expect(evenementsApi.detail).toHaveBeenCalledTimes(1)
    expect(evenementsApi.detail).toHaveBeenCalledWith('jeton', QUEEN.code_grp, codeEvenement(5))
  })
})
