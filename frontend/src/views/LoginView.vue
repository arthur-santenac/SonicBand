<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import CadreAuth from '@/components/CadreAuth.vue'
import ChampCode from '@/components/ChampCode.vue'
import ConnexionGoogle from '@/components/ConnexionGoogle.vue'
import { useAction } from '@/composables/useAction'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'

const email = ref('')
const password = ref('')
// Double authentification : jeton temporaire, en attendant le code reçu par e-mail.
// Il peut venir de la page d'inscription (connexion Google), par l'historique, pas l'URL.
const jetonCode = ref(window.history.state?.jetonCode ?? null)
const code = ref('')
const codeRenvoye = ref(false)
const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const { enCours: loading, erreur: error, lancer } = useAction()

const handleLogin = () =>
  lancer(async () => {
    jetonCode.value = await auth.login(email.value, password.value)
    if (!jetonCode.value) router.push('/home')
  })

const handleCode = () =>
  lancer(async () => {
    await auth.loginAvecCode(jetonCode.value, code.value)
    router.push('/home')
  })

const renvoyer = () =>
  lancer(async () => {
    await authApi.renvoyerCode(jetonCode.value)
    codeRenvoye.value = true
  })

function annulerCode() {
  jetonCode.value = null
  code.value = ''
  password.value = ''
  codeRenvoye.value = false
  error.value = ''
}

const goToRegister = () => {
  router.push('/register')
}
</script>

<template>
  <CadreAuth
    v-if="jetonCode"
    titre="Code de connexion"
    sous-titre="Un code vient d'être envoyé à ton adresse e-mail. Il est valable 10 minutes."
  >
    <form class="auth-form" @submit.prevent="handleCode">
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
      <p v-else-if="codeRenvoye" class="auth-info" role="status">Nouveau code envoyé.</p>
      <ChampCode v-model="code" />
      <button type="submit" class="btn btn-primary" :disabled="loading">Se connecter</button>
      <button type="button" class="btn btn-secondary" :disabled="loading" @click="renvoyer">
        Renvoyer un code
      </button>
    </form>
    <div class="auth-footer">
      <a href="#" class="link" @click.prevent="annulerCode">Retour à la connexion</a>
    </div>
  </CadreAuth>

  <CadreAuth v-else titre="Connexion">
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

    <ConnexionGoogle @code="jetonCode = $event" />

    <hr class="auth-divider" />

    <div class="auth-alt">
      <p>Pas encore de compte ?</p>
      <button type="button" class="btn btn-secondary" @click="goToRegister">Créer un compte</button>
    </div>
  </CadreAuth>
</template>
