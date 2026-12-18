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

defineProps({
  // Segment du groupe dans l'adresse (<nom>-<code>).
  segmentGrp: { type: String, required: true },
  activeTab: { type: String, required: true },
})

defineEmits(['select'])

// Avec `route`, l'onglet a sa propre page ; sinon c'est un onglet de la page du groupe.
const TABS = [
  {
    id: 'apercu',
    label: 'Aperçu',
    icon: ['M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z', 'M9 22V12h6v10'],
  },
  {
    id: 'dispos',
    label: 'Disponibilités',
    route: 'group-dispos',
    icon: [
      'M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z',
      'M16 2v4',
      'M8 2v4',
      'M3 10h18',
    ],
  },
  {
    id: 'repertoires',
    label: 'Répertoires',
    icon: [
      'M9 18V5l12-2v13',
      'M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
      'M18 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
    ],
  },
  {
    id: 'equipement',
    label: 'Équipement',
    route: 'group-equipment',
    icon: [
      'M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z',
    ],
  },
  {
    id: 'membres',
    label: 'Membres',
    icon: [
      'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2',
      'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z',
      'M22 21v-2a4 4 0 0 0-3-3.87',
      'M16 3.13a4 4 0 0 1 0 7.75',
    ],
  },
  {
    id: 'activite',
    label: 'Activité',
    icon: ['M22 12h-4l-3 9L9 3l-3 9H2'],
  },
]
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
