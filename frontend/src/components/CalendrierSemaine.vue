<template>
  <section class="calendar-card">
    <div class="calendar-toolbar">
      <div class="week-nav">
        <button
          type="button"
          class="nav-arrow"
          aria-label="Semaine précédente"
          title="Semaine précédente (←)"
          @click="changerSemaine(-7)"
        >
          ‹
        </button>

        <div ref="selecteurRef" class="week-picker">
          <button
            ref="declencheurRef"
            type="button"
            class="week-label"
            :class="{ ouvert }"
            aria-haspopup="dialog"
            :aria-expanded="ouvert"
            title="Choisir une semaine dans le calendrier"
            @click="basculerCalendrier"
          >
            <span class="week-label-texte" aria-live="polite">{{ libelle }}</span>
            <span class="week-label-chevron" aria-hidden="true">▾</span>
          </button>

          <div
            v-if="ouvert"
            ref="popoverRef"
            class="popover"
            role="dialog"
            aria-label="Choisir une semaine"
            @keydown.esc.stop="fermerCalendrier(true)"
          >
            <div class="pop-head">
              <button
                type="button"
                class="pop-nav"
                aria-label="Mois précédent"
                @click="changerMois(-1)"
              >
                ‹
              </button>
              <span class="pop-title" aria-live="polite">{{ titreMois }}</span>
              <button
                type="button"
                class="pop-nav"
                aria-label="Mois suivant"
                @click="changerMois(1)"
              >
                ›
              </button>
            </div>

            <div class="pop-jours-noms" aria-hidden="true">
              <span v-for="nom in JOURS_COURTS" :key="nom">{{ nom.charAt(0) }}</span>
            </div>

            <div
              v-for="ligne in grille"
              :key="ligne.iso"
              class="pop-semaine"
              :class="{ courante: ligne.iso === lundiIso }"
            >
              <button
                v-for="jour in ligne.jours"
                :key="jour.iso"
                type="button"
                class="pop-jour"
                :class="{ 'hors-mois': jour.horsMois, aujourdhui: jour.iso === aujourdhui }"
                :aria-label="formaterJour(jour.date)"
                :aria-current="ligne.iso === lundiIso ? 'true' : undefined"
                @click="choisirJour(jour)"
              >
                {{ jour.numero }}
              </button>
            </div>

            <div class="pop-foot">
              <button type="button" class="pop-today" @click="revenirAujourdhui(true)">
                Aujourd'hui
              </button>
              <span class="pop-aide">Clique sur un jour pour voir sa semaine</span>
            </div>
          </div>
        </div>

        <button
          type="button"
          class="nav-arrow"
          aria-label="Semaine suivante"
          title="Semaine suivante (→)"
          @click="changerSemaine(7)"
        >
          ›
        </button>

        <button
          type="button"
          class="current-week"
          :class="{ active: estSemaineActuelle }"
          :disabled="estSemaineActuelle"
          title="Revenir à la semaine en cours (T)"
          @click="revenirAujourdhui(false)"
        >
          Aujourd'hui
        </button>
      </div>
      <div class="toolbar-actions">
        <slot name="actions"></slot>
      </div>
    </div>

    <div class="calendar-scroll">
      <div class="calendar" :style="{ '--hauteur-heure': `${HAUTEUR_HEURE}px` }">
        <div class="corner"></div>
        <div
          v-for="jour in jours"
          :key="jour.iso"
          class="day-head"
          :class="{ today: jour.iso === aujourdhui }"
        >
          {{ jour.court }} {{ jour.numero }}
        </div>

        <div class="hours" aria-hidden="true">
          <span v-for="h in 24" :key="h" class="hour-label">{{ h - 1 }}h</span>
        </div>

        <div
          v-for="jour in jours"
          :key="`col-${jour.iso}`"
          class="day-col"
          :aria-label="`${JOURS_LONGS[jour.index]} ${jour.numero}`"
          role="group"
        >
          <button
            v-for="bloc in blocsParJour[jour.index]"
            :key="bloc.cle"
            type="button"
            class="bloc"
            :class="bloc.classe"
            :style="positionner(bloc)"
            :aria-label="bloc.aria || bloc.libelle"
            @click="emit('bloc', bloc)"
            @mouseenter="survole = bloc.cle"
            @mouseleave="survole = null"
            @focus="survole = bloc.cle"
            @blur="survole = null"
          >
            <span v-if="(bloc.fin - bloc.debut) * HAUTEUR_HEURE >= 18 * 60" class="bloc-label">
              {{ bloc.libelle }}
            </span>
            <span
              v-if="survole === bloc.cle && $slots.infobulle"
              class="tooltip"
              :class="{ 'tooltip-left': bloc.jour >= 5, 'tooltip-up': bloc.debut >= 16 * 60 }"
              role="tooltip"
            >
              <slot name="infobulle" :bloc="bloc"></slot>
            </span>
          </button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  JOURS_COURTS,
  JOURS_LONGS,
  ajouterJours,
  grilleMois,
  joursDeLaSemaine,
  libelleMois,
  libelleSemaine,
  lundiDe,
  toIso,
} from '@/utils/semaine'

