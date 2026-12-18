import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '@/services/api'
import { authApi } from '@/services/auth'
import * as serviceGoogle from '@/services/google'
import { PAUL, attendre, monterPage } from '@/tests/monter'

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

describe('connexion avec Google', () => {
  // Faux script de Google : `choisir` simule le choix d'un compte dans sa fenêtre.
  function fauxGoogle() {
    const id = { renderButton: vi.fn() }
    id.initialize = vi.fn(({ callback }) => {
      id.choisir = () => callback({ credential: 'jeton-google' })
    })
    vi.spyOn(serviceGoogle, 'chargerGoogle').mockResolvedValue(id)
    return id
  }
  const options = { courriel: false, google_client_id: 'client' }

  it('est masquée si le serveur ne la propose pas', async () => {
    const google = fauxGoogle()
    page = await monterPage('/', { connecte: false })
    expect(google.renderButton).not.toHaveBeenCalled()
  })

  it("affiche l'erreur du serveur, puis connecte", async () => {
    const google = fauxGoogle()
    vi.spyOn(authApi, 'connecterGoogle')
      .mockRejectedValueOnce(new ApiError('Un compte existe déjà avec cet e-mail.', 409))
      .mockResolvedValue(SESSION)
    page = await monterPage('/', { connecte: false, options })
    expect(google.renderButton).toHaveBeenCalledOnce()
    google.choisir()
    await attendre()
    expect(page.racine.querySelector('[role="alert"]').textContent).toContain('existe déjà')
    google.choisir()
    await attendre()
    expect(authApi.connecterGoogle).toHaveBeenCalledWith('jeton-google')
    expect(page.router.currentRoute.value.name).toBe('home')
  })

  it('demande le code si la double authentification est activée', async () => {
    const google = fauxGoogle()
    vi.spyOn(authApi, 'connecterGoogle').mockResolvedValue({ jeton_code: 'attente' })
    vi.spyOn(authApi, 'connecterAvecCode').mockResolvedValue(SESSION)
    page = await monterPage('/', { connecte: false, options })
    google.choisir()
    await attendre()
    expect(page.auth.isAuthenticated).toBe(false)
    expect(page.texte()).toContain('Code de connexion')
    await page.saisir('#code', '123456')
    await page.envoyer()
    expect(authApi.connecterAvecCode).toHaveBeenCalledWith('attente', '123456')
    expect(page.router.currentRoute.value.name).toBe('home')
  })

  it("depuis l'inscription, le code se tape sur la page de connexion", async () => {
    const google = fauxGoogle()
    vi.spyOn(authApi, 'connecterGoogle').mockResolvedValue({ jeton_code: 'attente' })
    vi.spyOn(authApi, 'connecterAvecCode').mockResolvedValue(SESSION)
    page = await monterPage('/register', { connecte: false, options })
    google.choisir()
    await attendre()
    expect(page.router.currentRoute.value.name).toBe('login')
    expect(page.router.currentRoute.value.fullPath).not.toContain('attente')
    expect(page.texte()).toContain('Code de connexion')
    await page.saisir('#code', '123456')
    await page.envoyer()
    expect(authApi.connecterAvecCode).toHaveBeenCalledWith('attente', '123456')
  })

  it('se relie dans les paramètres après le mot de passe', async () => {
    const google = fauxGoogle()
    vi.spyOn(authApi, 'lierGoogle').mockResolvedValue({ ...PAUL, google_lie: true })
    page = await monterPage('/parametres', { options })
    expect(google.renderButton).not.toHaveBeenCalled()
    await page.saisir('#mdp-google', 'secret')
    google.choisir()
    await attendre()
    expect(authApi.lierGoogle).toHaveBeenCalledWith('jeton', 'jeton-google', 'secret')
    expect(page.texte()).toContain('Ne plus utiliser Google')
  })
})

describe("page d'inscription", () => {
  const AVEC_COURRIEL = { courriel: true, google_client_id: null }

  async function remplir() {
    await page.saisir('#name', 'Paul')
    await page.saisir('#email', 'paul@example.test')
    await page.saisir('#password', 'motdepasse')
    await page.envoyer()
  }

  it("demande le code reçu par e-mail, puis ouvre l'accueil", async () => {
    vi.spyOn(authApi, 'inscrire').mockResolvedValue({
      email: 'paul@example.test',
      jeton_demande: 'jeton-de-la-demande',
    })
    vi.spyOn(authApi, 'validerInscription').mockResolvedValue(SESSION)
    page = await monterPage('/register', { connecte: false, options: AVEC_COURRIEL })
    await remplir()

    expect(authApi.inscrire).toHaveBeenCalledWith('Paul', 'paul@example.test', 'motdepasse')
    expect(page.auth.isAuthenticated).toBe(false)
    expect(page.texte()).toContain('Confirme ton adresse')
    expect(page.texte()).toContain('On a envoyé un code à paul@example.test')

    await page.saisir('#code', '123456')
    await page.envoyer()
    expect(authApi.validerInscription).toHaveBeenCalledWith(
      { email: 'paul@example.test', jeton_demande: 'jeton-de-la-demande' },
      '123456',
    )
    expect(page.router.currentRoute.value.name).toBe('home')
  })

  it("renvoie un code, affiche un code refusé et permet de changer d'adresse", async () => {
    vi.spyOn(authApi, 'inscrire').mockResolvedValue({
      email: 'paul@example.test',
      jeton_demande: 'jeton-de-la-demande',
    })
    vi.spyOn(authApi, 'renvoyerCodeInscription').mockResolvedValue(null)
    vi.spyOn(authApi, 'validerInscription').mockRejectedValue(
      new ApiError('Code incorrect ou expiré.', 400),
    )
    page = await monterPage('/register', { connecte: false, options: AVEC_COURRIEL })
    await remplir()

    await page.cliquer('Renvoyer un code')
    expect(authApi.renvoyerCodeInscription).toHaveBeenCalledWith({
      email: 'paul@example.test',
      jeton_demande: 'jeton-de-la-demande',
    })
    expect(page.texte()).toContain('Nouveau code envoyé')

    await page.saisir('#code', '123456')
    await page.envoyer()
    expect(page.racine.querySelector('[role="alert"]').textContent).toContain('Code incorrect')
    expect(page.auth.isAuthenticated).toBe(false)
    expect(page.router.currentRoute.value.name).toBe('register')

    await page.cliquer("Changer d'adresse")
    expect(page.racine.querySelector('#name').value).toBe('Paul')
    expect(page.racine.querySelector('#email').value).toBe('paul@example.test')
    expect(page.racine.querySelector('#password').value).toBe('')
  })

  it("masque le formulaire si le serveur n'envoie pas d'e-mails", async () => {
    page = await monterPage('/register', { connecte: false })
    expect(page.racine.querySelector('form')).toBeNull()
    expect(page.texte()).toContain("L'inscription par e-mail n'est pas disponible sur ce serveur.")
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
    await vi.waitFor(() => expect(page.texte()).toContain('Recevoir un code'), { timeout: 4000 })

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
