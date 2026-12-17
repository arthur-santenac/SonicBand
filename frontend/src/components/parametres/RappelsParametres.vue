<template>
  <section class="reglage">
    <h2>Rappels</h2>
    <p class="aide">
      Trois jours avant un événement si tu n'as pas répondu, et la veille si tu viens. Ils arrivent
      dans ta boîte de réception.
    </p>
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <label class="case">
      <input
        id="rappels-email"
        type="checkbox"
        :checked="auth.user?.rappels_email"
        :disabled="enCours || !options.courriel"
        @click.prevent="basculer"
      />
      Recevoir aussi les rappels par e-mail
    </label>
    <p v-if="!options.courriel" class="aide">
      L'envoi d'e-mails n'est pas configuré sur ce serveur.
    </p>
    <form v-if="codeEnvoye" class="rangee" @submit.prevent="activer">
      <ChampCode id="code-rappels" v-model="code" />
      <button type="submit" class="bouton-plein" :disabled="enCours">Activer</button>
      <button type="button" class="bouton" :disabled="enCours" @click="fermer">Annuler</button>
    </form>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import ChampCode from '@/components/ChampCode.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useOptionsServeur } from '@/composables/useOptionsServeur'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const options = useOptionsServeur()
const { enCours, erreur, lancer } = useAction()
const codeEnvoye = ref(false)
const code = ref('')

// Activer demande un code, pour vérifier que l'adresse est bien la sienne.
const basculer = () =>
  lancer(async () => {
    if (auth.user.rappels_email) {
      auth.user = await authApi.reglerRappels(auth.token, false)
    } else if (!codeEnvoye.value) {
      await authApi.demanderCodeRappels(auth.token)
      codeEnvoye.value = true
    }
  })

const activer = () =>
  lancer(async () => {
    auth.user = await authApi.reglerRappels(auth.token, true, code.value)
    fermer()
  })

function fermer() {
  codeEnvoye.value = false
  code.value = ''
  erreur.value = ''
}
</script>
