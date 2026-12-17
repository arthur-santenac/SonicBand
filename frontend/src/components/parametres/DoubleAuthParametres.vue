<template>
  <section class="reglage">
    <h2>Double authentification</h2>
    <p class="aide">
      {{
        active
          ? 'Activée : un code envoyé par e-mail est demandé à chaque connexion par mot de passe.'
          : 'Désactivée. Une fois activée, un code envoyé par e-mail sera demandé en plus de ton mot de passe : connaître ton mot de passe ne suffira plus pour entrer.'
      }}
    </p>
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>

    <form v-if="codeEnvoye" class="rangee" @submit.prevent="valider">
      <ChampCode id="code-double-auth" v-model="code" />
      <button type="submit" class="bouton-plein" :disabled="enCours">
        {{ active ? 'Désactiver' : 'Activer' }}
      </button>
      <button type="button" class="bouton" :disabled="enCours" @click="fermer">Annuler</button>
    </form>
    <button v-else type="button" class="bouton" :disabled="enCours" @click="demander">
      {{ enCours ? 'Envoi du code…' : active ? 'Désactiver' : 'Activer' }}
    </button>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import ChampCode from '@/components/ChampCode.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const active = computed(() => Boolean(auth.user?.double_auth))
const { enCours, erreur, lancer } = useAction()
const codeEnvoye = ref(false)
const code = ref('')

const demander = () =>
  lancer(async () => {
    await authApi.demanderCodeDoubleAuth(auth.token)
    codeEnvoye.value = true
  })

const valider = () =>
  lancer(async () => {
    auth.user = await authApi.reglerDoubleAuth(auth.token, !active.value, code.value)
    fermer()
  })

function fermer() {
  codeEnvoye.value = false
  code.value = ''
  erreur.value = ''
}
</script>
