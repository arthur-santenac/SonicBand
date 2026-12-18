<!-- Formulaire des admins : horaires, heure d'arrivée, lieu et nom de l'évènement. -->
<template>
  <form class="card" @submit.prevent="enregistrer">
    <h2 class="card-title">Horaires et lieu</h2>
    <p class="card-label">Quand l'évènement a lieu, quand les musiciens doivent être là, et où.</p>

    <div v-if="!evenement.toute_journee" class="row">
      <label class="field heure">
        <span class="field-label">Début</span>
        <input v-model="form.heure_debut" type="time" step="300" required />
      </label>
      <label class="field heure">
        <span class="field-label">Fin</span>
        <input v-model="form.heure_fin" type="time" step="300" required />
      </label>
    </div>
    <div class="row">
      <label class="field heure">
        <span class="field-label">Heure d'arrivée</span>
        <input v-model="form.heure_arrivee" type="time" step="300" />
      </label>
      <label class="field">
        <span class="field-label">Lieu</span>
        <input v-model="form.lieu" type="text" maxlength="255" placeholder="La Cave" />
      </label>
    </div>
    <label v-if="evenement.type === 'autre'" class="field">
      <span class="field-label">Nom de l'événement</span>
      <input v-model="form.titre" type="text" maxlength="255" required />
    </label>

    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <BaseAlerte v-if="succes" type="succes">{{ succes }}</BaseAlerte>
    <button type="submit" class="btn-dark" :disabled="envoi">
      {{ envoi ? 'Enregistrement…' : 'Enregistrer' }}
    </button>
  </form>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'

const props = defineProps({
  codeGrp: { type: String, required: true },
  evenement: { type: Object, required: true },
})
const emit = defineEmits(['maj'])

const auth = useAuthStore()
const store = useGroupesStore()

const form = reactive({})
const { enCours: envoi, erreur, lancer } = useAction()
const succes = ref('')

const valeursForm = (ev) => ({
  heure_debut: ev.heure_debut ?? '',
  heure_fin: ev.heure_fin ?? '',
  heure_arrivee: ev.heure_arrivee ?? '',
  lieu: ev.lieu ?? '',
  titre: ev.titre,
})

// Quand l'évènement est rechargé (temps réel), on met à jour les champs, sauf ceux
// que l'admin est en train de modifier : sa saisie n'est pas écrasée.
watch(
  () => props.evenement,
  (ev, ancien) => {
    const avant = ancien ? valeursForm(ancien) : null
    for (const [champ, valeur] of Object.entries(valeursForm(ev))) {
      if (!avant || form[champ] === avant[champ]) form[champ] = valeur
    }
  },
  { immediate: true },
)

function enregistrer() {
  succes.value = ''
  const champs = {
    heure_arrivee: form.heure_arrivee || null,
    lieu: form.lieu,
  }
  if (!props.evenement.toute_journee) {
    champs.heure_debut = form.heure_debut
    champs.heure_fin = form.heure_fin
  }
  if (props.evenement.type === 'autre') champs.titre = form.titre
  lancer(async () => {
    const maj = await evenementsApi.modifier(
      auth.token,
      props.codeGrp,
      props.evenement.code_event,
      champs,
    )
    Object.assign(form, valeursForm(maj))
    emit('maj', maj)
    succes.value = 'Enregistré. Tous les membres du groupe peuvent le voir.'
    store.rafraichirGroupe(props.codeGrp).catch(() => {})
  })
}
</script>

<style scoped>
.row {
  display: flex;
  gap: 14px;
}

.row .field:not(.heure) {
  flex: 1;
}

.heure {
  width: 150px;
  flex-shrink: 0;
}
</style>
