import { afterEach, describe, expect, it, vi } from 'vitest'
import { evenementsApi } from '@/services/evenements'
import { monterPage } from '@/tests/monter'

describe('adresses des groupes', () => {
  let page

  afterEach(() => {
    page.demonter()
    vi.restoreAllMocks()
  })

  it.each(['/groups/abc', '/groups/abc/equipment', '/groups/1/evenements/abc/infos'])(
    '%s affiche « Groupe introuvable » sans lien cassé',
    async (adresse) => {
      page = await monterPage(adresse)
      expect(page.racine.querySelector('h1').textContent).toBe('Groupe introuvable')
      expect(page.racine.innerHTML).not.toContain('NaN')
    },
  )

  it('une autre adresse inconnue affiche « Page introuvable »', async () => {
    page = await monterPage('/nimporte-quoi')
    expect(page.racine.querySelector('h1').textContent).toBe('Page introuvable')
  })

  it("la pastille du groupe est active sur les pages d'un évènement", async () => {
    vi.spyOn(evenementsApi, 'detail').mockReturnValue(new Promise(() => {}))
    page = await monterPage('/groups/1/evenements/5/infos')
    expect(page.racine.querySelector('.sidebar-bubble.active').title).toBe('Queen')
  })
})
