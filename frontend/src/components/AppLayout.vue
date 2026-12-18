<template>
  <div class="app-wrapper">
    <!-- En-tête global -->
    <header class="top-header">
      <RouterLink to="/home" class="logo-container">
        <img src="@/assets/logo.png" alt="Logo" class="logo-icon" />
        <span class="logo-text">sonicBand</span>
      </RouterLink>

      <!-- Emplacement central optionnel (ex: onglets dans GroupView) -->
      <div class="header-center" :class="{ 'is-empty': !$slots['header-center'] }">
        <slot name="header-center"></slot>
      </div>

      <!-- Actions récurrentes : aide de la page (facultative), boîte de réception, profil -->
      <div class="header-actions">
        <AidePage v-if="$slots.aide">
          <slot name="aide"></slot>
        </AidePage>
        <BoiteReception />

        <MenuProfil />
      </div>
    </header>

    <div class="main-layout">
      <!-- Barre de navigation flottante unique -->
      <nav class="floating-sidebar" aria-label="Mes groupes">
        <RouterLink
          to="/home"
          class="nav-home"
          :class="{ active: route.path === '/home' }"
          aria-label="Accueil"
          title="Accueil"
        >
          <svg
            viewBox="0 0 24 24"
            width="24"
            height="24"
            stroke="currentColor"
            stroke-width="2"
            fill="none"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
            <polyline points="9 22 9 12 15 12 15 22"></polyline>
          </svg>
        </RouterLink>

        <div class="sidebar-separator"></div>

        <RouterLink
          v-for="g in store.groupes"
          :key="g.code_grp"
          :to="lienGroupe(g)"
          class="sidebar-bubble"
          :class="[couleur(g.code_grp), { active: activeGroupCode === g.code_grp }]"
          :title="g.nom_grp"
        >
          <PhotoGroupe :nom="g.nom_grp" :url="g.url_photo" />
        </RouterLink>

        <RouterLink
          :to="{ name: 'create-group' }"
          class="sidebar-bubble create-dashed"
          :class="{ active: route.name === 'create-group' }"
          title="Créer un groupe"
        >
          +
        </RouterLink>
      </nav>

      <!-- Contenu spécifique à chaque page -->
      <slot></slot>
    </div>

    <ConfirmationModale />
    <BarreAnnuler />
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import BoiteReception from '@/components/BoiteReception.vue'
import MenuProfil from '@/components/MenuProfil.vue'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import AidePage from '@/components/ui/AidePage.vue'
import BarreAnnuler from '@/components/ui/BarreAnnuler.vue'
import ConfirmationModale from '@/components/ui/ConfirmationModale.vue'
import { couleur, useGroupesStore } from '@/stores/groupes'
import { codeDe, lienGroupe } from '@/utils/adresses'

const route = useRoute()
const store = useGroupesStore()

// Toutes les pages d'un groupe, évènements compris, ont son code dans leur adresse.
const activeGroupCode = computed(() => codeDe(route.params.groupe))

onMounted(() => {
  if (!store.charge) store.charger()
})
</script>

<style scoped>
.app-wrapper {
  min-height: 100vh;
  background-color: var(--fond);
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  display: flex;
  flex-direction: column;
  color: var(--texte);
}

/* --- En-tête global --- */
/*
 * L'en-tête et la barre latérale doivent rester au pixel près à la même place sur
 * toutes les pages : avec ou sans onglets de groupe, et que la page défile ou non.
 * La ligne de l'en-tête a donc une hauteur fixe, égale à celle des onglets.
 */
.top-header {
  --header-row: 56px;
  box-sizing: border-box;
  padding: 24px 40px;
  display: grid;
  grid-template-columns: minmax(max-content, 1fr) auto minmax(max-content, 1fr);
  grid-template-rows: var(--header-row);
  align-items: center;
  gap: 24px;
}

.logo-container {
  display: flex;
  align-items: center;
  gap: 12px;
  text-decoration: none;
  justify-self: start;
  flex-shrink: 0;
}

.logo-icon {
  display: block;
  width: auto;
  height: 28px;
  flex-shrink: 0;
}

.logo-text {
  white-space: nowrap;
  line-height: 1;
  font-weight: 700;
  font-size: 1.5rem;
  letter-spacing: -0.5px;
  color: var(--texte-fort);
}

.header-center {
  display: flex;
  justify-content: center;
  align-items: center;
  height: var(--header-row);
  min-width: 0;
}

.header-actions {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 12px;
}

/* --- Layout principal & Sidebar --- */
.main-layout {
  display: flex;
  flex: 1;
  padding: 0 40px 40px 40px;
  gap: 40px;
}

.floating-sidebar {
  flex-shrink: 0;
  width: 80px;
  box-sizing: border-box;
  background: var(--surface);
  border-radius: 40px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  height: max-content;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.03);
}

.nav-home {
  flex-shrink: 0;
  background-color: var(--bouton);
  color: var(--sur-bouton);
  width: 56px;
  height: 56px;
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: box-shadow 0.2s;
}

.nav-home.active {
  box-shadow:
    0 0 0 2px var(--surface),
    0 0 0 4px var(--bouton);
}

.sidebar-separator {
  width: 32px;
  height: 3px;
  border-radius: 2px;
  background-color: var(--fond-gris);
  margin: -4px 0;
}

.sidebar-bubble {
  box-sizing: border-box;
  flex-shrink: 0;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  font-weight: 700;
  color: #000000;
  cursor: pointer;
  text-decoration: none;
  transition:
    opacity 0.2s,
    border-radius 0.2s;
  overflow: hidden;
}

.sidebar-bubble:hover {
  opacity: 0.8;
}

.sidebar-bubble.active {
  border-radius: 18px;
  box-shadow:
    0 0 0 2px var(--surface),
    0 0 0 4px var(--bouton);
}

.create-dashed {
  background: transparent;
  border: 2px dashed var(--bord-fort);
  color: var(--texte-doux);
}

/* --- Modale Boîte de réception --- */
/* Centrée sur toute la fenêtre, barre de défilement comprise. */

/* --- Responsivité --- */
@media (max-width: 1024px) {
  .top-header {
    grid-template-columns: 1fr auto;
    grid-template-rows: var(--header-row);
    grid-auto-rows: auto;
  }
  .header-center {
    height: auto;
    grid-column: 1 / -1;
    grid-row: 2;
    justify-content: flex-start;
    overflow-x: auto;
    max-width: 100%;
  }
  /* Sans onglets (accueil), pas de 2e ligne vide en dessous du logo. */
  .header-center.is-empty {
    display: none;
  }
}

@media (max-width: 768px) {
  .top-header {
    padding: 20px;
    gap: 16px;
  }
  .main-layout {
    flex-direction: column;
    padding: 0 20px 20px 20px;
    gap: 24px;
  }
  .floating-sidebar {
    width: auto;
    flex-direction: row;
    border-radius: 20px;
    overflow-x: auto;
    padding: 12px 20px;
    justify-content: flex-start;
  }
  .sidebar-separator {
    width: 3px;
    height: 32px;
    margin: 0 -4px;
  }
}
</style>
