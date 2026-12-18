<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import CadreAuth from '@/components/CadreAuth.vue'
import ConnexionGoogle from '@/components/ConnexionGoogle.vue'
import { useAction } from '@/composables/useAction'
import { useAuthStore } from '@/stores/auth'

const name = ref('')
const email = ref('')
const password = ref('')
const router = useRouter()
const auth = useAuthStore()
const { enCours: loading, erreur: error, lancer } = useAction()

const handleRegister = () =>
  lancer(async () => {
    await auth.register(name.value, email.value, password.value)
    router.push('/home')
  })

const goToLogin = () => {
  router.push('/')
}

// Compte Google déjà existant, avec la double authentification : le code se tape sur la
// page de connexion. Le jeton passe par l'historique, jamais par l'URL.
const demanderCode = (jetonCode) => router.push({ name: 'login', state: { jetonCode } })
</script>

<template>
  <CadreAuth titre="Créer un compte" sous-titre="Un seul compte pour tous tes groupes.">
    <form class="auth-form" @submit.prevent="handleRegister">
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>

      <div class="field">
        <label for="name">Nom affiché</label>
        <input
          id="name"
          v-model="name"
          type="text"
          placeholder="Paul"
          autocomplete="nickname"
          required
        />
      </div>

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
        <label for="password">Mot de passe</label>
        <input
          id="password"
          v-model="password"
          type="password"
          placeholder="8 caractères minimum"
          minlength="8"
          autocomplete="new-password"
          required
        />
      </div>

      <button type="submit" class="btn btn-primary" :disabled="loading">
        {{ loading ? 'Création…' : 'Créer mon compte' }}
      </button>
    </form>

    <ConnexionGoogle texte="signup_with" @code="demanderCode" />

    <div class="auth-footer">
      <a href="#" class="link" @click.prevent="goToLogin">Déjà un compte ? Se connecter</a>
    </div>
  </CadreAuth>
</template>
