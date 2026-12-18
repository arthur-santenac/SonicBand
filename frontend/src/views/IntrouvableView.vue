<!-- Adresse inconnue (/groups/abc, /nimporte-quoi…), ou groupe désigné par un code invalide. -->
<template>
  <AppLayout>
    <main class="main-content">
      <h1 class="titre-page">{{ titre }}</h1>
      <p class="empty-state">
        {{ explication }}
        <RouterLink to="/home">Retour à l'accueil</RouterLink>
      </p>
    </main>
  </AppLayout>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'

const route = useRoute()
const groupe = computed(() => route.path.startsWith('/groups/'))
const titre = computed(() => (groupe.value ? 'Groupe introuvable' : 'Page introuvable'))
const explication = computed(() =>
  groupe.value
    ? "Ce groupe n'existe pas ou tu n'en fais pas partie."
    : "Cette adresse n'existe pas.",
)
</script>
