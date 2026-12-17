<template>
  <CadreAuth
    titre="Mot de passe oublié"
    :sous-titre="
      codeEnvoye
        ? `Si un compte existe pour ${email}, un code vient de lui être envoyé. Il est valable 10 minutes.`
        : 'Indique ton adresse e-mail pour recevoir un code.'
    "
  >
    <form v-if="!codeEnvoye" class="auth-form" @submit.prevent="demander">
      <p v-if="erreur" class="auth-error" role="alert">{{ erreur }}</p>
      <div class="field">
        <label for="email">Adresse e-mail</label>
        <input id="email" v-model="email" type="email" autocomplete="email" required />
      </div>
      <button type="submit" class="btn btn-primary" :disabled="enCours">
        {{ enCours ? 'Envoi…' : 'Recevoir un code' }}
      </button>
    </form>

    <form v-else class="auth-form" @submit.prevent="changer">
      <p v-if="erreur" class="auth-error" role="alert">{{ erreur }}</p>
      <ChampCode v-model="code" />
      <div class="field">
        <label for="password">Nouveau mot de passe</label>
        <input
          id="password"
          v-model="motDePasse"
          type="password"
          placeholder="8 caractères minimum"
          minlength="8"
          autocomplete="new-password"
          required
        />
      </div>
      <button type="submit" class="btn btn-primary" :disabled="enCours">
        {{ enCours ? 'Enregistrement…' : 'Changer mon mot de passe' }}
      </button>
      <button type="button" class="btn btn-secondary" :disabled="enCours" @click="recommencer">
        Demander un autre code
      </button>
    </form>

    <div class="auth-footer">
      <RouterLink to="/" class="link">Retour à la connexion</RouterLink>
    </div>
  </CadreAuth>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import CadreAuth from '@/components/CadreAuth.vue'
import ChampCode from '@/components/ChampCode.vue'
import { useAction } from '@/composables/useAction'
import { authApi } from '@/services/auth'

const router = useRouter()
const { enCours, erreur, lancer } = useAction()
const email = ref('')
const code = ref('')
const motDePasse = ref('')
const codeEnvoye = ref(false)

const demander = () =>
  lancer(async () => {
    await authApi.oublierMotDePasse(email.value)
    codeEnvoye.value = true
  })

const changer = () =>
  lancer(async () => {
    await authApi.reinitialiser(email.value, code.value, motDePasse.value)
    router.push({ name: 'login', query: { motDePasse: 'change' } })
  })

function recommencer() {
  codeEnvoye.value = false
  code.value = ''
  erreur.value = ''
}
</script>
