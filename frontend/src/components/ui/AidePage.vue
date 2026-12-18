<!--
  Ampoule de l'en-tête : explique ce qu'on peut faire sur la page et ses règles.
  Le contenu du slot est une suite de <li>.
-->
<template>
  <div ref="racine" class="aide-page">
    <button
      type="button"
      class="icon-btn"
      :class="{ ouvert }"
      :aria-expanded="ouvert"
      aria-controls="bulle-aide"
      aria-label="Aide sur cette page"
      title="Aide sur cette page"
      @click="ouvert = !ouvert"
    >
      <svg
        viewBox="0 0 24 24"
        width="20"
        height="20"
        stroke="currentColor"
        stroke-width="2"
        fill="none"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M9 18h6" />
        <path d="M10 22h4" />
        <path
          d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14"
        />
      </svg>
    </button>
    <div v-if="ouvert" id="bulle-aide" class="bulle" role="region" aria-label="Aide">
      <p class="bulle-titre">Sur cette page</p>
      <ul>
        <slot></slot>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from 'vue'

const ouvert = ref(false)
const racine = useTemplateRef('racine')

function clicExterieur(e) {
  if (ouvert.value && !racine.value?.contains(e.target)) ouvert.value = false
}

function touche(e) {
  if (e.key === 'Escape') ouvert.value = false
}

onMounted(() => {
  document.addEventListener('pointerdown', clicExterieur)
  document.addEventListener('keydown', touche)
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', clicExterieur)
  document.removeEventListener('keydown', touche)
})
</script>

<style scoped>
.aide-page {
  position: relative;
}

.icon-btn {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  background-color: var(--fond-gris);
  color: var(--texte);
  transition: background-color 0.2s;
}

.icon-btn:hover,
.icon-btn.ouvert {
  background-color: var(--fond-gris-survol);
}

.bulle {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  width: min(360px, calc(100vw - 40px));
  box-sizing: border-box;
  background: var(--surface);
  border-radius: 16px;
  padding: 16px 18px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.12);
  z-index: 100;
}

.bulle-titre {
  margin: 0 0 8px;
  font-weight: 700;
  color: var(--texte-fort);
}

.bulle ul {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 0.9rem;
  line-height: 1.4;
  color: var(--texte);
}
</style>
