import { describe, expect, it } from 'vitest'
import {
  NB_MAX_PJ,
  TAILLE_MAX_MO,
  iconeFichier,
  tailleLisible,
  verifierFichiers,
} from '@/utils/fichiers'

const Mo = 1024 * 1024

describe('tailleLisible', () => {
  it('affiche les octets, Ko et Mo à la française', () => {
    expect(tailleLisible(512)).toBe('512 o')
    expect(tailleLisible(2048)).toBe('2 Ko')
    expect(tailleLisible(3.4 * Mo)).toBe('3,4 Mo')
  })
})

describe('iconeFichier', () => {
  it('choisit une icône selon le type ou l’extension', () => {
    expect(iconeFichier({ type_mime: 'audio/mpeg' })).toBe('🎵')
    expect(iconeFichier({ type_mime: 'video/mp4' })).toBe('🎬')
    expect(iconeFichier({ type_mime: 'image/png' })).toBe('🖼️')
    expect(iconeFichier({ type_mime: 'application/pdf' })).toBe('📄')
    expect(iconeFichier({ nom_fichier: 'Partition.PDF' })).toBe('📄')
    expect(iconeFichier({})).toBe('📎')
  })
})

describe('verifierFichiers', () => {
  it('accepte des fichiers dans les limites', () => {
    expect(verifierFichiers([{ name: 'a.mp3', size: 1000 }], NB_MAX_PJ - 1)).toBe('')
  })

  it('refuse plus de pièces jointes que la limite', () => {
    expect(verifierFichiers([{ name: 'a', size: 1 }], NB_MAX_PJ)).toBe(
      `Un morceau peut avoir au plus ${NB_MAX_PJ} pièces jointes.`,
    )
  })

  it('refuse un fichier trop gros ou vide', () => {
    expect(verifierFichiers([{ name: 'gros.wav', size: TAILLE_MAX_MO * Mo + 1 }])).toBe(
      `« gros.wav » dépasse ${TAILLE_MAX_MO} Mo.`,
    )
    expect(verifierFichiers([{ name: 'vide.txt', size: 0 }])).toBe('« vide.txt » est vide.')
  })
})
