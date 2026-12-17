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
