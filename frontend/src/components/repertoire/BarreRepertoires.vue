<!-- Choix du répertoire affiché et création d'un nouveau répertoire. -->
<template>
  <div class="repertoire-toolbar">
    <label class="repertoire-select">
      <span>Répertoire du groupe</span>
      <select v-model="idRepertoire" :disabled="chargement || choix.length === 0">
        <option v-for="c in choix" :key="c.id" :value="c.id">{{ c.libelle }}</option>
      </select>
    </label>
    <form class="create-repertoire" @submit.prevent="emit('creer')">
      <label class="sr-only" for="nouveau-repertoire">Nom du nouveau répertoire</label>
      <input
        id="nouveau-repertoire"
        v-model="nouveauNom"
        maxlength="255"
        placeholder="Nom du répertoire"
        required
      />
      <button type="submit" class="btn-plein" :disabled="envoi">
        {{ envoi ? 'Création…' : 'Créer un répertoire' }}
      </button>
    </form>
  </div>
</template>

<script setup>
defineProps({
  // [{ id, libelle }] : un choix par répertoire du groupe
  choix: { type: Array, required: true },
  chargement: { type: Boolean, default: false },
  envoi: { type: Boolean, default: false },
})
const emit = defineEmits(['creer'])

const idRepertoire = defineModel('idRepertoire', { type: Number })
const nouveauNom = defineModel('nouveauNom', { type: String })
</script>

<style scoped>
.repertoire-toolbar {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.repertoire-select {
  display: grid;
  gap: 6px;
  color: var(--texte-doux);
  font-size: 0.85rem;
  font-weight: 600;
}

.repertoire-select select,
.create-repertoire input {
  box-sizing: border-box;
  min-height: 44px;
  padding: 10px 14px;
  border: 1px solid var(--bord-doux);
  border-radius: 12px;
  color: var(--texte);
  background: var(--champ);
  font: inherit;
}

.repertoire-select select {
  min-width: 220px;
}

.create-repertoire {
  display: flex;
  gap: 8px;
}

.create-repertoire input {
  width: min(230px, 30vw);
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

@media (max-width: 640px) {
  .repertoire-toolbar {
    align-items: stretch;
    flex-direction: column;
  }

  .repertoire-select select,
  .create-repertoire input {
    width: 100%;
  }

  .create-repertoire {
    flex-direction: column;
  }
}
</style>
