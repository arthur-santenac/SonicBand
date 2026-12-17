import { afterEach, describe, expect, it, vi } from 'vitest'
import { useTheme } from '@/composables/useTheme'
import { authApi } from '@/services/auth'
import { calendrierApi } from '@/services/calendrier'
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
    await page.envoyer('form:has(#code-double-auth)')
    expect(authApi.reglerDoubleAuth).toHaveBeenCalledWith('jeton', true, '123456')
    expect(page.texte()).toContain('Activée :')
    expect(page.racine.querySelector('#code-double-auth')).toBe(null)
  })

  it('active les rappels par e-mail, si le serveur peut en envoyer', async () => {
    vi.spyOn(authApi, 'demanderCodeRappels').mockResolvedValue(null)
    vi.spyOn(authApi, 'reglerRappels').mockResolvedValue({ ...PAUL, rappels_email: true })
    page = await monterPage('/parametres')
    expect(page.racine.querySelector('#rappels-email').disabled).toBe(true)
    page.demonter()

    page = await monterPage('/parametres', {
      options: { courriel: true, google_client_id: null },
    })
    await page.cliquer(page.racine.querySelector('#rappels-email'))
    await page.saisir('#code-rappels', '123456')
    await page.envoyer('form:has(#code-rappels)')
    expect(authApi.reglerRappels).toHaveBeenCalledWith('jeton', true, '123456')
    expect(page.racine.querySelector('#rappels-email').checked).toBe(true)
  })

  it("crée puis supprime le lien d'abonnement au calendrier", async () => {
    vi.spyOn(calendrierApi, 'creerLien').mockResolvedValue('http://x/api/calendrier/abc.ics')
    vi.spyOn(calendrierApi, 'supprimerLien').mockResolvedValue(null)
    page = await monterPage('/parametres')
    await page.cliquer("Créer un lien d'abonnement")
    expect(page.racine.querySelector('#lien-calendrier').value).toContain('/api/calendrier/abc')
    expect(page.bouton('Remplacer le lien')).toBeDefined()
    await page.cliquer('Supprimer le lien')
    expect(calendrierApi.supprimerLien).toHaveBeenCalledWith('jeton')
    expect(page.racine.querySelector('#lien-calendrier')).toBeNull()
  })

  it('change le nom affiché', async () => {
    vi.spyOn(authApi, 'changerNom').mockResolvedValue({ ...PAUL, nom_user: 'Polo' })
    page = await monterPage('/parametres')
    expect(page.racine.querySelector('#nom-affiche').value).toBe('Paul')
    expect(page.bouton('Enregistrer').disabled).toBe(true)
    await page.saisir('#nom-affiche', ' Polo ')
    await page.envoyer()
    expect(authApi.changerNom).toHaveBeenCalledWith('jeton', 'Polo')
    expect(page.racine.querySelector('.subtitle').textContent).toContain('Polo')
    expect(page.texte()).toContain('Nom enregistré.')
  })

  it('change le mot de passe et garde la session', async () => {
    vi.spyOn(authApi, 'changerMotDePasse').mockResolvedValue({
      access_token: 'nouveau-jeton',
      utilisateur: PAUL,
    })
    page = await monterPage('/parametres')
    await page.saisir('#mdp-actuel', 'ancien-mdp')
    await page.saisir('#mdp-nouveau', 'nouveau-mdp')
    await page.saisir('#mdp-confirmation', 'autre-mdp')
    await page.envoyer('.mot-de-passe')
    expect(page.texte()).toContain('sont différents')
    expect(authApi.changerMotDePasse).not.toHaveBeenCalled()

    await page.saisir('#mdp-confirmation', 'nouveau-mdp')
    await page.envoyer('.mot-de-passe')
    expect(authApi.changerMotDePasse).toHaveBeenCalledWith('jeton', 'ancien-mdp', 'nouveau-mdp')
    expect(page.auth.token).toBe('nouveau-jeton')
    expect(page.texte()).toContain('Mot de passe changé.')
  })

  it('supprime le compte après confirmation du mot de passe', async () => {
    vi.spyOn(authApi, 'supprimerCompte').mockResolvedValue(null)
    page = await monterPage('/parametres')
    await page.cliquer('Supprimer mon compte')
    expect(authApi.supprimerCompte).not.toHaveBeenCalled()
    await page.saisir('#mdp-suppression', 'mon-mdp')
    await page.envoyer('.supprimer-compte form')
    expect(authApi.supprimerCompte).toHaveBeenCalledWith('jeton', { mot_de_passe: 'mon-mdp' })
    expect(page.auth.token).toBeNull()
    expect(page.router.currentRoute.value.name).toBe('login')
  })

  it("choisit la plateforme d'écoute préférée", async () => {
    vi.spyOn(authApi, 'choisirPlateforme').mockResolvedValue({
      ...PAUL,
      plateforme_musique: 'spotify',
    })
    page = await monterPage('/parametres')
    expect(page.bouton('YouTube').getAttribute('aria-pressed')).toBe('true')
    await page.cliquer('Spotify')
    expect(authApi.choisirPlateforme).toHaveBeenCalledWith('jeton', 'spotify')
    expect(page.bouton('Spotify').getAttribute('aria-pressed')).toBe('true')
  })
})
