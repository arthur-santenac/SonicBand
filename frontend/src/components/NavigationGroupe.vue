<template>
  <nav class="group-tabs" aria-label="Sections du groupe">
    <component
      :is="tab.route ? RouterLink : 'button'"
      v-for="tab in TABS"
      :key="tab.id"
      :type="tab.route ? undefined : 'button'"
      :to="tab.route ? { name: tab.route, params: { groupe: segmentGrp } } : undefined"
      class="tab"
      :class="{ active: tab.id === activeTab }"
      @click="tab.route ? undefined : $emit('select', tab.id)"
    >
      <svg
        viewBox="0 0 24 24"
        width="18"
        height="18"
        stroke="currentColor"
        stroke-width="2"
        fill="none"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path v-for="(d, i) in tab.icon" :key="i" :d="d" />
      </svg>
      <span class="libelle" :data-libelle="tab.label">{{ tab.label }}</span>
    </component>
  </nav>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import { ICONES } from '@/utils/icones'

defineProps({
  // Segment du groupe dans l'adresse (<nom>-<code>).
  segmentGrp: { type: String, required: true },
  activeTab: { type: String, required: true },
})

defineEmits(['select'])

// Avec `route`, l'onglet a sa propre page ; sinon c'est un onglet de la page du groupe.
const TABS = [
  { id: 'apercu', label: 'Aperçu' },
  { id: 'dispos', label: 'Disponibilités', route: 'group-dispos' },
  { id: 'repertoires', label: 'Répertoires' },
  { id: 'equipement', label: 'Équipement', route: 'group-equipment' },
  { id: 'membres', label: 'Membres' },
  { id: 'activite', label: 'Activité' },
].map((tab) => ({ ...tab, icon: ICONES[tab.id] }))
</script>

<style scoped>
.group-tabs {
  display: flex;
  gap: 4px;
  background-color: var(--fond-gris);
  border-radius: 30px;
  padding: 5px;
}

.tab {
  display: flex;
  align-items: center;
  gap: 8px;
  border: none;
  background: transparent;
  border-radius: 30px;
  padding: 10px 18px;
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--texte-doux);
  white-space: nowrap;
  text-decoration: none;
  font-family: inherit;
  line-height: 1.2;
  box-sizing: border-box;
  margin: 0;
  cursor: pointer;
}

/* Chaque libellé réserve la largeur de sa version en gras : la barre garde la même
   taille quel que soit l'onglet actif. */
.libelle {
  display: inline-flex;
  flex-direction: column;
}

.libelle::after {
  content: attr(data-libelle);
  /* Texte de remplacement vide : les lecteurs d'écran ne lisent pas le libellé deux fois. */
  content: attr(data-libelle) / '';
  font-weight: 600;
  height: 0;
  visibility: hidden;
  overflow: hidden;
  user-select: none;
  pointer-events: none;
}

.tab.active {
  background: var(--surface);
  color: var(--texte);
  font-weight: 600;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
</style>
