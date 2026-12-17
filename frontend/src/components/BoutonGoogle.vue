<!--
  Bouton officiel « Se connecter avec Google » (Google Identity Services).
  Émet `jeton` avec le jeton signé par Google, que le serveur vérifie. Le parent n'affiche
  ce composant que si le serveur a un identifiant client.
-->
<template>
  <div>
    <div ref="emplacement" class="bouton-google"></div>
    <p v-if="indisponible" class="google-indisponible">
      Le bouton Google n'a pas pu se charger. Vérifie ta connexion ou ton bloqueur de publicités.
    </p>
  </div>
</template>

<script setup>
import { onMounted, ref, useTemplateRef } from 'vue'
import { chargerGoogle } from '@/services/google'

const props = defineProps({
  clientId: { type: String, required: true },
  // Texte du bouton, parmi ceux que Google propose : signin_with, signup_with, continue_with.
  texte: { type: String, default: 'signin_with' },
})
const emit = defineEmits(['jeton'])
const emplacement = useTemplateRef('emplacement')
const indisponible = ref(false)

onMounted(async () => {
  try {
    const google = await chargerGoogle()
    if (!emplacement.value) return // page déjà quittée
    google.initialize({
      client_id: props.clientId,
      callback: ({ credential }) => emit('jeton', credential),
    })
    google.renderButton(emplacement.value, {
      text: props.texte,
      shape: 'pill',
      size: 'large',
      width: 300,
      locale: 'fr',
    })
  } catch {
    indisponible.value = true
  }
})
</script>

<style scoped>
.bouton-google {
  display: flex;
  justify-content: center;
  min-height: 44px;
  color-scheme: light;
}

.google-indisponible {
  margin: 0;
  font-size: 0.85rem;
  color: var(--texte-doux);
  text-align: center;
}
</style>
