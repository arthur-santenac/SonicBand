<!-- Prouver que l'adresse est la sienne : les invitations envoyées à cet e-mail arrivent alors. -->
<template>
  <section class="reglage">
    <h2>Adresse e-mail</h2>
    <p v-if="auth.user?.email_verifie" class="aide">Ton adresse est vérifiée.</p>
    <template v-else>
      <p class="aide">
        Vérifie ton adresse pour recevoir les invitations envoyées à {{ auth.user?.email_user }}.
      </p>
      <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
      <form v-if="codeEnvoye" class="rangee" @submit.prevent="verifier">
        <ChampCode id="code-verification" v-model="code" />
        <button type="submit" class="bouton-plein" :disabled="enCours">Vérifier</button>
        <button type="button" class="bouton" :disabled="enCours" @click="fermer">Annuler</button>
      </form>
      <button v-else type="button" class="bouton" :disabled="enCours" @click="envoyer">
        Recevoir un code
      </button>
    </template>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import ChampCode from '@/components/ChampCode.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'

const auth = useAuthStore()
const groupes = useGroupesStore()
const { enCours, erreur, lancer } = useAction()
const codeEnvoye = ref(false)
const code = ref('')

const envoyer = () =>
  lancer(async () => {
    await authApi.demanderCodeVerification(auth.token)
    codeEnvoye.value = true
  })

// Les routes /api/auth ne préviennent pas les onglets : on recharge soi-même les invitations.
const verifier = () =>
  lancer(async () => {
    auth.user = await authApi.verifierAdresse(auth.token, code.value)
    fermer()
    await groupes.charger()
  })

function fermer() {
  codeEnvoye.value = false
  code.value = ''
  erreur.value = ''
}
</script>
