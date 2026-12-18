<!-- Suppression d'un évènement récurrent : seulement cette date, ou aussi les suivantes. -->
<template>
  <BaseModal class="supprimer-serie" id-titre="titre-serie" @fermer="emit('fermer')">
    <h2 id="titre-serie">Supprimer « {{ event.titre }} » ?</h2>
    <p>Cet évènement se répète. Que veux-tu supprimer ?</p>
    <div class="choix">
      <button type="button" class="danger" @click="emit('supprimer', false)">
        Seulement le {{ libelleJours(event).toLowerCase() }}
      </button>
      <button type="button" class="danger" @click="emit('supprimer', true)">
        Cette date et les suivantes
      </button>
      <button type="button" @click="emit('fermer')">Annuler</button>
    </div>
  </BaseModal>
</template>

<script setup>
import BaseModal from '@/components/ui/BaseModal.vue'
import { libelleJours } from '@/utils/evenements'

defineProps({ event: { type: Object, required: true } })
const emit = defineEmits(['fermer', 'supprimer'])
</script>

<style scoped>
.supprimer-serie :deep(.modale) {
  max-width: 420px;
}

h2 {
  margin: 0 0 8px;
  font-size: 1.15rem;
  color: var(--texte-fort);
}

p {
  margin: 0 0 18px;
  color: var(--texte-doux);
}

.choix {
  display: grid;
  gap: 8px;
}

button {
  padding: 11px 18px;
  border: 1px solid var(--bord-fort);
  border-radius: 30px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

.danger {
  border-color: var(--rouge-bord);
  color: var(--rouge);
}

.danger:hover {
  background: var(--rouge-pale);
}
</style>
