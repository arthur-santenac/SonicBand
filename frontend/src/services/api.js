import { idClient } from '@/services/tempsReel'

const BASE_URL = import.meta.env.VITE_API_URL ?? ''

// Adresse complète d'un chemin de l'API, à ouvrir hors de l'application.
export const urlAbsolue = (chemin) => `${BASE_URL || location.origin}${chemin}`

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

function extractMessage(data, status) {
  const detail = data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const field = detail[0]?.loc?.at(-1)
    if (field === 'email') return 'Adresse e-mail invalide.'
    if (field === 'mot_de_passe' || field === 'nouveau')
      return 'Le mot de passe doit contenir au moins 8 caractères.'
    if (field === 'code') return 'Le code contient 6 chiffres.'
    if (field === 'nom') return 'Le nom affiché est obligatoire.'
    if (field === 'lien_youtube') return 'Le lien doit commencer par https://.'
    if (field === 'lien_spotify')
      return 'Le lien Spotify doit commencer par https://open.spotify.com/.'
    if (field === 'lien_apple')
      return 'Le lien Apple Music doit commencer par https://music.apple.com/.'
    if (field === 'fichiers') return 'Choisis au moins un fichier.'
    return 'Données invalides.'
  }
  if (status === 429) return 'Trop de demandes. Réessaie dans une minute.'
  return `Erreur serveur (${status}).`
}

let rappelSessionExpiree = null

// Appelle `rappel(jeton)` quand le serveur refuse un jeton (expiré, par exemple). Les services
// ne connaissent ni les stores ni le router : c'est main.js qui déconnecte.
export function quandSessionExpire(rappel) {
  rappelSessionExpiree = rappel
}

// `keepalive` : la requête aboutit même si la page se ferme.
async function envoyer(path, { method = 'GET', body, token, keepalive = false } = {}) {
  const options = { method, keepalive, headers: { Accept: 'application/json' } }
  if (body instanceof FormData) {
    // Envoi de fichiers : le navigateur fixe lui-même l'en-tête multipart.
    options.body = body
  } else if (body !== undefined) {
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(body)
  }
  if (token) options.headers.Authorization = `Bearer ${token}`
  // Le serveur ne préviendra pas cet onglet de sa propre modification (temps réel).
  if (method !== 'GET') options.headers['X-Client-Id'] = idClient()

  let response
  try {
    response = await fetch(`${BASE_URL}${path}`, options)
  } catch {
    throw new ApiError('Impossible de joindre le serveur. Le backend est-il lancé ?', 0)
  }
  if (!response.ok) {
    if (response.status === 401 && token) rappelSessionExpiree?.(token)
    const data = await response.json().catch(() => null)
    throw new ApiError(extractMessage(data, response.status), response.status)
  }
  return response
}

export async function apiFetch(path, options) {
  const response = await envoyer(path, options)
  return response.json().catch(() => null)
}

// Téléchargement d'un fichier protégé par le jeton (pièce jointe, par exemple).
export async function apiBlob(path, options) {
  const response = await envoyer(path, options)
  return response.blob()
}
