<!-- En-tête d'une page : titre, sous-titre facultatif (contenu du slot) et actions à droite. -->
<template>
  <header class="content-header">
    <div>
      <h1 class="titre-page">{{ titre }}</h1>
      <p v-if="$slots.default" class="subtitle"><slot></slot></p>
    </div>
    <slot name="actions"></slot>
  </header>
</template>

<script setup>
defineProps({
  titre: { type: String, required: true },
})
</script>

<style scoped>
.content-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.subtitle {
  margin: 4px 0 0;
  color: var(--texte-doux);
  font-size: 0.95rem;
}
</style>
