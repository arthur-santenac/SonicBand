<!-- Commentaires laissés avec les réponses, et saisie du sien une fois qu'on a répondu. -->
<template>
  <div v-if="commentaires.length || event.ma_reponse" class="commentaires">
    <ul v-if="commentaires.length">
      <li v-for="c in commentaires" :key="c.id_user">
        <span class="dot" :class="'dot-' + c.reponse"></span>
        <strong>{{ c.nom_user }}</strong> {{ c.commentaire }}
      </li>
    </ul>

    <form v-if="edition" class="saisie" @submit.prevent="envoyer">
      <input
        v-model="texte"
        maxlength="300"
        placeholder="Ex. j'arrive à 20h"
        :aria-label="`Ton commentaire pour ${event.titre}`"
      />
      <button type="submit" class="lien" :disabled="occupe">Enregistrer</button>
      <button type="button" class="lien" @click="edition = false">Annuler</button>
    </form>
    <button v-else-if="event.ma_reponse" type="button" class="lien" @click="ouvrir">
      {{ event.mon_commentaire ? 'Modifier mon commentaire' : '+ Ajouter un commentaire' }}
    </button>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  event: { type: Object, required: true },
  occupe: { type: Boolean, default: false },
})
const emit = defineEmits(['commenter'])

const edition = ref(false)
const texte = ref('')

const commentaires = computed(() =>
  [
    ['present', props.event.presents],
    ['peut_etre', props.event.peut_etre],
    ['absent', props.event.absents],
  ].flatMap(([reponse, musiciens]) =>
    musiciens.filter((m) => m.commentaire).map((m) => ({ ...m, reponse })),
  ),
)

function ouvrir() {
  texte.value = props.event.mon_commentaire ?? ''
  edition.value = true
}

function envoyer() {
  emit('commenter', texte.value.trim())
  edition.value = false
}
</script>

<style scoped>
.commentaires {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 16px;
  flex-basis: 100%;
  order: 3;
  font-size: 0.85rem;
  color: var(--texte);
}

ul {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  min-width: 0;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  min-width: 0;
  overflow-wrap: anywhere;
}

li .dot {
  display: inline-block;
  margin-right: 4px;
}

.saisie {
  display: flex;
  flex: 1 1 280px;
  gap: 8px;
}

input {
  flex: 1;
  min-width: 0;
  padding: 7px 12px;
  border: 1px solid var(--bord-fort);
  border-radius: 12px;
  background: var(--fond);
  color: var(--texte);
  font: inherit;
}

.lien {
  padding: 2px 0;
  border: none;
  background: none;
  color: var(--bleu-texte);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}
</style>
