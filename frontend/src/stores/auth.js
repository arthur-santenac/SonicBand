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

  async function register(nom, email, motDePasse) {
    setSession(await authApi.inscrire(nom, email, motDePasse))
  }

  async function login(email, motDePasse) {
    setSession(await authApi.connecter(email, motDePasse))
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
    login,
    fetchMe,
    logout,
    expirer,
  }
})
