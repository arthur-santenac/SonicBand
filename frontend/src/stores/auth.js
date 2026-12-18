import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { authApi } from '@/services/auth'
import { useGroupesStore } from '@/stores/groupes'

const TOKEN_KEY = 'sonicband_token'

function readToken() {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

function writeToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // stockage indisponible (navigation privée…) : la session reste en mémoire
  }
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref(readToken())
  const user = ref(null)
  const sessionExpiree = ref(false) // affiche l'explication sur la page de connexion

  const isAuthenticated = computed(() => Boolean(token.value))

  function setSession(data) {
    token.value = data.access_token
    user.value = data.utilisateur
    sessionExpiree.value = false
    writeToken(data.access_token)
  }

  // N'ouvre pas de session : renvoie la demande { email, jeton_demande }, à garder en mémoire
  // pour valider le code reçu (voir validerInscription).
  async function register(nom, email, motDePasse) {
    return authApi.inscrire(nom, email, motDePasse)
  }

  async function validerInscription(demande, code) {
    setSession(await authApi.validerInscription(demande, code))
  }

  // Renvoie un jeton temporaire si le compte demande aussi un code (voir loginAvecCode).
  async function login(email, motDePasse) {
    const data = await authApi.connecter(email, motDePasse)
    if (data.jeton_code) return data.jeton_code
    setSession(data)
    return null
  }

  async function loginAvecCode(jetonCode, code) {
    setSession(await authApi.connecterAvecCode(jetonCode, code))
  }

  // Comme login : renvoie un jeton temporaire si le compte demande aussi un code.
  async function loginGoogle(jeton) {
    const data = await authApi.connecterGoogle(jeton)
    if (data.jeton_code) return data.jeton_code
    setSession(data)
    return null
  }

  async function fetchMe() {
    if (!token.value) return null
    try {
      user.value = await authApi.moi(token.value)
    } catch (err) {
      // 401 : la session est déjà fermée, voir quandSessionExpire dans main.js.
      if (err.status !== 401) throw err
    }
    return user.value
  }

  // Les autres sessions sont fermées ; le serveur renvoie un jeton pour garder celle-ci.
  async function changerMotDePasse(actuel, nouveau) {
    setSession(await authApi.changerMotDePasse(token.value, actuel, nouveau))
  }

  async function supprimerCompte(preuve) {
    await authApi.supprimerCompte(token.value, preuve)
    logout()
  }

  function logout() {
    token.value = null
    user.value = null
    writeToken(null)
    useGroupesStore().vider()
  }

  // Le serveur a refusé le jeton : déconnexion, avec une explication.
  function expirer() {
    logout()
    sessionExpiree.value = true
  }

  return {
    token,
    user,
    isAuthenticated,
    sessionExpiree,
    register,
    validerInscription,
    login,
    loginAvecCode,
    loginGoogle,
    fetchMe,
    changerMotDePasse,
    supprimerCompte,
    logout,
    expirer,
  }
})
