<script setup>
// État vide : une icône, une phrase et, si on peut agir, le bouton de la première action.
// Un écran vide guide ainsi vers ce qu'il faut faire au lieu d'avoir l'air cassé.
defineProps({
  // Tracés SVG (attribut d) de l'icône, sur une grille de 24 × 24.
  icone: { type: Array, default: () => [] },
  titre: { type: String, required: true },
  texte: { type: String, default: '' },
})
</script>

<template>
  <div class="etat-vide">
    <svg
      v-if="icone.length"
      viewBox="0 0 24 24"
      width="28"
      height="28"
      stroke="currentColor"
      stroke-width="1.8"
      fill="none"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
    >
      <path v-for="(d, i) in icone" :key="i" :d="d" />
    </svg>
    <p class="titre">{{ titre }}</p>
    <p v-if="texte" class="texte">{{ texte }}</p>
    <div v-if="$slots.default" class="action">
      <slot></slot>
    </div>
  </div>
</template>

<style scoped>
.etat-vide {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 32px 20px;
  border: 1px dashed var(--bord);
  border-radius: 18px;
  color: var(--texte-pale);
  text-align: center;
}

.titre {
  margin: 4px 0 0;
  color: var(--texte);
  font-weight: 600;
}

.texte {
  max-width: 420px;
  margin: 0;
  color: var(--texte-doux);
  font-size: 0.9rem;
}

.action {
  margin-top: 10px;
}
</style>
