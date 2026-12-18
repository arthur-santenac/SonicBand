// Connexion temps réel avec le serveur (voir backend/temps_reel.py).
//
// Le serveur envoie { type: 'maj', code_grp } dès qu'une donnée change. Les pages abonnées
// (voir composables/useTempsReel.js) rechargent alors ce qu'elles affichent, sans
// recharger la page. Si la connexion tombe, elle est rétablie automatiquement, puis
// tout est rechargé une fois pour rattraper ce qui a pu changer entre-temps.

const BASE_URL = import.meta.env.VITE_API_URL ?? ''
const DELAI_MAX_RECONNEXION = 30_000
const INTERVALLE_PING = 25_000

function nouvelId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID()
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

// Identifiant de cet onglet : envoyé avec chaque modification, pour que le serveur
// ne prévienne pas l'onglet qui vient de la faire.
const ID_CLIENT = nouvelId()

export function idClient() {
  return ID_CLIENT
}

const abonnes = new Set()
let socket = null
let jeton = null
let tentatives = 0
let dejaConnecte = false
let minuterieReconnexion = null
let minuteriePing = null

export function urlTempsReel(base = BASE_URL, page = globalThis.location?.href) {
  const url = new URL('/api/temps-reel', base || page)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  return url.toString()
}

// Transmet un message à tous les abonnés (exporté pour les tests).
export function prevenir(evenement) {
  for (const rappel of abonnes) {
    try {
      rappel(evenement)
    } catch (err) {
      console.error(err)
    }
  }
}

function nettoyerMinuteries() {
  clearTimeout(minuterieReconnexion)
  clearInterval(minuteriePing)
  minuterieReconnexion = null
  minuteriePing = null
}

function ouvrir() {
  if (!jeton || typeof WebSocket === 'undefined') return
  const ws = new WebSocket(urlTempsReel())
  socket = ws

  ws.onopen = () => {
    ws.send(JSON.stringify({ token: jeton, client: ID_CLIENT }))
  }

  ws.onmessage = (message) => {
    let evenement
    try {
      evenement = JSON.parse(message.data)
    } catch {
      return
    }
    if (evenement.type === 'pret') {
      tentatives = 0
      clearInterval(minuteriePing)
      minuteriePing = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send('ping')
      }, INTERVALLE_PING)
      // Après une coupure, on a pu manquer des changements : on recharge tout.
      if (dejaConnecte) prevenir({ type: 'maj', code_grp: null })
      dejaConnecte = true
    } else if (evenement.type === 'maj') {
      prevenir(evenement)
    }
  }

  ws.onclose = (fermeture) => {
    if (socket !== ws) return
    socket = null
    clearInterval(minuteriePing)
    // 1008 : jeton refusé (expiré…) ; inutile de réessayer avec le même.
    if (!jeton || fermeture.code === 1008) return
    const delai = Math.min(DELAI_MAX_RECONNEXION, 1000 * 2 ** tentatives)
    tentatives += 1
    minuterieReconnexion = setTimeout(ouvrir, delai)
  }
}

// Ouvre la connexion pour l'utilisateur connecté (ou la rouvre si le jeton a changé).
export function demarrer(token) {
  if (token === jeton && socket) return
  arreter()
  jeton = token
  tentatives = 0
  ouvrir()
}

export function arreter() {
  jeton = null
  dejaConnecte = false
  nettoyerMinuteries()
  if (socket) {
    const ws = socket
    socket = null
    ws.close()
  }
}

// Appelle `rappel(evenement)` à chaque changement ; renvoie la fonction de désabonnement.
export function abonner(rappel) {
  abonnes.add(rappel)
  return () => abonnes.delete(rappel)
}