// Hauteur (px) d'une heure dans la grille.
const HAUTEUR_HEURE = 20

const props = defineProps({
  // Lundi de la semaine affichée (Date).
  lundi: { type: Date, required: true },
  // Blocs à placer : { cle, jour (0 = lundi), debut, fin (minutes), libelle, classe?, style?, aria? }
  blocs: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:lundi', 'bloc'])

const survole = ref(null)
const aujourdhui = toIso(new Date())

const jours = computed(() => joursDeLaSemaine(props.lundi))
const libelle = computed(() => libelleSemaine(props.lundi))
const lundiIso = computed(() => toIso(props.lundi))
const estSemaineActuelle = computed(() => lundiIso.value === toIso(lundiDe()))

// Le jeudi donne le mois « dominant » de la semaine, affiché à l'ouverture du mini-calendrier.
const jeudi = computed(() => ajouterJours(props.lundi, 3))

const blocsParJour = computed(() => {
  const parJour = [[], [], [], [], [], [], []]
  for (const bloc of props.blocs) parJour[bloc.jour]?.push(bloc)
  return parJour
})

function changerSemaine(nbJours) {
  emit('update:lundi', ajouterJours(props.lundi, nbJours))
}

watch(lundiIso, () => {
  survole.value = null
})

function positionner(bloc) {
  return {
    top: `${(bloc.debut / 60) * HAUTEUR_HEURE}px`,
    height: `${((bloc.fin - bloc.debut) / 60) * HAUTEUR_HEURE}px`,
    ...bloc.style,
  }
}

/* --- Mini-calendrier : un clic sur un jour affiche toute sa semaine --- */

const fmtJour = new Intl.DateTimeFormat('fr-FR', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})
const formaterJour = (date) => fmtJour.format(date)

const ouvert = ref(false)
const selecteurRef = ref(null)
const declencheurRef = ref(null)
const popoverRef = ref(null)
const moisAffiche = ref(new Date(jeudi.value.getFullYear(), jeudi.value.getMonth(), 1))

const titreMois = computed(() => libelleMois(moisAffiche.value))
const grille = computed(() =>
  grilleMois(moisAffiche.value.getFullYear(), moisAffiche.value.getMonth()),
)

function changerMois(n) {
  const m = moisAffiche.value
  moisAffiche.value = new Date(m.getFullYear(), m.getMonth() + n, 1)
}

async function basculerCalendrier() {
  if (ouvert.value) return fermerCalendrier(false)
  moisAffiche.value = new Date(jeudi.value.getFullYear(), jeudi.value.getMonth(), 1)
  ouvert.value = true
  await nextTick()
  // Le focus va sur la semaine affichée, pour naviguer ensuite au clavier (Tab).
  popoverRef.value?.querySelector('.pop-semaine.courante .pop-jour')?.focus()
}

function fermerCalendrier(rendreLeFocus) {
  ouvert.value = false
  if (rendreLeFocus) declencheurRef.value?.focus()
}

function choisirJour(jour) {
  emit('update:lundi', lundiDe(jour.date))
  fermerCalendrier(true)
}

function revenirAujourdhui(depuisPopover) {
  emit('update:lundi', lundiDe())
  if (depuisPopover) fermerCalendrier(true)
}

// Fermeture au clic en dehors du mini-calendrier.
function clicExterieur(e) {
  if (ouvert.value && !selecteurRef.value?.contains(e.target)) ouvert.value = false
}

/* --- Raccourcis clavier : ← / → changent de semaine, T revient à aujourd'hui --- */

function auClavier(e) {
  if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || ouvert.value) return
  const cible = e.target
  if (
    cible instanceof HTMLElement &&
    (cible.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(cible.tagName))
  ) {
    return
  }
  // Pas de changement de semaine derrière une fenêtre modale ouverte.
  if (document.querySelector('[role="dialog"][aria-modal="true"]')) return

  if (e.key === 'ArrowLeft') {
    e.preventDefault()
    changerSemaine(-7)
  } else if (e.key === 'ArrowRight') {
    e.preventDefault()
    changerSemaine(7)
  } else if (e.key === 't' || e.key === 'T') {
    if (!estSemaineActuelle.value) revenirAujourdhui(false)
  }
}

