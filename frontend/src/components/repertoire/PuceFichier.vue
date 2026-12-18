<!-- Pièce jointe affichée en pastille, avec un bouton × pour la retirer. À placer dans un <ul>. -->
<template>
  <li class="file-chip">
    <button v-if="ouvrable" type="button" class="file-open" :title="titre" @click="emit('ouvrir')">
      <span aria-hidden="true">{{ icone }}</span>
      {{ nom }}
    </button>
    <span v-else class="file-open static">
      <span aria-hidden="true">{{ icone }}</span>
      {{ nom }}
    </span>
    <button
      type="button"
      class="file-remove"
      :aria-label="libelleRetirer"
      :title="titreRetirer"
      @click="emit('retirer')"
    >
      ×
    </button>
  </li>
</template>

<script setup>
defineProps({
  nom: { type: String, required: true },
  icone: { type: String, required: true },
  libelleRetirer: { type: String, required: true },
  // Sans `ouvrable`, le nom n'est pas cliquable (fichier pas encore envoyé).
  ouvrable: { type: Boolean, default: false },
  titre: { type: String, default: undefined },
  titreRetirer: { type: String, default: undefined },
})

const emit = defineEmits(['ouvrir', 'retirer'])
</script>

<style scoped>
.file-chip {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  border: 1px solid var(--bord-doux);
  border-radius: 16px;
  background: var(--champ);
}

.file-open {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 190px;
  overflow: hidden;
  padding: 4px 4px 4px 10px;
  border: 0;
  color: var(--texte);
  background: none;
  font: inherit;
  font-size: 0.8rem;
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: pointer;
}

.file-open:hover {
  text-decoration: underline;
}

.file-open.static {
  cursor: default;
  text-decoration: none;
}

.file-remove {
  padding: 2px 9px 2px 4px;
  border: 0;
  color: var(--texte-pale);
  background: none;
  font: inherit;
  font-size: 1rem;
  line-height: 1;
  cursor: pointer;
}

.file-remove:hover {
  color: var(--rouge);
}
</style>
