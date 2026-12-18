import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import AidePage from '@/components/ui/AidePage.vue'

describe("AidePage, l'ampoule de l'en-tête", () => {
  let app, racine

  const bouton = () => racine.querySelector('button')
  const bulle = () => racine.querySelector('#bulle-aide')

  async function cliquer() {
    bouton().click()
    await nextTick()
  }

  beforeEach(() => {
    racine = document.createElement('div')
    document.body.append(racine)
    app = createApp({ render: () => h(AidePage, null, () => h('li', 'Une règle de la page')) })
    app.mount(racine)
  })

  afterEach(() => {
    app.unmount()
    racine.remove()
  })

  it("s'ouvre et se ferme au clic sur l'ampoule", async () => {
    expect(bulle()).toBeNull()
    expect(bouton().getAttribute('aria-expanded')).toBe('false')

    await cliquer()
    expect(bulle().textContent).toContain('Une règle de la page')
    expect(bouton().getAttribute('aria-expanded')).toBe('true')

    await cliquer()
    expect(bulle()).toBeNull()
  })

  it('se ferme avec Échap', async () => {
    await cliquer()
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await nextTick()
    expect(bulle()).toBeNull()
  })

  it("se ferme au clic à l'extérieur, pas au clic dans la bulle", async () => {
    await cliquer()
    bulle().dispatchEvent(new Event('pointerdown', { bubbles: true }))
    await nextTick()
    expect(bulle()).not.toBeNull()

    document.body.dispatchEvent(new Event('pointerdown', { bubbles: true }))
    await nextTick()
    expect(bulle()).toBeNull()
  })
})
