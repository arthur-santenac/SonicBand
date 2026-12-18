<script setup>
// Menu « ⋯ » : regroupe les actions d'une ligne derrière un seul bouton (loi de Hick).
// Les actions sont des <button> passés dans le slot ; la classe « danger » isole celle qui
// détruit, en bas du menu (loi de Fitts). Le menu est placé en position fixe pour ne pas être
// coupé par un tableau qui défile.
import { nextTick, onBeforeUnmount, ref } from 'vue'

defineProps({
  // Nom du bouton pour les lecteurs d'écran, ex. « Actions pour Innuendo ».
  libelle: { type: String, required: true },
})

const ouvert = ref(false)
const racine = ref(null)
const declencheur = ref(null)
const position = ref({})

function fermerSiDehors(event) {
  if (!racine.value?.contains(event.target)) fermer()
}

function ecouter(actif) {
  const methode = actif ? 'addEventListener' : 'removeEventListener'
  document[methode]('pointerdown', fermerSiDehors)
  window[methode]('scroll', fermer, true)
  window[methode]('resize', fermer)
}

async function ouvrir() {
  const r = declencheur.value.getBoundingClientRect()
  position.value = { top: `${r.bottom + 4}px`, right: `${window.innerWidth - r.right}px` }
  ouvert.value = true
  ecouter(true)
  await nextTick()
  racine.value?.querySelector('[role="menu"] button')?.focus()
}

function fermer() {
  if (!ouvert.value) return
  ouvert.value = false
  ecouter(false)
}

function basculer() {
  if (ouvert.value) fermer()
  else ouvrir()
}

function echap() {
  fermer()
  declencheur.value?.focus()
}

onBeforeUnmount(() => ecouter(false))
</script>

<template>
  <div ref="racine" class="menu-actions" @keydown.esc="echap">
    <button
      ref="declencheur"
      type="button"
      class="btn-discret btn-petit declencheur"
      :aria-label="libelle"
      :title="libelle"
      aria-haspopup="menu"
      :aria-expanded="ouvert"
      @click="basculer"
    >
      ⋯
    </button>
    <div v-if="ouvert" class="menu" role="menu" :style="position" @click="fermer">
      <slot></slot>
    </div>
  </div>
</template>

<style scoped>
.declencheur {
  min-width: 36px;
  font-size: 1.1rem;
  letter-spacing: 1px;
}

.menu {
  position: fixed;
  z-index: 50;
  display: flex;
  flex-direction: column;
  min-width: 200px;
  padding: 6px;
  border: 1px solid var(--bord-doux);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: 0 8px 24px rgb(0 0 0 / 12%);
}

.menu :slotted(button) {
  padding: 9px 12px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-size: 0.9rem;
  text-align: left;
  cursor: pointer;
}

.menu :slotted(button:hover),
.menu :slotted(button:focus-visible) {
  background: var(--fond-appuye);
}

.menu :slotted(button.danger) {
  margin-top: 4px;
  border-top: 1px solid var(--bord-pale);
  border-radius: 0 0 8px 8px;
  color: var(--rouge);
}

.menu :slotted(button.danger:hover) {
  background: var(--rouge-pale);
}
</style>
