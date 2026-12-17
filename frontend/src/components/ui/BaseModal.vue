<!--
  Fenêtre modale : voile sombre (un clic dessus demande la fermeture) et boîte centrée.
  Une page ajuste la boîte en donnant une classe : `.ma-classe :deep(.modale) { … }`.
-->
<template>
  <div class="modale-voile" @click.self="emit('fermer')">
    <div class="modale" role="dialog" aria-modal="true" :aria-labelledby="idTitre">
      <slot></slot>
    </div>
  </div>
</template>

<script setup>
defineProps({
  // id du titre placé dans le contenu, lu par les lecteurs d'écran.
  idTitre: { type: String, default: undefined },
})
const emit = defineEmits(['fermer'])
</script>

<!-- Styles non « scoped » : voir BaseAlerte. -->
<style>
.modale-voile {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  background: rgba(0, 0, 0, 0.4);
}

.modale {
  width: 100%;
  padding: 28px 32px;
  background: var(--surface);
  border-radius: 24px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
}
</style>