onMounted(() => {
  document.addEventListener('pointerdown', clicExterieur)
  document.addEventListener('keydown', auClavier)
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', clicExterieur)
  document.removeEventListener('keydown', auClavier)
})
</script>

<style scoped>
.calendar-card {
  background: white;
  border-radius: 20px;
  padding: 16px 20px 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.03);
  min-width: 0;
}

.calendar-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.week-nav {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  min-width: 0;
}

.nav-arrow {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid #dcdfe4;
  background: white;
  font-size: 1.1rem;
  line-height: 1;
  cursor: pointer;
  color: #1c1e21;
}

.nav-arrow:hover {
  background: #f4f5f7;
}

.week-picker {
  position: relative;
}

.week-label {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 150px;
  padding: 5px 12px 5px 16px;
  border: 1px solid #dcdfe4;
  border-radius: 14px;
  background: white;
  font-family: inherit;
  color: #1c1e21;
  text-align: left;
  cursor: pointer;
}

.week-label:hover,
.week-label.ouvert {
  background: #f4f5f7;
  border-color: #c4c8ce;
}

.week-label-texte {
  flex: 1;
  min-width: 0;
  font-weight: 600;
  font-size: 0.95rem;
  white-space: nowrap;
}

.week-label-chevron {
  font-size: 0.75rem;
  color: #65676b;
}

.week-label.ouvert .week-label-chevron {
  transform: rotate(180deg);
}

.nav-arrow:focus-visible,
.week-label:focus-visible,
.current-week:focus-visible,
.pop-nav:focus-visible,
.pop-jour:focus-visible,
.pop-today:focus-visible {
  outline: 2px solid #111;
  outline-offset: 1px;
}

.current-week {
  border: none;
  border-radius: 20px;
  padding: 7px 14px;
  font-size: 0.85rem;
  font-weight: 500;
  background: #eef0f3;
  color: #1c1e21;
  cursor: pointer;
  font-family: inherit;
}

.current-week.active {
  cursor: default;
  opacity: 0.55;
}

.current-week:not(.active):hover {
  background: #e4e6eb;
}

/* --- Mini-calendrier --- */

.popover {
  position: absolute;
  top: calc(100% + 8px);
  left: 0;
  z-index: 20;
  width: 292px;
  max-width: calc(100vw - 40px);
  padding: 12px;
  background: white;
  border: 1px solid #eceef1;
  border-radius: 16px;
  box-shadow: 0 12px 36px rgba(0, 0, 0, 0.16);
}

.pop-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.pop-title {
  font-weight: 600;
  font-size: 0.95rem;
}

.pop-nav {
  width: 30px;
  height: 30px;
  border: none;
  border-radius: 50%;
  background: transparent;
  font-size: 1.05rem;
  color: #1c1e21;
  cursor: pointer;
}

.pop-nav:hover {
  background: #eef0f3;
}

.pop-jours-noms,
.pop-semaine {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
}

.pop-jours-noms {
  margin-bottom: 2px;
  text-align: center;
  font-size: 0.72rem;
  font-weight: 600;
  color: #65676b;
}

