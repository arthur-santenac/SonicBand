<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import CadreAuth from '@/components/CadreAuth.vue'
import { useAction } from '@/composables/useAction'
import { useAuthStore } from '@/stores/auth'

const email = ref('')
const password = ref('')
const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const { enCours: loading, erreur: error, lancer } = useAction()

const handleLogin = () =>
  lancer(async () => {
    await auth.login(email.value, password.value)
    router.push('/home')
  })

const goToRegister = () => {
  router.push('/register')
}
</script>

<template>
  <CadreAuth titre="Connexion">
    <form class="auth-form" @submit.prevent="handleLogin">
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
      <p v-else-if="auth.sessionExpiree" class="auth-info" role="status">
        Ta session a expiré, reconnecte-toi.
      </p>
      <p v-else-if="route.query.motDePasse" class="auth-info" role="status">
        Ton mot de passe est changé. Connecte-toi avec le nouveau.
      </p>

      <div class="field">
        <label for="email">Adresse e-mail</label>
        <input
          id="email"
          v-model="email"
          type="email"
          placeholder="paul@exemple.fr"
          autocomplete="email"
          required
        />
      </div>

      <div class="field">
        <div class="field-row">
          <label for="password">Mot de passe</label>
          <RouterLink to="/mot-de-passe-oublie" class="link">Mot de passe oublié ?</RouterLink>
        </div>
        <input
          id="password"
          v-model="password"
          type="password"
          placeholder="••••••••"
          autocomplete="current-password"
          required
        />
      </div>

      <button type="submit" class="btn btn-primary" :disabled="loading">
        {{ loading ? 'Connexion…' : 'Se connecter' }}
      </button>
    </form>

    <hr class="auth-divider" />

    <div class="auth-alt">
      <p>Pas encore de compte ?</p>
      <button type="button" class="btn btn-secondary" @click="goToRegister">Créer un compte</button>
    </div>
  </CadreAuth>
</template>
