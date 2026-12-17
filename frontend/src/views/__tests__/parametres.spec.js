import { afterEach, describe, expect, it, vi } from 'vitest'
import { useTheme } from '@/composables/useTheme'
import { monterPage } from '@/tests/monter'

let page

afterEach(() => {
  page.demonter()
  vi.restoreAllMocks()
  useTheme().choix.value = 'auto'
})

describe('paramètres', () => {
  it('le mode sombre est appliqué et retenu', async () => {
    page = await monterPage('/parametres')
    expect(page.texte()).toContain('paul@example.test')
    expect(document.documentElement.dataset.theme).toBe('clair')

    await page.cliquer('Sombre')
    expect(document.documentElement.dataset.theme).toBe('sombre')
    expect(localStorage.getItem('sonicband_theme')).toBe('sombre')
    expect(page.bouton('Sombre').getAttribute('aria-pressed')).toBe('true')

    await page.cliquer('Clair')
    expect(document.documentElement.dataset.theme).toBe('clair')
  })
})
