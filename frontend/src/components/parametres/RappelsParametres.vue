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
  </section>
</template>

<script setup>
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useOptionsServeur } from '@/composables/useOptionsServeur'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const options = useOptionsServeur()
const { enCours, erreur, lancer } = useAction()

const basculer = () =>
  lancer(async () => {
    auth.user = await authApi.reglerRappels(auth.token, !auth.user.rappels_email)
  })
</script>
