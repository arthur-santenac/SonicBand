<!-- En bas de l'écran : annuler la dernière suppression, ou dire qu'elle a échoué. -->
<template>
  <div
    v-if="enAttente || erreurSuppression"
    class="barre no-print"
    :role="enAttente ? 'status' : 'alert'"
  >
    <span>{{ enAttente ? enAttente.texte : `Suppression impossible : ${erreurSuppression}` }}</span>
    <button v-if="enAttente" type="button" @click="annulerSuppression">Annuler</button>
    <button v-else type="button" @click="erreurSuppression = ''">Fermer</button>
  </div>
</template>

<script setup>
import {
  annulerSuppression,
  enAttente,
  erreurSuppression,
} from '@/composables/useSuppressionDifferee'
</script>

<style scoped>
.barre {
  position: fixed;
  bottom: 24px;
  left: 50%;
  z-index: 900;
  display: flex;
  align-items: center;
  gap: 16px;
  box-sizing: border-box;
  max-width: calc(100vw - 32px);
  padding: 12px 14px 12px 20px;
  border-radius: 16px;
  background: var(--bouton);
  color: var(--sur-bouton);
  box-shadow: 0 8px 24px rgb(0 0 0 / 25%);
  transform: translateX(-50%);
}

span {
  overflow-wrap: anywhere;
}

button {
  padding: 6px 14px;
  border: 1px solid currentColor;
  border-radius: 20px;
  background: transparent;
  color: inherit;
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

@media print {
  .barre {
    display: none;
  }
}
</style>
