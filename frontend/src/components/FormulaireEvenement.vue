<template>
  <form class="event-form" :aria-labelledby="idTitre" @submit.prevent="envoyer">
    <h2 :id="idTitre" class="form-title">Fixer une date</h2>

    <fieldset class="field">
      <legend class="field-label">Type d'événement</legend>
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
      <span class="field-label">Nom de l'événement</span>
      <input
        v-model="form.titre"
        type="text"
        maxlength="255"
        placeholder="Enregistrement, séance photo, réunion…"
        required
      />
    </label>

    <div class="row">
      <label class="field">
        <span class="field-label">Jour de début</span>
        <input v-model="form.dateDebut" type="date" :min="aujourdHui" required @change="caler" />
      </label>
      <label class="field">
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
        <input v-model="form.heureDebut" type="time" step="900" required />
      </label>
      <label class="field">
        <span class="field-label">Heure de fin</span>
        <input v-model="form.heureFin" type="time" step="900" required />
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

    <p v-if="erreur" class="form-error" role="alert">{{ erreur }}</p>
    <p v-if="succes" class="form-success" role="status">{{ succes }}</p>

    <div class="actions">
      <button v-if="annulable" type="button" class="btn-outline" @click="emit('annuler')">
        Annuler
      </button>
      <button type="submit" class="btn-dark" :disabled="envoi">
        {{ envoi ? 'Création…' : "Créer l'événement" }}
      </button>
    </div>
  </form>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'
import { TYPES_EVENEMENT, corpsEvenement, erreurFormulaire } from '@/utils/evenements'
import { toIso } from '@/utils/semaine'

const props = defineProps({
  idGrp: { type: Number, required: true },
  // Affiche un bouton « Annuler » (formulaire ouvert dans une fenêtre).
  annulable: { type: Boolean, default: false },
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
    touteJournee: false,
    heureDebut: '19:00',
    heureFin: '22:00',
    lieu: '',
    titre: '',
  }
}

const form = reactive(formulaireVide())
const envoi = ref(false)
const erreur = ref('')
const succes = ref('')

// Le jour de fin suit le jour de début s'il se retrouve avant.
function caler() {
  if (!form.dateFin || form.dateFin < form.dateDebut) form.dateFin = form.dateDebut
}

async function envoyer() {
  erreur.value = ''
  succes.value = ''
  const probleme = erreurFormulaire(form, toIso(new Date()))
  if (probleme) {
    erreur.value = probleme
    return
  }
  envoi.value = true
  try {
    const evenement = await evenementsApi.creer(auth.token, props.idGrp, corpsEvenement(form))
    succes.value =
      {
        concert: "Concert ajouté à l'aperçu du groupe.",
        repetition: "Répétition ajoutée à l'aperçu du groupe.",
      }[evenement.type] ?? `« ${evenement.titre} » ajouté à l'aperçu du groupe.`
    Object.assign(form, formulaireVide())
    store.rafraichirGroupe(props.idGrp).catch(() => {})
    emit('cree', evenement)
  } catch (err) {
    erreur.value = err.message
  } finally {
    envoi.value = false
  }
}
</script>

<style scoped>
.event-form {
  background: white;
  border-radius: 20px;
  padding: 22px 22px 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.form-title {
  margin: 0 0 16px;
  font-size: 1.05rem;
  font-weight: 700;
  color: #000;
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
  color: #65676b;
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
  border: 1px solid #dcdfe4;
  background: white;
  color: #1c1e21;
  border-radius: 12px;
  padding: 10px 6px;
  font-family: inherit;
  font-size: 0.88rem;
  font-weight: 500;
  cursor: pointer;
}

.type-btn.selected {
  background: #111;
  border-color: #111;
  color: white;
}

.row {
  display: flex;
  gap: 12px;
}

input[type='date'],
input[type='time'],
input[type='text'] {
  border: 1px solid #e4e6eb;
  background: #f4f5f7;
  border-radius: 12px;
  padding: 10px 12px;
  font-family: inherit;
  font-size: 0.9rem;
  color: #1c1e21;
  width: 100%;
  box-sizing: border-box;
  min-width: 0;
}

input:focus {
  outline: 2px solid #2f6fe0;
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

.actions {
  display: flex;
  gap: 10px;
  margin-top: 4px;
}

.btn-dark,
.btn-outline {
  flex: 1;
  border-radius: 30px;
  padding: 12px 18px;
  font-family: inherit;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-dark {
  background: #111;
  color: white;
  border: 1px solid #111;
}

.btn-dark:disabled {
  opacity: 0.6;
  cursor: default;
}

.btn-outline {
  background: white;
  color: #1c1e21;
  border: 1px solid #dcdfe4;
}

.form-error,
.form-success {
  border-radius: 12px;
  padding: 9px 12px;
  margin: 0 0 12px;
  font-size: 0.85rem;
}

.form-error {
  background: #fdf0ef;
  color: #c0322b;
}

.form-success {
  background: #e8f3ec;
  color: #1e6b3a;
}
</style>
