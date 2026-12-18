import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import MenuActions from '@/components/ui/MenuActions.vue'

describe('MenuActions, le menu « ⋯ » d’une ligne', () => {
  let app, racine, modifier

  const declencheur = () => racine.querySelector('.declencheur')
  const menu = () => racine.querySelector('[role="menu"]')

  async function ouvrir() {
    declencheur().click()
    await nextTick()
  }

  beforeEach(() => {
    modifier = vi.fn()
    racine = document.createElement('div')
    document.body.append(racine)
    app = createApp({
      render: () =>
        h(MenuActions, { libelle: 'Actions pour Innuendo' }, () => [
          h('button', { type: 'button', onClick: modifier }, 'Modifier'),
        ]),
    })
    app.mount(racine)
  })

  afterEach(() => {
    app.unmount()
    racine.remove()
  })

  it('s’ouvre, lance l’action choisie et se referme', async () => {
    expect(menu()).toBeNull()
    expect(declencheur().getAttribute('aria-label')).toBe('Actions pour Innuendo')
    await ouvrir()
    expect(declencheur().getAttribute('aria-expanded')).toBe('true')
    menu().querySelector('button').click()
    await nextTick()
    expect(modifier).toHaveBeenCalledOnce()
    expect(menu()).toBeNull()
  })

  it('se ferme avec Échap ou un clic ailleurs', async () => {
    await ouvrir()
    menu().dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await nextTick()
    expect(menu()).toBeNull()

    await ouvrir()
    document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))
    await nextTick()
    expect(menu()).toBeNull()
  })
})
