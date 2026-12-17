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

  const isAuthenticated = computed(() => Boolean(token.value))

  function setSession(data) {
    token.value = data.access_token
    user.value = data.utilisateur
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
      if (err.status === 401) logout()
      else throw err
    }
    return user.value
  }

  function logout() {
    token.value = null
    user.value = null
    writeToken(null)
    useGroupesStore().vider()
  }

  return { token, user, isAuthenticated, register, login, fetchMe, logout }
})
