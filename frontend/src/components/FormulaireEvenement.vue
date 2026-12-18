<template>
  <form class="event-form" :aria-labelledby="idTitre" @submit.prevent="envoyer">
    <h2 :id="idTitre" class="form-title">Fixer une date</h2>

    <fieldset class="field">
      <legend class="field-label">Type d'évènement</legend>
      <div class="type-toggle">
        <button
          v-for="t in TYPES_EVENEMENT"
          :key="t.id"
          type="button"
          class="type-btn"
          :class="{ selected: form.type === t.id }"
          :aria-pressed="form.type === t.id"
          @click="form.type = t.id"
        >
          {{ t.libelle }}
        </button>
      </div>
    </fieldset>

    <label v-if="form.type === 'autre'" class="field">
      <span class="field-label">Nom de l'évènement</span>
      <input
        v-model="form.titre"
        type="text"
        maxlength="255"
        placeholder="Enregistrement, séance photo, réunion…"
        required
      />
    </label>

    <!-- Hick : le cas courant (une date, des heures, un lieu) d'abord ; le reste sur demande. -->
    <div class="row">
      <label class="field">
        <span class="field-label">{{ form.plusieursJours ? 'Jour de début' : 'Date' }}</span>
        <input v-model="form.dateDebut" type="date" :min="aujourdHui" required />
      </label>
      <label v-if="form.plusieursJours" class="field">
        <span class="field-label">Jour de fin</span>
        <input v-model="form.dateFin" type="date" :min="form.dateDebut || aujourdHui" required />
      </label>
    </div>

    <label class="check">
      <input v-model="form.touteJournee" type="checkbox" />
      Toute la journée
    </label>

    <div v-if="!form.touteJournee" class="row">
      <label class="field">
        <span class="field-label">Heure de début</span>
        <input v-model="form.heureDebut" type="time" required />
      </label>
      <label class="field">
        <span class="field-label">Heure de fin</span>
        <input v-model="form.heureFin" type="time" required />
      </label>
    </div>

    <label class="field">
      <span class="field-label">Emplacement</span>
      <input
        v-model="form.lieu"
        type="text"
        maxlength="255"
        :placeholder="{ concert: 'La Cave', repetition: 'Studio Nord' }[form.type] ?? 'Adresse'"
      />
    </label>

    <button
      v-if="!optionsVisibles"
      type="button"
      class="btn-discret btn-petit plus-options"
      @click="options = true"
    >
      + Plus d'options (plusieurs jours, répétition)
    </button>
    <fieldset v-else class="options">
      <legend class="field-label">Plus d'options</legend>
      <label class="check">
        <input v-model="form.plusieursJours" type="checkbox" />
        Sur plusieurs jours
      </label>
      <div class="row">
        <label class="field">
          <span class="field-label">Répétition</span>
          <select v-model="form.semaines" aria-label="Répéter l'évènement">
            <option :value="null">Une seule fois</option>
            <option :value="1">Chaque semaine</option>
            <option :value="2">Toutes les deux semaines</option>
          </select>
        </label>
        <label v-if="form.semaines" class="field">
          <span class="field-label">Jusqu'au{{ nbDates ? ` (${nbDates} dates)` : '' }}</span>
          <input v-model="form.jusquAu" type="date" :min="form.dateDebut" required />
        </label>
      </div>
    </fieldset>

    <BaseAlerte v-if="erreur" compacte>{{ erreur }}</BaseAlerte>
    <BaseAlerte v-if="succes" type="succes" compacte>{{ succes }}</BaseAlerte>

    <div class="actions">
      <button v-if="annulable" type="button" class="btn-outline" @click="emit('annuler')">
        Annuler
      </button>
      <button type="submit" class="btn-dark" :disabled="envoi">
        {{ envoi ? 'Création…' : "Créer l'évènement" }}
      </button>
    </div>
  </form>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'
import { TYPES_EVENEMENT, corpsEvenement, erreurFormulaire, nombreDates } from '@/utils/evenements'
import { toIso } from '@/utils/semaine'

const props = defineProps({
  codeGrp: { type: String, required: true },
  // Affiche un bouton « Annuler » (formulaire ouvert dans une fenêtre).
  annulable: { type: Boolean, default: false },
  // Date suggérée choisie par l'admin : { date, heure_debut, heure_fin }.
  creneau: { type: Object, default: null },
})
const emit = defineEmits(['cree', 'annuler'])

const auth = useAuthStore()
const store = useGroupesStore()

const idTitre = `event-form-${Math.random().toString(36).slice(2, 8)}`
const aujourdHui = toIso(new Date())

