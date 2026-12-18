<!-- Un évènement de l'aperçu : date, pages de préparation, réponses et actions. -->
<template>
  <li class="event-card" :class="{ 'avec-suppression': estAdmin }">
    <!-- Hick : la carte n'offre qu'une entrée vers l'évènement, dont la page a ses onglets. -->
    <RouterLink class="event-main" :to="lienEvenement(groupe, event)" tabindex="-1">
      <div class="event-date">
        <strong>{{ libelleJours(event) }}</strong>
        <span>{{ libelleHoraire(event) }}</span>
        <span v-if="event.heure_arrivee" class="arrivee">
          Arrivée {{ libelleHeure(event.heure_arrivee) }}
        </span>
      </div>

      <div class="event-info">
        <span class="event-type" :class="'type-' + event.type" :title="event.titre">
          {{ libelleType(event.type, event.titre) }}
        </span>
        <span class="event-place">{{ event.lieu || 'Lieu à préciser' }}</span>
        <EtatConcert :etat="event.etat" />
        <span v-if="event.id_serie" class="event-serie">↻ Se répète</span>
      </div>
    </RouterLink>

    <RouterLink
      class="btn-outline btn-petit event-preparer"
      :to="lienEvenement(groupe, event)"
      :aria-label="`Préparer : ${event.titre}`"
    >
      Préparer ›
    </RouterLink>

    <div class="event-stats">
      <div class="stats-compteurs">
        <span
          v-for="c in compteurs"
          :key="c.cle"
          class="stat"
          tabindex="0"
          :aria-label="`${c.musiciens.length} sur ${nbMusiciens(event)} ${c.libelle} : ${listeNoms(c.musiciens)}`"
        >
          <span class="dot" :class="'dot-' + c.cle"></span>
          <!-- La clé recrée le nombre quand il change : son animation le signale. -->
          <strong :key="c.musiciens.length" :class="{ change: monte }">
            {{ c.musiciens.length }}/{{ nbMusiciens(event) }}
          </strong>
          {{ c.libelle }}
          <span class="tip" role="tooltip">{{ listeNoms(c.musiciens) }}</span>
        </span>
      </div>
      <button
        v-if="estAdmin && aRelancer"
        type="button"
        class="btn-outline btn-petit"
        title="Envoyer un rappel à ceux qui n'ont pas répondu"
        :disabled="occupe"
        @click="emit('relancer')"
      >
        Relancer
      </button>
    </div>

    <div class="event-actions">
      <button
        v-for="r in REPONSES"
        :key="r.id"
        type="button"
        class="btn-answer"
        :class="[r.id, { selected: event.ma_reponse === r.id }]"
        :aria-pressed="event.ma_reponse === r.id"
        :disabled="occupe"
        @click="repondre(r.id)"
      >
        {{ r.libelle }}
      </button>
    </div>

    <!-- Fitts : la suppression est loin des réponses, dans le coin de la carte. -->
    <button
      v-if="estAdmin"
      type="button"
      class="btn-delete"
      :aria-label="`Supprimer ${event.titre}`"
      title="Supprimer l'évènement"
      @click="emit('supprimer')"
    >
      <svg
        viewBox="0 0 24 24"
        width="16"
        height="16"
        stroke="currentColor"
        stroke-width="2"
        fill="none"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <path d="M3 6h18" />
        <path d="M8 6V4h8v2" />
        <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
      </svg>
    </button>

    <CommentairesEvenement
      :event="event"
      :occupe="occupe"
      @commenter="emit('repondre', event.ma_reponse, $event)"
    />
  </li>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import EtatConcert from '@/components/evenement/EtatConcert.vue'
import CommentairesEvenement from '@/components/groupe/CommentairesEvenement.vue'
import { useAuthStore } from '@/stores/auth'
import {
  REPONSES,
  libelleHeure,
  libelleHoraire,
  libelleJours,
  libelleType,
  listeNoms,
  nbMusiciens,
} from '@/utils/evenements'
import { lienEvenement } from '@/utils/adresses'

const props = defineProps({
  groupe: { type: Object, required: true },
  event: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
  // Réponse en cours d'envoi.
  occupe: { type: Boolean, default: false },
})
const emit = defineEmits(['repondre', 'relancer', 'supprimer'])

const compteurs = computed(() => [
  { cle: 'present', libelle: 'Présents', musiciens: props.event.presents },
  { cle: 'absent', libelle: 'Absents', musiciens: props.event.absents },
  { cle: 'none', libelle: 'Sans rép.', musiciens: props.event.sans_reponse },
])

// Quelqu'un d'autre que moi n'a pas répondu.
const auth = useAuthStore()
const aRelancer = computed(() =>
  props.event.sans_reponse.some((m) => m.id_user !== auth.user?.id_user),
)

// Pas d'animation des compteurs au premier affichage.
const monte = ref(false)
onMounted(() => (monte.value = true))

// Recliquer sur le même bouton ne retire pas la réponse (manuel §3).
function repondre(reponse) {
  if (props.event.ma_reponse !== reponse) emit('repondre', reponse)
}
</script>

