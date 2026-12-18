<!-- Adresse inconnue (/groups/abc, /nimporte-quoi…), ou groupe désigné par un code invalide. -->
<template>
  <AppLayout>
    <main class="main-content">
      <h1>{{ titre }}</h1>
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

<style scoped>
.main-content {
  flex: 1;
  min-width: 0;
}

h1 {
  font-size: 2rem;
  margin: 0;
  font-weight: 700;
  color: var(--texte-fort);
  letter-spacing: -0.5px;
}

.empty-state {
  color: var(--texte-doux);
}
</style>
