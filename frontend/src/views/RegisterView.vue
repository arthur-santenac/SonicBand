<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import CadreAuth from '@/components/CadreAuth.vue'
import ChampCode from '@/components/ChampCode.vue'
import ConnexionGoogle from '@/components/ConnexionGoogle.vue'
import { useAction } from '@/composables/useAction'
import { useOptionsServeur } from '@/composables/useOptionsServeur'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'

const name = ref('')
const email = ref('')
const password = ref('')
// Adresse où le code a été envoyé : le compte n'est créé qu'une fois ce code saisi.
// Demande en cours { email, jeton_demande } : gardée en mémoire seulement, jamais dans l'adresse.
const demande = ref(null)
const code = ref('')
const codeRenvoye = ref(false)
const router = useRouter()
const auth = useAuthStore()
const options = useOptionsServeur()
const { enCours: loading, erreur: error, lancer } = useAction()

const handleRegister = () =>
  lancer(async () => {
    demande.value = await auth.register(name.value, email.value, password.value)
  })

const handleCode = () =>
  lancer(async () => {
    await auth.validerInscription(demande.value, code.value)
    router.push('/home')
  })

const renvoyer = () =>
  lancer(async () => {
    await authApi.renvoyerCodeInscription(demande.value)
    codeRenvoye.value = true
  })

function changerAdresse() {
  demande.value = null
  code.value = ''
  password.value = ''
  codeRenvoye.value = false
  error.value = ''
}

const goToLogin = () => {
  router.push('/')
}

// Compte Google déjà existant, avec la double authentification : le code se tape sur la
// page de connexion. Le jeton passe par l'historique, jamais par l'URL.
const demanderCode = (jetonCode) => router.push({ name: 'login', state: { jetonCode } })
</script>

<template>
  <CadreAuth
    v-if="demande"
    titre="Confirme ton adresse"
    :sous-titre="`On a envoyé un code à ${demande.email}. Il est valable 10 minutes.`"
  >
    <form class="auth-form" @submit.prevent="handleCode">
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>
      <p v-else-if="codeRenvoye" class="auth-info" role="status">Nouveau code envoyé.</p>
      <ChampCode v-model="code" />
      <button type="submit" class="btn btn-primary" :disabled="loading">Valider</button>
      <button type="button" class="btn btn-secondary" :disabled="loading" @click="renvoyer">
        Renvoyer un code
      </button>
    </form>
    <div class="auth-footer">
      <a href="#" class="link" @click.prevent="changerAdresse">Changer d'adresse</a>
    </div>
  </CadreAuth>

  <CadreAuth v-else titre="Créer un compte" sous-titre="Un seul compte pour tous tes groupes.">
    <p v-if="options.courriel === false" class="auth-info" role="status">
      L'inscription par e-mail n'est pas disponible sur ce serveur.
    </p>
    <form v-else class="auth-form" @submit.prevent="handleRegister">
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
