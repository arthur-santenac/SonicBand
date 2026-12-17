import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/services/api'
import { authApi } from '@/services/auth'
import { PAUL, monterPage } from '@/tests/monter'

const SESSION = { access_token: 'nouveau', utilisateur: PAUL }
let page

afterEach(() => {
  page.demonter()
  vi.restoreAllMocks()
})

describe('page de connexion', () => {
  it("connecte l'utilisateur et ouvre l'accueil", async () => {
    vi.spyOn(authApi, 'connecter').mockResolvedValue(SESSION)
    page = await monterPage('/', { connecte: false })
    await page.saisir('#email', 'paul@example.test')
    await page.saisir('#password', 'motdepasse')
    await page.envoyer()

    expect(authApi.connecter).toHaveBeenCalledWith('paul@example.test', 'motdepasse')
    expect(page.router.currentRoute.value.name).toBe('home')
    expect(page.texte()).toContain('Salut Paul')
  })

  it('demande le code si la double authentification est activée', async () => {
    vi.spyOn(authApi, 'connecter').mockResolvedValue({ jeton_code: 'attente' })
    vi.spyOn(authApi, 'renvoyerCode').mockResolvedValue(null)
    vi.spyOn(authApi, 'connecterAvecCode')
      .mockRejectedValueOnce(new ApiError('Code incorrect ou expiré.', 400))
      .mockResolvedValue(SESSION)
    page = await monterPage('/', { connecte: false })
    await page.envoyer()
    expect(page.auth.isAuthenticated).toBe(false)
    expect(page.texte()).toContain('Code de connexion')

    await page.cliquer('Renvoyer')
    expect(authApi.renvoyerCode).toHaveBeenCalledWith('attente')
    expect(page.texte()).toContain('Nouveau code envoyé')

    await page.saisir('#code', '123456')
    await page.envoyer()
    expect(page.racine.querySelector('[role="alert"]').textContent).toContain('Code incorrect')
    await page.envoyer()
    expect(authApi.connecterAvecCode).toHaveBeenCalledWith('attente', '123456')
    expect(page.router.currentRoute.value.name).toBe('home')
  })

  it('affiche le refus du serveur et reste sur la page', async () => {
    vi.spyOn(authApi, 'connecter').mockRejectedValue(new ApiError('E-mail incorrect.', 401))
    page = await monterPage('/', { connecte: false })
    await page.envoyer()

    expect(page.racine.querySelector('[role="alert"]').textContent).toBe('E-mail incorrect.')
    expect(page.router.currentRoute.value.name).toBe('login')
  })

  it('un visiteur est renvoyé à la connexion, un utilisateur connecté à son accueil', async () => {
    page = await monterPage('/home', { connecte: false })
    expect(page.router.currentRoute.value.name).toBe('login')
    page.demonter()
    page = await monterPage('/')
    expect(page.router.currentRoute.value.name).toBe('home')
  })
})

describe("page d'inscription", () => {
  it('crée le compte et connecte', async () => {
    vi.spyOn(authApi, 'inscrire').mockResolvedValue(SESSION)
    page = await monterPage('/register', { connecte: false })
    const champs = page.racine.querySelectorAll('input')
    for (const [i, valeur] of ['Paul', 'paul@example.test', 'motdepasse'].entries()) {
      champs[i].value = valeur
      champs[i].dispatchEvent(new Event('input'))
    }
    await page.envoyer()

    expect(authApi.inscrire).toHaveBeenCalledWith('Paul', 'paul@example.test', 'motdepasse')
    expect(page.router.currentRoute.value.name).toBe('home')
  })
})

describe('mot de passe oublié', () => {
  it('envoie un code puis change le mot de passe', async () => {
    vi.spyOn(authApi, 'oublierMotDePasse').mockResolvedValue(null)
    vi.spyOn(authApi, 'reinitialiser')
      .mockRejectedValueOnce(new ApiError('Code incorrect ou expiré.', 400))
      .mockResolvedValue(null)
    page = await monterPage('/', { connecte: false })
    await page.cliquer('Mot de passe oublié')
    await vi.waitFor(() => expect(page.texte()).toContain('Recevoir un code'))

    await page.saisir('#email', 'paul@example.test')
    await page.envoyer()
    expect(authApi.oublierMotDePasse).toHaveBeenCalledWith('paul@example.test')

    await page.saisir('#code', '123456')
    await page.saisir('#password', 'nouveau-mdp')
    await page.envoyer()
    expect(page.racine.querySelector('[role="alert"]').textContent).toContain('Code incorrect')

    await page.envoyer()
    expect(authApi.reinitialiser).toHaveBeenLastCalledWith(
      'paul@example.test',
      '123456',
      'nouveau-mdp',
    )
    expect(page.router.currentRoute.value.name).toBe('login')
    expect(page.texte()).toContain('Ton mot de passe est changé')
  })
})
