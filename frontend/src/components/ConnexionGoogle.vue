<!-- Connexion ou inscription avec Google ; masqué si le serveur ne le propose pas. -->
<template>
  <div v-if="options.google_client_id" class="connexion-google">
    <p v-if="erreur" class="auth-error" role="alert">{{ erreur }}</p>
    <BoutonGoogle :client-id="options.google_client_id" :texte="texte" @jeton="connecter" />
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import BoutonGoogle from '@/components/BoutonGoogle.vue'
import { useAction } from '@/composables/useAction'
import { useOptionsServeur } from '@/composables/useOptionsServeur'
import { useAuthStore } from '@/stores/auth'

defineProps({ texte: { type: String, default: 'signin_with' } })
// `code` : la double authentification demande un code, avec ce jeton temporaire.
const emit = defineEmits(['code'])

const router = useRouter()
const auth = useAuthStore()
const options = useOptionsServeur()
const { erreur, lancer } = useAction()

const connecter = (jeton) =>
  lancer(async () => {
    const jetonCode = await auth.loginGoogle(jeton)
    if (jetonCode) emit('code', jetonCode)
    else router.push('/home')
  })
</script>

<style scoped>
.connexion-google {
  display: grid;
  gap: 14px;
  margin-top: 18px;
}
</style>