.pop-semaine {
  border-radius: 10px;
  margin-bottom: 2px;
}

.pop-semaine:hover {
  background: #eef3fc;
}

.pop-semaine.courante {
  background: #dce8fb;
}

.pop-jour {
  height: 32px;
  border: none;
  border-radius: 10px;
  background: transparent;
  font-family: inherit;
  font-size: 0.85rem;
  color: #1c1e21;
  cursor: pointer;
}

.pop-jour.hors-mois {
  color: #a0a4ab;
}

.pop-jour.aujourdhui {
  font-weight: 700;
  color: white;
  background: #2d62c8;
  border-radius: 50%;
  width: 32px;
  justify-self: center;
}

.pop-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 8px;
  padding-top: 10px;
  border-top: 1px solid #eceef1;
}

.pop-today {
  border: none;
  border-radius: 20px;
  padding: 6px 12px;
  background: #eef0f3;
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 500;
  color: #1c1e21;
  cursor: pointer;
}

.pop-today:hover {
  background: #e4e6eb;
}

.pop-aide {
  font-size: 0.7rem;
  color: #65676b;
  text-align: right;
}

/* --- Petits écrans : le mini-calendrier s'aligne sur toute la largeur de la barre --- */

@media (max-width: 560px) {
  .calendar-toolbar {
    position: relative;
  }

  .week-nav {
    width: 100%;
  }

  /* Le libellé garde une largeur minimale : « Aujourd'hui » passe à la ligne si besoin. */
  .week-picker {
    position: static;
    flex: 1 1 150px;
    min-width: 150px;
  }

  .week-label {
    width: 100%;
    min-width: 0;
  }

  .popover {
    left: 0;
    right: 0;
    width: auto;
    max-width: none;
  }
}

.toolbar-actions {
  display: flex;
  gap: 10px;
}

.calendar-scroll {
  overflow-x: auto;
}

.calendar {
  display: grid;
  grid-template-columns: 40px repeat(7, minmax(72px, 1fr));
  grid-template-rows: auto calc(24 * var(--hauteur-heure));
  min-width: 560px;
}

.corner {
  grid-row: 1;
}

.day-head {
  text-align: center;
  font-size: 0.85rem;
  font-weight: 500;
  padding: 6px 0 10px;
  color: #1c1e21;
}

.day-head.today {
  font-weight: 700;
  color: #2d62c8;
}

.hours {
  grid-row: 2;
  display: flex;
  flex-direction: column;
}

.hour-label {
  height: var(--hauteur-heure);
  font-size: 0.7rem;
  color: #65676b;
  text-align: right;
  padding-right: 8px;
  transform: translateY(-0.45em);
}

.hour-label:first-child {
  transform: none;
}

.day-col {
  grid-row: 2;
  position: relative;
  border-left: 1px solid #eceef1;
  background-image: linear-gradient(to bottom, #eceef1 1px, transparent 1px);
  background-size: 100% var(--hauteur-heure);
}

.day-col:last-child {
  border-right: 1px solid #eceef1;
}

.calendar .day-col {
  border-bottom: 1px solid #eceef1;
}

.bloc {
  position: absolute;
  left: 2px;
  right: 2px;
  border: none;
  border-radius: 6px;
  padding: 0 8px;
  display: flex;
  align-items: center;
  text-align: left;
  font-family: inherit;
  font-size: 0.75rem;
  font-weight: 500;
  cursor: pointer;
  overflow: visible;
}

.bloc:focus-visible {
  outline: 2px solid #111;
  outline-offset: 1px;
  z-index: 3;
}

.bloc:hover {
  z-index: 2;
}

.bloc-label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tooltip {
  position: absolute;
  top: 0;
  left: calc(100% + 8px);
  z-index: 10;
  min-width: 200px;
  max-width: 260px;
  background: #1c1e21;
  color: white;
  border-radius: 12px;
  padding: 10px 12px;
  font-size: 0.8rem;
  font-weight: 400;
  line-height: 1.4;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
  pointer-events: none;
  cursor: default;
}

.tooltip-left {
  left: auto;
  right: calc(100% + 8px);
}

.tooltip-up {
  top: auto;
  bottom: 0;
}
</style>
