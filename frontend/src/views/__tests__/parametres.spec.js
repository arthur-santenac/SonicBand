import { afterEach, describe, expect, it, vi } from 'vitest'
import { useTheme } from '@/composables/useTheme'
import { authApi } from '@/services/auth'
import { PAUL, monterPage } from '@/tests/monter'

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

  it('active la double authentification après vérification du code', async () => {
    vi.spyOn(authApi, 'demanderCodeDoubleAuth').mockResolvedValue(null)
    vi.spyOn(authApi, 'reglerDoubleAuth').mockResolvedValue({ ...PAUL, double_auth: true })
    page = await monterPage('/parametres')
    await page.cliquer('Activer')
    await page.saisir('#code-double-auth', '123456')
    await page.envoyer()
    expect(authApi.reglerDoubleAuth).toHaveBeenCalledWith('jeton', true, '123456')
    expect(page.texte()).toContain('Activée :')
    expect(page.racine.querySelector('#code-double-auth')).toBe(null)
  })

  it('active les rappels par e-mail, si le serveur peut en envoyer', async () => {
    vi.spyOn(authApi, 'reglerRappels').mockResolvedValue({ ...PAUL, rappels_email: true })
    page = await monterPage('/parametres')
    expect(page.racine.querySelector('#rappels-email').disabled).toBe(true)
    page.demonter()

    page = await monterPage('/parametres', {
      options: { courriel: true, google_client_id: null },
    })
    await page.cliquer(page.racine.querySelector('#rappels-email'))
    expect(authApi.reglerRappels).toHaveBeenCalledWith('jeton', true)
    expect(page.racine.querySelector('#rappels-email').checked).toBe(true)
  })
})
