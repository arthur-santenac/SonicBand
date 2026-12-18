<!-- Les meilleurs créneaux des quatre prochaines semaines ; un admin peut en choisir un. -->
<template>
  <section class="suggestions" aria-labelledby="titre-suggestions">
    <div class="tete">
      <div>
        <h2 id="titre-suggestions">Dates suggérées</h2>
        <p class="aide">Quand le plus de musiciens sont libres, dans les quatre semaines.</p>
      </div>
      <label>
        Durée
        <select v-model.number="duree">
          <option v-for="d in DUREES" :key="d" :value="d">{{ formatMinutes(d) }}</option>
        </select>
      </label>
    </div>

    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <p v-else-if="chargement" class="aide">Chargement…</p>
    <p v-else-if="!suggestions.length" class="aide">
      Aucun créneau libre assez long. Essaie une durée plus courte, ou demande à chacun de
      renseigner ses disponibilités.
    </p>
    <ul v-else>
      <li v-for="s in suggestions" :key="s.date">
        <div class="texte">
          <strong>{{ libelleDateLongue({ date_debut: s.date }) }}</strong>
          <span>{{ libelleHoraire(s) }}</span>
          <span class="libres">
            {{ s.disponibles.length }}/{{ s.nb_membres }} libres : {{ listeNoms(s.disponibles) }}
          </span>
        </div>
        <button v-if="estAdmin" type="button" class="choisir" @click="emit('choisir', s)">
          Choisir
        </button>
      </li>
    </ul>
  </section>
</template>

<script setup>
import { ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { disponibilitesApi } from '@/services/disponibilites'
import { useAuthStore } from '@/stores/auth'
import { libelleDateLongue, libelleHoraire, listeNoms } from '@/utils/evenements'
import { formatMinutes } from '@/utils/semaine'

const DUREES = [60, 90, 120, 180, 240, 360]

const props = defineProps({
  codeGrp: { type: String, required: true },
  estAdmin: { type: Boolean, default: false },
})
const emit = defineEmits(['choisir'])

const auth = useAuthStore()
const duree = ref(180)
const suggestions = ref([])
const { chargement, erreur, charger } = useChargement(
  () => disponibilitesApi.suggestions(auth.token, props.codeGrp, duree.value),
  (data) => (suggestions.value = data),
)
const recharger = () => charger({ silencieux: true })
defineExpose({ recharger })

watch([() => props.codeGrp, duree], () => charger(), { immediate: true })
useTempsReel(recharger, { codeGrp: () => props.codeGrp })
</script>

<style scoped>
.suggestions {
  margin-top: 20px;
  padding: 20px 22px;
  background: var(--surface);
  border-radius: 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.tete {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px 16px;
}

h2 {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--texte-fort);
}

.aide {
  margin: 4px 0 0;
  font-size: 0.85rem;
  color: var(--texte-doux);
}

label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.85rem;
  color: var(--texte-doux);
}

select {
  padding: 8px 10px;
  border: 1px solid var(--bord-doux);
  border-radius: 12px;
  background: var(--fond);
  color: var(--texte);
  font: inherit;
}

ul {
  margin: 10px 0 0;
  padding: 0;
  list-style: none;
}

li {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 0;
  border-top: 1px solid var(--bord-pale);
}

.texte {
  display: flex;
  flex: 1;
  flex-wrap: wrap;
  gap: 2px 12px;
  min-width: 0;
  font-size: 0.9rem;
  color: var(--texte);
}

.texte strong {
  color: var(--texte-fort);
}

.libres {
  flex-basis: 100%;
  font-size: 0.82rem;
  color: var(--texte-doux);
}

.choisir {
  padding: 7px 14px;
  border: 1px solid var(--encre);
  border-radius: 30px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}
</style>
