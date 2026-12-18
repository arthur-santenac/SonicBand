<!-- Nombre de morceaux du répertoire affiché, avec son nom à renommer ou à supprimer. -->
<template>
  <div class="songs-count">
    <strong>{{ nbMorceauxTexte(nbMorceaux) }}</strong>
    <form v-if="nomModifie !== null" class="renommer" @submit.prevent="emit('renommer')">
      <input v-model="nomModifie" maxlength="255" required aria-label="Nom du répertoire" />
      <button type="submit" :disabled="enCours || !nomModifie.trim()">Enregistrer</button>
      <button type="button" @click="nomModifie = null">Annuler</button>
    </form>
    <div v-else class="renommer">
      <span>{{ nom }}</span>
      <button type="button" @click="nomModifie = nom">Renommer</button>
      <button type="button" class="danger" :disabled="enCours" @click="emit('supprimer')">
        Supprimer le répertoire
      </button>
    </div>
  </div>
</template>

<script setup>
import { nbMorceauxTexte } from '@/utils/evenements'

defineProps({
  nom: { type: String, required: true },
  nbMorceaux: { type: Number, required: true },
  enCours: { type: Boolean, default: false },
})
const emit = defineEmits(['renommer', 'supprimer'])

// Nouveau nom en cours de saisie, ou null.
const nomModifie = defineModel('nomModifie', { type: String })
</script>

<style scoped>
.songs-count {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  color: var(--texte-gris);
  font-size: 0.9rem;
}

.songs-count strong {
  color: var(--texte);
}

.renommer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}

.renommer input {
  padding: 6px 10px;
  border: 1px solid var(--bord-fort);
  border-radius: 10px;
  background: var(--champ);
  color: var(--texte);
  font: inherit;
}

.renommer button {
  padding: 5px 12px;
  border: 1px solid var(--bord-fort);
  border-radius: 20px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-size: 0.82rem;
  cursor: pointer;
}

.renommer .danger {
  border-color: var(--rouge-bord);
  color: var(--rouge);
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}
</style>
