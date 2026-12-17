import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { quandSessionExpire } from './services/api'
import { useAuthStore } from './stores/auth'

const app = createApp(App)

app.use(createPinia())
app.use(router)

quandSessionExpire((jeton) => {
  const auth = useAuthStore()
  // Réponse tardive d'une session précédente : l'utilisateur s'est reconnecté depuis.
  if (auth.token !== jeton) return
  auth.expirer()
  // Au premier chargement, aucune page n'est encore affichée : le router redirige lui-même.
  if (router.currentRoute.value.meta.requiresAuth) router.push({ name: 'login' })
})

app.mount('#app')
