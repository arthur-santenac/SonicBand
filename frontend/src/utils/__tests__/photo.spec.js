import { describe, expect, it } from 'vitest'
import { dimensionsReduites, verifierPhoto } from '@/utils/photo'

const fichier = (type, size = 1000) => ({ type, size })

describe('verifierPhoto', () => {
  it('accepte les formats courants', () => {
    for (const type of ['image/jpeg', 'image/png', 'image/webp', 'image/gif']) {
      expect(verifierPhoto(fichier(type))).toBe('')
    }
  })

  it('refuse un fichier absent, un autre format ou trop lourd', () => {
    expect(verifierPhoto(null)).toBe('Choisis une image.')
    expect(verifierPhoto(fichier('image/svg+xml'))).toMatch(/JPEG, PNG, WebP ou GIF/)
    expect(verifierPhoto(fichier('application/pdf'))).toMatch(/JPEG, PNG, WebP ou GIF/)
    expect(verifierPhoto(fichier('image/png', 21 * 1024 * 1024))).toMatch(/trop lourde/)
  })
})

describe('dimensionsReduites', () => {
  it('ramène le plus grand côté à 512 px en gardant les proportions', () => {
    expect(dimensionsReduites(4000, 3000)).toEqual({ largeur: 512, hauteur: 384 })
    expect(dimensionsReduites(1080, 1920)).toEqual({ largeur: 288, hauteur: 512 })
  })

  it("n'agrandit jamais une petite image", () => {
    expect(dimensionsReduites(200, 100)).toEqual({ largeur: 200, hauteur: 100 })
  })

  it('garde au moins 1 px de côté', () => {
    expect(dimensionsReduites(10000, 1)).toEqual({ largeur: 512, hauteur: 1 })
  })
})
