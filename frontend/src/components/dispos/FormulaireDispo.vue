<!-- Fenêtre d'ajout ou de modification d'une plage de disponibilité. -->
<template>
  <BaseModal class="modale-dispos" id-titre="dispo-form-title" @fermer="emit('fermer')">
    <form @submit.prevent="enregistrer">
      <h2 id="dispo-form-title">
        {{ formulaire.idDispo ? 'Modifier la disponibilité' : 'Ajouter une disponibilité' }}
      </h2>
      <p class="modal-subtitle">
        Semaine du {{ libelle }}
        <template v-if="formulaire.idDispo && formulaire.recurrente">
          · planning type, modifié à partir de cette semaine
        </template>
      </p>

      <fieldset class="field">
        <legend class="field-label">{{ formulaire.idDispo ? 'Jour' : 'Jours' }}</legend>
        <div class="day-chips">
          <button
            v-for="(court, i) in JOURS_COURTS"
            :key="court"
            type="button"
            class="chip"
            :class="{ selected: formulaire.jours.includes(i) }"
            :aria-pressed="formulaire.jours.includes(i)"
            @click="basculerJour(i)"
          >
            {{ court }}
          </button>
        </div>
      </fieldset>

      <label class="check">
        <input v-model="formulaire.touteJournee" type="checkbox" />
        Toute la journée
      </label>

      <div v-if="!formulaire.touteJournee" class="time-row">
        <label class="field">
          <span class="field-label">Heure de début</span>
          <input v-model="formulaire.debut" type="time" step="900" required />
        </label>
        <label class="field">
          <span class="field-label">Heure de fin</span>
          <input v-model="formulaire.fin" type="time" step="900" required />
        </label>
      </div>

      <label v-if="!formulaire.idDispo" class="check">
        <input v-model="formulaire.repeter" type="checkbox" />
        Répéter chaque semaine (planning type)
      </label>

      <p v-if="probleme || erreur" class="form-error" role="alert">{{ probleme || erreur }}</p>

      <div class="modal-actions">
        <button type="button" class="btn-outline wide" @click="emit('fermer')">Annuler</button>
        <button type="submit" class="btn-dark wide" :disabled="occupe">
          {{ formulaire.idDispo ? 'Enregistrer' : 'Ajouter' }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { reactive, ref } from 'vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { JOURS_COURTS } from '@/utils/semaine'

const props = defineProps({
  // Plage à modifier, ou null pour un ajout.
  plage: { type: Object, default: null },
  // Semaine affichée, en toutes lettres.
  libelle: { type: String, required: true },
  occupe: { type: Boolean, default: false },
  erreur: { type: String, default: '' },
})
// enregistrer({ jours, repeter, horaires })
const emit = defineEmits(['enregistrer', 'fermer'])

const p = props.plage
const formulaire = reactive({
  idDispo: p?.id_dispo ?? null,
  recurrente: p?.recurrente ?? false,
  jours: p ? [p.jour] : [],
  touteJournee: p?.toute_journee ?? false,
  debut: p && !p.toute_journee ? p.heure_debut : '19:00',
  fin: p && !p.toute_journee ? p.heure_fin : '22:00',
  repeter: false,
})
const probleme = ref('')

function basculerJour(i) {
  const f = formulaire
  if (f.idDispo) {
    f.jours = [i]
    return
  }
  f.jours = f.jours.includes(i) ? f.jours.filter((j) => j !== i) : [...f.jours, i]
}

function enregistrer() {
  const f = formulaire
  probleme.value = ''
  if (f.jours.length === 0) {
    probleme.value = 'Choisis au moins un jour.'
    return
  }
  // Une fin à 00:00 veut dire « jusqu'à minuit ».
  if (!f.touteJournee && f.fin !== '00:00' && f.fin <= f.debut) {
    probleme.value = "L'heure de fin doit être après l'heure de début."
    return
  }
  const horairesForm = f.touteJournee
    ? { toute_journee: true }
    : { toute_journee: false, heure_debut: f.debut, heure_fin: f.fin === '00:00' ? '23:59' : f.fin }

  emit('enregistrer', { jours: f.jours, repeter: f.repeter, horaires: horairesForm })
}
</script>

<style scoped>
button {
  font-family: inherit;
}

.btn-outline,
.btn-dark {
  border-radius: 30px;
  padding: 9px 18px;
  font-size: 0.9rem;
  font-weight: 500;
  cursor: pointer;
}

.btn-outline {
  background: var(--surface);
  color: var(--texte);
  border: 1px solid var(--bord);
}

.btn-outline:hover {
  background: var(--fond);
}

.btn-dark {
  background: var(--bouton);
  color: var(--sur-bouton);
  border: 1px solid var(--bouton);
}

.btn-dark:hover {
  background: var(--bouton-survol);
}

.wide {
  flex: 1;
  padding: 12px 18px;
}

button:disabled {
  opacity: 0.6;
  cursor: default;
}

/* Blocs du calendrier (couleurs de la maquette) */

.legend {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 8px;
  margin: 12px 4px 0;
  font-size: 0.8rem;
  color: var(--texte-doux);
}

/* --- Modales --- */
.modale-dispos :deep(.modale) {
  max-width: 540px;
  max-height: calc(100vh - 32px);
  overflow-y: auto;
}

.modale-dispos h2 {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--texte-fort);
}

.modal-subtitle {
  margin: 6px 0 20px;
  color: var(--texte-doux);
  font-size: 0.95rem;
}

fieldset {
  border: none;
  padding: 0;
  margin: 0;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 16px;
  flex: 1;
}

.field-label {
  font-size: 0.85rem;
  color: var(--texte-doux);
  padding: 0;
  margin-bottom: 8px;
}

label.field .field-label {
  margin-bottom: 0;
}

.day-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.chip {
  border: 1px solid var(--bord);
  background: var(--surface);
  border-radius: 30px;
  padding: 9px 16px;
  font-size: 0.9rem;
  font-weight: 500;
  cursor: pointer;
  color: var(--texte);
}

.chip.selected {
  background: var(--bouton);
  border-color: var(--bouton);
  color: var(--sur-bouton);
}

.check {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 4px 0 16px;
  font-size: 0.95rem;
  cursor: pointer;
}

.check input {
  width: 18px;
  height: 18px;
}

.time-row {
  display: flex;
  gap: 14px;
}

.time-row input {
  border: 1px solid var(--bord-doux);
  background: var(--fond);
  border-radius: 12px;
  padding: 12px 14px;
  height: 52px;
  font: inherit;
  font-size: 1rem;
  color: inherit;
  width: 100%;
  outline: none;
  transition:
    border-color 0.15s,
    background-color 0.15s;
}

.form-error {
  color: var(--rouge);
  font-size: 0.9rem;
  margin: 0 0 12px;
}

.modal-actions {
  display: flex;
  gap: 12px;
  margin-top: 8px;
}

@media (max-width: 600px) {
  .modale-dispos :deep(.modale) {
    padding: 22px;
  }
}
</style>
