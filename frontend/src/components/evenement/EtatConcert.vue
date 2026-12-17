<!-- Avancement d'un concert : étiquette, ou liste de choix pour un admin. -->
<template>
  <label v-if="modifiable" class="etat choix" :class="'etat-' + (etat ?? 'inconnu')">
    <select :value="etat ?? ''" :disabled="occupe" aria-label="État du concert" @change="changer">
      <option value="">État non précisé</option>
      <option v-for="e in ETATS_CONCERT" :key="e.id" :value="e.id">{{ e.libelle }}</option>
    </select>
  </label>
  <span v-else-if="etat" class="etat" :class="'etat-' + etat">{{ libelleEtat(etat) }}</span>
</template>

<script setup>
import { nextTick } from 'vue'
import { ETATS_CONCERT, libelleEtat } from '@/utils/evenements'

const props = defineProps({
  etat: { type: String, default: null },
  modifiable: { type: Boolean, default: false },
  occupe: { type: Boolean, default: false },
})
const emit = defineEmits(['changer'])

function changer({ target }) {
  emit('changer', target.value || null)
  // La liste suit l'état enregistré : elle change quand le serveur a répondu.
  nextTick(() => (target.value = props.etat ?? ''))
}
</script>

<style scoped>
.etat {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 20px;
  background: var(--fond-gris);
  color: var(--texte);
  font-size: 0.78rem;
  font-weight: 600;
  white-space: nowrap;
}

.etat-salle_non_reservee {
  background: var(--ambre-pale);
  color: var(--ambre-texte);
}

.etat-salle_reservee,
.etat-planifie,
.etat-en_preparation {
  background: var(--bleu-clair);
  color: var(--bleu-texte);
}

.etat-assure {
  background: var(--vert-pale);
  color: var(--vert);
}

.choix {
  padding: 0 6px;
  font-size: 0.85rem;
}

select {
  padding: 8px 6px;
  border: none;
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
}

option {
  background: var(--surface);
  color: var(--texte);
}
</style>