<style scoped>
button {
  font-family: inherit;
}

.event-card {
  position: relative;
  background: var(--surface);
  border-radius: 20px;
  padding: 14px 16px 14px 24px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.event-card.avec-suppression {
  padding-right: 52px;
}

.event-main {
  display: flex;
  align-items: center;
  gap: 12px 16px;
  margin-right: auto;
  color: inherit;
  text-decoration: none;
  border-radius: 12px;
}

.event-main:hover .event-place {
  text-decoration: underline;
}

.event-date {
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 110px;
  flex-shrink: 0;
}

.event-date strong {
  font-size: 1rem;
  font-weight: 700;
  color: var(--texte-fort);
}

.event-date span {
  font-size: 0.85rem;
  color: var(--texte-doux);
}

.event-info {
  min-width: 170px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}

.event-type {
  font-size: 0.8rem;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 20px;
}

.type-repetition {
  background-color: var(--bleu-clair);
  color: var(--bleu-texte);
}

.type-autre {
  background-color: var(--ambre-pale);
  color: var(--ambre-texte);
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.arrivee {
  font-size: 0.78rem !important;
  color: var(--bleu-texte) !important;
  font-weight: 500;
}

.type-concert {
  background-color: var(--violet-pale);
  color: var(--violet-texte);
}

.event-place {
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--texte);
}

.event-serie {
  font-size: 0.78rem;
  color: var(--texte-doux);
}

.event-stats {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  background-color: var(--fond);
  border-radius: 14px;
  padding: 8px 14px;
  font-size: 0.85rem;
  color: var(--texte-doux);
  white-space: nowrap;
}

.stats-compteurs {
  display: flex;
  align-items: center;
  gap: 14px;
}

.stat {
  position: relative;
  display: flex;
  align-items: center;
  gap: 5px;
  cursor: default;
  border-radius: 8px;
}

.stat:focus-visible {
  outline: 2px solid var(--bleu-vif);
  outline-offset: 2px;
}

/* Infobulle : le nom des musiciens qui ont donné cette réponse */
.tip {
  display: none;
  position: absolute;
  bottom: calc(100% + 8px);
  left: 50%;
  transform: translateX(-50%);
  background: var(--encre);
  color: var(--sur-bouton);
  font-size: 0.8rem;
  font-weight: 500;
  padding: 6px 10px;
  border-radius: 8px;
  white-space: nowrap;
  z-index: 10;
  pointer-events: none;
}

.stat:hover .tip,
.stat:focus .tip {
  display: block;
}

.stat strong {
  display: inline-block;
  color: var(--texte-fort);
  font-weight: 700;
  font-size: 0.95rem;
}

.event-actions {
  display: flex;
  gap: 8px;
}

/* Fitts : la réponse est l'action la plus fréquente, souvent au téléphone : 44 px de haut. */
.btn-answer {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 44px;
  background: var(--surface);
  border: 1px solid var(--bord-fort);
  color: var(--texte);
  border-radius: 30px;
  padding: 8px 18px;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color 0.2s,
    border-color 0.2s,
    color 0.2s;
}

.btn-answer:hover {
  border-color: var(--encre);
}

.btn-answer:disabled {
  cursor: default;
}

.btn-answer.present.selected {
  background-color: var(--vert-pale);
  border-color: var(--vert);
  color: var(--vert);
}

.btn-answer.absent.selected {
  background-color: var(--rouge-pale);
  border-color: var(--rouge);
  color: var(--rouge);
}

/* Coche de la réponse choisie (en CSS : elle ne change pas le nom du bouton). */
.btn-answer.selected::before {
  content: '✓';
  animation: apparition 0.25s ease-out;
}

@keyframes apparition {
  from {
    transform: scale(0.3);
    opacity: 0;
  }
}

.stat strong.change {
  animation: apparition 0.3s ease-out;
}

.btn-delete {
  position: absolute;
  top: 10px;
  right: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid transparent;
  background: transparent;
  color: var(--texte-pale);
  cursor: pointer;
}

.btn-delete:hover {
  color: var(--rouge);
  background: var(--rouge-pale);
}

@media (prefers-reduced-motion: reduce) {
  .btn-answer.selected::before,
  .stat strong.change {
    animation: none;
  }
}

@media (max-width: 1500px) {
  .event-preparer,
  .event-stats {
    order: 1;
  }
  .event-actions {
    order: 2;
    margin-left: auto;
  }
}

@media (max-width: 768px) {
  .event-card {
    padding: 16px;
  }
  .event-stats {
    white-space: normal;
  }
  .stats-compteurs {
    flex-wrap: wrap;
  }
  .event-actions {
    width: 100%;
    margin-left: 0;
  }
  .btn-answer {
    flex: 1;
  }
}
</style>

<!-- Pastilles des réponses, aussi dans CommentairesEvenement. -->
<style>
.event-card .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.event-card .dot-present {
  background-color: var(--bleu-vif);
}

.event-card .dot-absent {
  background-color: #c0322b;
}

.event-card .dot-none {
  background-color: #8a8d93;
}
</style>
