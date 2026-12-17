<!-- Durée d'un morceau : un clic l'ouvre en modification. -->
<template>
  <form v-if="edition" class="edition" @submit.prevent="envoyer">
    <input
      ref="champ"
      v-model="texte"
      placeholder="3:45"
      maxlength="5"
      :aria-label="`Durée de ${morceau.titre_song} (minutes:secondes)`"
      @keydown.esc="edition = false"
    />
    <button type="submit" class="valider">OK</button>
    <span v-if="erreur" class="erreur" role="alert">{{ erreur }}</span>
  </form>
  <button
    v-else
    type="button"
    class="duree"
    :class="{ absente: !morceau.duree }"
    :aria-label="`Modifier la durée de ${morceau.titre_song}`"
    @click="ouvrir"
  >
    {{ morceau.duree ? formatDuree(morceau.duree) : '+ Durée' }}
  </button>
</template>

<script setup>
import { nextTick, ref, useTemplateRef } from 'vue'
import { ERREUR_DUREE, formatDuree, lireDuree } from '@/utils/duree'

const props = defineProps({ morceau: { type: Object, required: true } })
const emit = defineEmits(['changer'])

const champ = useTemplateRef('champ')
const edition = ref(false)
const texte = ref('')
const erreur = ref('')

async function ouvrir() {
  texte.value = props.morceau.duree ? formatDuree(props.morceau.duree) : ''
  erreur.value = ''
  edition.value = true
  await nextTick()
  champ.value?.focus()
}

function envoyer() {
  const duree = lireDuree(texte.value)
  if (duree === undefined) {
    erreur.value = ERREUR_DUREE
    return
  }
  edition.value = false
  if (duree !== (props.morceau.duree ?? null)) emit('changer', duree)
}
</script>

<style scoped>
.duree {
  padding: 4px 8px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: none;
  color: var(--texte);
  font: inherit;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
  white-space: nowrap;
}

.duree:hover {
  border-color: var(--bord-fort);
}

.absente {
  color: var(--texte-doux);
  font-size: 0.8rem;
}

.edition {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

input {
  width: 58px;
  padding: 5px 8px;
  border: 1px solid var(--bord-fort);
  border-radius: 8px;
  background: var(--champ);
  color: var(--texte);
  font: inherit;
}

.valider {
  padding: 4px 10px;
  border: none;
  border-radius: 8px;
  background: var(--bouton);
  color: var(--sur-bouton);
  font: inherit;
  cursor: pointer;
}

.erreur {
  flex-basis: 100%;
  color: var(--rouge);
  font-size: 0.78rem;
}
</style>
