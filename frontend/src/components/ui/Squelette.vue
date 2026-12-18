<script setup>
// Squelette de chargement : des blocs gris à la forme du contenu attendu, à la place d'un
// simple « Chargement… ». La page paraît plus rapide et ne saute pas à l'arrivée des données.
defineProps({
  lignes: { type: Number, default: 3 },
  // Hauteur d'un bloc, en pixels : celle d'une carte ou d'une ligne de la liste attendue.
  hauteur: { type: Number, default: 56 },
})
</script>

<template>
  <div class="squelette" role="status">
    <span class="sr-only">Chargement…</span>
    <div
      v-for="i in lignes"
      :key="i"
      class="bloc"
      :style="{ height: `${hauteur}px` }"
      aria-hidden="true"
    ></div>
  </div>
</template>

<style scoped>
.squelette {
  display: grid;
  gap: 10px;
}

.bloc {
  border-radius: 14px;
  background: linear-gradient(
    90deg,
    var(--fond-gris) 0%,
    var(--fond-appuye) 50%,
    var(--fond-gris) 100%
  );
  background-size: 200% 100%;
  animation: reflet 1.4s ease-in-out infinite;
}

.bloc:nth-child(odd) {
  opacity: 0.7;
}

@keyframes reflet {
  from {
    background-position: 100% 0;
  }
  to {
    background-position: -100% 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .bloc {
    animation: none;
  }
}
</style>
