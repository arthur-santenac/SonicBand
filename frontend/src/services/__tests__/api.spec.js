import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { apiFetch, quandSessionExpire } from '@/services/api'

function repondre(status, corps) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify(corps), { status })),
  )
}

describe('session expirée', () => {
  const rappel = vi.fn()

  beforeEach(() => quandSessionExpire(rappel))

  afterEach(() => {
    quandSessionExpire(null)
    rappel.mockReset()
    vi.unstubAllGlobals()
  })

  it('prévient quand le serveur refuse le jeton', async () => {
    repondre(401, { detail: 'Authentification requise.' })
    await expect(apiFetch('/api/groupes', { token: 'abc' })).rejects.toMatchObject({ status: 401 })
    expect(rappel).toHaveBeenCalledExactlyOnceWith('abc')
  })

  it('ne confond pas un mauvais mot de passe avec une session expirée', async () => {
    repondre(401, { detail: 'E-mail ou mot de passe incorrect.' })
    await expect(apiFetch('/api/auth/login', { method: 'POST', body: {} })).rejects.toThrow(
      'E-mail ou mot de passe incorrect.',
    )
    expect(rappel).not.toHaveBeenCalled()
  })

  it('ne déconnecte pas pour les autres erreurs', async () => {
    for (const status of [403, 404, 500]) {
      repondre(status, {})
      await expect(apiFetch('/api/groupes', { token: 'abc' })).rejects.toMatchObject({ status })
    }
    expect(rappel).not.toHaveBeenCalled()
  })
})
