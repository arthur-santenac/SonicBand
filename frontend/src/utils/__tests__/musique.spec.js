import { describe, expect, it } from 'vitest'
import { libelleLien, liensEcoute, rechercheEcoute } from '../musique'

const morceau = {
  titre_song: 'Lithium',
  compositeur: 'Nirvana',
  lien_youtube: 'https://youtu.be/x',
  lien_spotify: 'https://open.spotify.com/track/y',
  lien_apple: null,
}

describe("liens d'écoute", () => {
  it('met la plateforme préférée en premier', () => {
    expect(liensEcoute(morceau, null).map((l) => l.libelle)).toEqual(['YouTube', 'Spotify'])
    expect(liensEcoute(morceau, 'spotify').map((l) => l.libelle)).toEqual(['Spotify', 'YouTube'])
  })

  it('ignore un lien qui ne mène pas à une page web', () => {
    expect(liensEcoute({ lien_youtube: 'javascript:alert(1)' }, null)).toEqual([])
  })

  it('cherche le morceau sur la plateforme préférée quand il n’a pas de lien', () => {
    expect(rechercheEcoute(morceau, 'apple').url).toBe(
      'https://music.apple.com/fr/search?term=Lithium%20Nirvana',
    )
    expect(rechercheEcoute(morceau, null).libelle).toBe('YouTube')
  })

  it('nomme le site d’un autre lien', () => {
    expect(libelleLien('https://www.deezer.com/track/1')).toBe('Deezer')
    expect(libelleLien('pas une adresse')).toBe('Lien')
  })
})
