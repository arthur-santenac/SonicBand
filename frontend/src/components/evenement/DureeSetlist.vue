<!-- Durée totale de la setlist, comparée à la durée visée. Imprimée avec la setlist. -->
<template>
  <div class="bilan">
    <p>
      <strong>Durée : {{ formatDuree(bilan.total) }}</strong>
      <template v-if="evenement.duree_visee"> sur {{ evenement.duree_visee }} min visées</template>
      <span v-if="bilan.depassement" class="depasse">
        · dépasse de {{ formatDuree(bilan.depassement) }}
      </span>
      <span v-if="bilan.sansDuree" class="manque">
        · {{ bilan.sansDuree }} morceau{{ bilan.sansDuree > 1 ? 'x' : '' }} sans durée
      </span>
    </p>
    <label v-if="estAdmin" class="no-print">
      Durée visée
      <input
        :value="evenement.duree_visee"
        type="number"
        min="1"
        max="1440"
        placeholder="60"
        @change="changer"
      />
      min
    </label>
    <BaseAlerte v-if="erreur" class="no-print">{{ erreur }}</BaseAlerte>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { bilanSetlist, formatDuree } from '@/utils/duree'

const props = defineProps({
  codeGrp: { type: String, required: true },
  evenement: { type: Object, required: true },
  setlist: { type: Array, required: true },
  estAdmin: { type: Boolean, default: false },
})
const emit = defineEmits(['maj'])

const auth = useAuthStore()
const bilan = computed(() => bilanSetlist(props.setlist, props.evenement.duree_visee))
const { erreur, lancer } = useAction()

async function changer({ target }) {
  const ok = await lancer(async () => {
    const champs = { duree_visee: target.value === '' ? null : Number(target.value) }
    emit(
      'maj',
      await evenementsApi.modifier(auth.token, props.codeGrp, props.evenement.code_event, champs),
    )
  })
  if (!ok) target.value = props.evenement.duree_visee ?? ''
}
</script>

<style scoped>
.bilan {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--bord-pale);
  font-size: 0.9rem;
}

p {
  margin: 0;
}

.depasse {
  color: var(--rouge);
  font-weight: 600;
}

.manque,
label {
  color: var(--texte-doux);
}

label {
  display: flex;
  align-items: center;
  gap: 6px;
}

input {
  width: 70px;
  padding: 7px 10px;
  border: 1px solid var(--bord-doux);
  border-radius: 10px;
  background: var(--fond);
  color: var(--texte);
  font: inherit;
}

.alerte {
  flex-basis: 100%;
  margin: 0;
}
</style>
