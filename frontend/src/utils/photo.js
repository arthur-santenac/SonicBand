// Photo d'un groupe : vérification du fichier choisi et réduction avant l'envoi.

export const TYPES_PHOTO = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
export const TAILLE_MAX_PHOTO = 20 * 1024 * 1024 // avant réduction
export const COTE_PHOTO = 512

// Message d'erreur à afficher, ou '' si le fichier convient.
export function verifierPhoto(fichier) {
  if (!fichier) return 'Choisis une image.'
  if (!TYPES_PHOTO.includes(fichier.type)) return 'Choisis une image JPEG, PNG, WebP ou GIF.'
  if (fichier.size > TAILLE_MAX_PHOTO) return "L'image est trop lourde (20 Mo au maximum)."
  return ''
}

// Dimensions une fois le plus grand côté ramené à `max` (jamais agrandies).
export function dimensionsReduites(largeur, hauteur, max = COTE_PHOTO) {
  const ratio = Math.min(1, max / Math.max(largeur, hauteur))
  return {
    largeur: Math.max(1, Math.round(largeur * ratio)),
    hauteur: Math.max(1, Math.round(hauteur * ratio)),
  }
}

// Réduit la photo à 512 px de côté au plus, en JPEG : l'envoi et l'affichage restent rapides.
export async function reduirePhoto(fichier, max = COTE_PHOTO) {
  let image
  try {
    image = await createImageBitmap(fichier)
  } catch {
    throw new Error('Impossible de lire cette image. Essaie avec une autre photo.')
  }
  const { largeur, hauteur } = dimensionsReduites(image.width, image.height, max)
  const canvas = document.createElement('canvas')
  canvas.width = largeur
  canvas.height = hauteur
  const ctx = canvas.getContext('2d')
  // Fond blanc : les zones transparentes d'un PNG ne deviennent pas noires en JPEG.
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, largeur, hauteur)
  ctx.drawImage(image, 0, 0, largeur, hauteur)
  image.close?.()
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.85))
  if (!blob) throw new Error("Impossible de préparer l'image. Essaie avec une autre photo.")
  return blob
}
