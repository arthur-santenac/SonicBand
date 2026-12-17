<!-- Semaine affichée et mini-calendrier : un clic sur un jour affiche toute sa semaine. -->
<template>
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
        <button type="button" class="pop-nav" aria-label="Mois précédent" @click="changerMois(-1)">
          ‹
        </button>
        <span class="pop-title" aria-live="polite">{{ titreMois }}</span>
        <button type="button" class="pop-nav" aria-label="Mois suivant" @click="changerMois(1)">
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
        <button type="button" class="pop-today" @click="revenirAujourdhui">Aujourd'hui</button>
        <span class="pop-aide">Clique sur un jour pour voir sa semaine</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import {
  JOURS_COURTS,
  ajouterJours,
  grilleMois,
  libelleMois,
  libelleSemaine,
  lundiDe,
  toIso,
} from '@/utils/semaine'

const props = defineProps({
  // Lundi de la semaine affichée (Date).
  lundi: { type: Date, required: true },
})
const emit = defineEmits(['update:lundi'])

const aujourdhui = toIso(new Date())
const libelle = computed(() => libelleSemaine(props.lundi))
const lundiIso = computed(() => toIso(props.lundi))

// Le jeudi donne le mois « dominant » de la semaine, affiché à l'ouverture.
const jeudi = computed(() => ajouterJours(props.lundi, 3))

const fmtJour = new Intl.DateTimeFormat('fr-FR', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})
const formaterJour = (date) => fmtJour.format(date)

const ouvert = defineModel('ouvert', { type: Boolean, default: false })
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

function revenirAujourdhui() {
  emit('update:lundi', lundiDe())
  fermerCalendrier(true)
}

// Fermeture au clic en dehors du mini-calendrier.
function clicExterieur(e) {
  if (ouvert.value && !selecteurRef.value?.contains(e.target)) ouvert.value = false
}

onMounted(() => document.addEventListener('pointerdown', clicExterieur))
onBeforeUnmount(() => document.removeEventListener('pointerdown', clicExterieur))
</script>

<style scoped>
.week-picker {
  position: relative;
}

.week-label {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 150px;
  padding: 5px 12px 5px 16px;
  border: 1px solid var(--bord);
  border-radius: 14px;
  background: var(--surface);
  font-family: inherit;
  color: var(--texte);
  text-align: left;
  cursor: pointer;
}

.week-label:hover,
.week-label.ouvert {
  background: var(--fond);
  border-color: var(--bord-fort);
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
  color: var(--texte-doux);
}

.week-label.ouvert .week-label-chevron {
  transform: rotate(180deg);
}

.week-label:focus-visible,
.pop-nav:focus-visible,
.pop-jour:focus-visible,
.pop-today:focus-visible {
  outline: 2px solid var(--bouton);
  outline-offset: 1px;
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
  background: var(--surface);
  border: 1px solid var(--bord-pale);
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
  color: var(--texte);
  cursor: pointer;
}

.pop-nav:hover {
  background: var(--fond-appuye);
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
  color: var(--texte-doux);
}

.pop-semaine {
  border-radius: 10px;
  margin-bottom: 2px;
}

.pop-semaine:hover {
  background: var(--bleu-pale);
}

.pop-semaine.courante {
  background: var(--bleu-clair);
}

.pop-jour {
  height: 32px;
  border: none;
  border-radius: 10px;
  background: transparent;
  font-family: inherit;
  font-size: 0.85rem;
  color: var(--texte);
  cursor: pointer;
}

.pop-jour.hors-mois {
  color: var(--texte-eteint);
}

.pop-jour.aujourdhui {
  font-weight: 700;
  color: #ffffff;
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
  border-top: 1px solid var(--bord-pale);
}

.pop-today {
  border: none;
  border-radius: 20px;
  padding: 6px 12px;
  background: var(--fond-appuye);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--texte);
  cursor: pointer;
}

.pop-today:hover {
  background: var(--fond-gris);
}

.pop-aide {
  font-size: 0.7rem;
  color: var(--texte-doux);
  text-align: right;
}

/* --- Petits écrans : le mini-calendrier s'aligne sur toute la largeur de la barre --- */

@media (max-width: 560px) {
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
</style>
