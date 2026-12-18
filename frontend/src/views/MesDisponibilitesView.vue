<template>
  <AppLayout>
    <template #aide>
      <AideMesDispos />
    </template>
    <main class="main-content">
      <button type="button" class="back" @click="retour">‹ Retour</button>
      <EnTetePage titre="Mes disponibilités" />
      <MesDisponibilites v-model:lundi="lundi" />
    </main>
  </AppLayout>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'
import AideMesDispos from '@/components/dispos/AideMesDispos.vue'
import MesDisponibilites from '@/components/MesDisponibilites.vue'
import EnTetePage from '@/components/ui/EnTetePage.vue'
import { lundiDe } from '@/utils/semaine'

const router = useRouter()
const lundi = ref(lundiDe())

function retour() {
  if (window.history.state?.back) router.back()
  else router.push({ name: 'home' })
}
</script>

<style scoped>
.back {
  border: none;
  background: none;
  padding: 0;
  margin-bottom: 12px;
  font-family: inherit;
  font-size: 0.95rem;
  color: var(--texte-doux);
  cursor: pointer;
}

.back:hover {
  color: var(--texte);
}
</style>
