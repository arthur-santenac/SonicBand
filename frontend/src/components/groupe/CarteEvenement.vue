<!-- Un évènement de l'aperçu : date, pages de préparation, réponses et actions. -->
<template>
  <li class="event-card">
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
    </div>

    <nav class="event-links" :aria-label="`Préparer : ${event.titre}`">
      <RouterLink
        v-for="lien in LIENS_EVENEMENT"
        :key="lien.section"
        class="btn-outline"
        :to="{
          name: 'event',
          params: { id: idGrp, idEvent: event.id_event, section: lien.section },
        }"
      >
        {{ lien.libelle }}
      </RouterLink>
    </nav>

    <div class="event-stats">
      <span
        v-for="c in compteurs"
        :key="c.cle"
        class="stat"
        tabindex="0"
        :aria-label="`${c.musiciens.length} sur ${nbMusiciens(event)} ${c.libelle} : ${listeNoms(c.musiciens)}`"
      >
        <span class="dot" :class="'dot-' + c.cle"></span>
        <strong>{{ c.musiciens.length }}/{{ nbMusiciens(event) }}</strong> {{ c.libelle }}
        <span class="tip" role="tooltip">{{ listeNoms(c.musiciens) }}</span>
      </span>
    </div>

    <div class="event-actions">
      <button
        type="button"
        class="btn-answer"
        :class="{ selected: event.ma_reponse === 'present' }"
        :aria-pressed="event.ma_reponse === 'present'"
        :disabled="occupe"
        @click="repondre('present')"
      >
        Je viens
      </button>
      <button
        type="button"
        class="btn-answer"
        :class="{ selected: event.ma_reponse === 'absent' }"
        :aria-pressed="event.ma_reponse === 'absent'"
        :disabled="occupe"
        @click="repondre('absent')"
      >
        Je ne peux pas
      </button>
      <button
        v-if="estAdmin"
        type="button"
        class="btn-delete"
        :aria-label="`Supprimer ${event.titre}`"
        title="Supprimer l'événement"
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
    </div>
  </li>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import {
  libelleHeure,
  libelleHoraire,
  libelleJours,
  libelleType,
  listeNoms,
  nbMusiciens,
} from '@/utils/evenements'

const props = defineProps({
  idGrp: { type: Number, required: true },
  event: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
  // Réponse en cours d'envoi.
  occupe: { type: Boolean, default: false },
})
const emit = defineEmits(['repondre', 'supprimer'])

const LIENS_EVENEMENT = [
  { section: 'infos', libelle: 'Infos' },
  { section: 'setlist', libelle: 'Setlist' },
  { section: 'materiel', libelle: 'Matériel' },
]

const compteurs = computed(() => [
  { cle: 'present', libelle: 'Présents', musiciens: props.event.presents },
  { cle: 'absent', libelle: 'Absents', musiciens: props.event.absents },
  { cle: 'none', libelle: 'Sans rép.', musiciens: props.event.sans_reponse },
])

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
  background: white;
  border-radius: 20px;
  padding: 14px 16px 14px 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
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
  color: #000;
}

.event-date span {
  font-size: 0.85rem;
  color: #65676b;
}

.event-info {
  min-width: 170px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  margin-right: auto;
}

.event-type {
  font-size: 0.8rem;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 20px;
}

.type-repetition {
  background-color: #d6e4fd;
  color: #1c3d7a;
}

.type-autre {
  background-color: #fbe7c6;
  color: #6b4a12;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.arrivee {
  font-size: 0.78rem !important;
  color: #1c3d7a !important;
  font-weight: 500;
}

.type-concert {
  background-color: #ead9f9;
  color: #4b2a6b;
}

.event-place {
  font-size: 0.95rem;
  font-weight: 500;
  color: #1c1e21;
}

.event-links {
  display: flex;
  gap: 8px;
}

.btn-outline {
  text-decoration: none;
  background: white;
  border: 1px solid #1c1e21;
  color: #1c1e21;
  border-radius: 30px;
  padding: 7px 14px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-outline:hover {
  background-color: #f4f5f7;
}

.event-stats {
  display: flex;
  align-items: center;
  gap: 14px;
  background-color: #f4f5f7;
  border-radius: 14px;
  padding: 8px 14px;
  font-size: 0.85rem;
  color: #65676b;
  white-space: nowrap;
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
  outline: 2px solid #2f6fe0;
  outline-offset: 2px;
}

/* Infobulle : le nom des musiciens qui ont donné cette réponse */
.tip {
  display: none;
  position: absolute;
  bottom: calc(100% + 8px);
  left: 50%;
  transform: translateX(-50%);
  background: #1c1e21;
  color: white;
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
  color: #000;
  font-weight: 700;
  font-size: 0.95rem;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.dot-present {
  background-color: #2f6fe0;
}

.dot-absent {
  background-color: #c0322b;
}

.dot-none {
  background-color: #8a8d93;
}

.event-actions {
  display: flex;
  gap: 8px;
}

.btn-answer {
  background: white;
  border: 1px solid #ccd0d5;
  color: #1c1e21;
  border-radius: 30px;
  padding: 8px 16px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color 0.2s,
    border-color 0.2s;
}

.btn-answer:hover {
  border-color: #1c1e21;
}

.btn-answer:disabled {
  cursor: default;
}

.btn-delete {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid transparent;
  background: transparent;
  color: #8a8d93;
  cursor: pointer;
}

.btn-delete:hover {
  color: #c0322b;
  background: #fdf0ef;
}

/* Le formulaire apporte déjà son fond blanc et ses marges. */

.btn-answer.selected {
  background-color: #111;
  border-color: #111;
  color: white;
}

@media (max-width: 1200px) {
  .event-card {
    flex-wrap: wrap;
  }
  .event-links,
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
    flex-wrap: wrap;
    white-space: normal;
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
