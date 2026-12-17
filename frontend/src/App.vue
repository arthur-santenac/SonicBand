<script setup>
import { watch } from 'vue'
import { RouterView } from 'vue-router'
import '@/composables/useTheme' // applique le thème choisi
import { useTempsReel } from '@/composables/useTempsReel'
import { arreter, demarrer } from '@/services/tempsReel'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'

const auth = useAuthStore()
const store = useGroupesStore()

// Connexion temps réel ouverte tant qu'on est connecté.
watch(
  () => auth.token,
  (token) => (token ? demarrer(token) : arreter()),
  { immediate: true },
)

// Mes groupes et ma boîte de réception (accueil, en-tête, rôles) restent à jour.
useTempsReel(() => {
  if (auth.token && store.charge) store.charger()
})
</script>

<template>
  <RouterView />
</template>