function formulaireVide() {
  return {
    type: 'repetition',
    dateDebut: aujourdHui,
    dateFin: aujourdHui,
    plusieursJours: false,
    touteJournee: false,
    heureDebut: '19:00',
    heureFin: '22:00',
    semaines: null,
    jusquAu: '',
    lieu: '',
    titre: '',
  }
}

const form = reactive(formulaireVide())
const { enCours: envoi, erreur, lancer } = useAction()
const succes = ref('')
const nbDates = computed(() => nombreDates(form))

// Sur un seul jour, le jour de fin est le jour de début ; sinon il ne peut pas être avant.
function caler() {
  if (!form.plusieursJours || !form.dateFin || form.dateFin < form.dateDebut) {
    form.dateFin = form.dateDebut
  }
}

watch(() => [form.dateDebut, form.plusieursJours], caler)

// Les options restent ouvertes tant qu'elles sont utilisées : rien de caché ne s'applique.
const options = ref(false)
const optionsVisibles = computed(() => options.value || form.plusieursJours || !!form.semaines)

watch(
  () => props.creneau,
  (c) => {
    if (!c) return
    Object.assign(form, {
      dateDebut: c.date,
      dateFin: c.date,
      plusieursJours: false,
      touteJournee: false,
      heureDebut: c.heure_debut,
      heureFin: c.heure_fin,
    })
    succes.value = ''
  },
  { immediate: true },
)

function messageAjout({ type, titre }, nb) {
  if (nb > 1) return `${nb} dates ajoutées à l'aperçu du groupe.`
  if (type === 'concert') return "Concert ajouté à l'aperçu du groupe."
  if (type === 'repetition') return "Répétition ajoutée à l'aperçu du groupe."
  return `« ${titre} » ajouté à l'aperçu du groupe.`
}

function envoyer() {
  succes.value = ''
  erreur.value = erreurFormulaire(form, toIso(new Date()))
  if (erreur.value) return
  lancer(async () => {
    const nb = nbDates.value
    const evenement = await evenementsApi.creer(auth.token, props.codeGrp, corpsEvenement(form))
    succes.value = messageAjout(evenement, nb)
    Object.assign(form, formulaireVide())
    options.value = false
    store.rafraichirGroupe(props.codeGrp).catch(() => {})
    emit('cree', evenement)
  })
}
</script>

<style scoped>
.event-form {
  background: var(--surface);
  border-radius: 20px;
  padding: 22px 22px 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.form-title {
  margin: 0 0 16px;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--texte-fort);
}

fieldset {
  border: none;
  margin: 0;
  padding: 0;
  min-width: 0;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 14px;
  flex: 1;
  min-width: 0;
}

.field-label {
  font-size: 0.82rem;
  color: var(--texte-doux);
  padding: 0;
}

fieldset .field-label {
  margin-bottom: 6px;
}

.type-toggle {
  display: flex;
  gap: 6px;
}

.type-btn {
  flex: 1;
  border: 1px solid var(--bord);
  background: var(--surface);
  color: var(--texte);
  border-radius: 12px;
  padding: 10px 6px;
  font-family: inherit;
  font-size: 0.88rem;
  font-weight: 500;
  cursor: pointer;
}

.type-btn.selected {
  background: var(--bouton);
  border-color: var(--bouton);
  color: var(--sur-bouton);
}

.row {
  display: flex;
  gap: 12px;
}

input[type='date'],
input[type='time'],
input[type='text'],
select {
  border: 1px solid var(--bord-doux);
  background: var(--fond);
  border-radius: 12px;
  padding: 10px 12px;
  font-family: inherit;
  font-size: 0.9rem;
  color: var(--texte);
  width: 100%;
  box-sizing: border-box;
  min-width: 0;
}

.field input,
.field select {
  height: 52px;
  line-height: inherit;
  transition:
    border-color 0.15s,
    background-color 0.15s;
}

.field input::placeholder {
  color: var(--texte-pale);
}

input:focus,
select:focus {
  outline: 2px solid var(--bleu-vif);
  outline-offset: 1px;
}

.check {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 14px;
  font-size: 0.9rem;
  cursor: pointer;
}

.check input {
  width: 16px;
  height: 16px;
}

.plus-options {
  margin-bottom: 14px;
}

.options {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 0;
  padding: 12px 14px;
  border: 1px solid var(--bord-doux);
  border-radius: 14px;
  margin-bottom: 14px;
}

.options legend {
  padding: 0 6px;
}

.actions {
  display: flex;
  gap: 10px;
  margin-top: 4px;
}

.actions > button {
  flex: 1;
}
</style>
