<!-- Rôles d'un musicien (chant, batterie…) : étiquettes, et saisie pour qui a le droit. -->
<template>
  <div class="fonctions">
    <template v-if="!edition">
      <span v-for="f in fonctions" :key="f" class="fonction">{{ f }}</span>
      <button v-if="modifiable" type="button" class="lien" @click="ouvrir">
        {{ fonctions.length ? 'Modifier' : '+ Ajouter un rôle' }}
      </button>
    </template>

    <form v-else class="edition" @submit.prevent="enregistrer">
      <p v-if="erreur" class="erreur" role="alert">{{ erreur }}</p>
      <div class="choix" role="group" :aria-label="`Rôles de ${nom}`">
        <button
          v-for="f in propositions"
          :key="f"
          type="button"
          class="fonction"
          :aria-pressed="choisies.includes(f)"
          @click="basculer(f)"
        >
          {{ f }}
        </button>
      </div>
      <div class="rangee">
        <input v-model="libre" maxlength="50" placeholder="Autre rôle" aria-label="Autre rôle" />
        <button type="submit" class="btn-enregistrer" :disabled="enCours">Enregistrer</button>
        <button type="button" class="lien" :disabled="enCours" @click="edition = false">
          Annuler
        </button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useAction } from '@/composables/useAction'

const SUGGESTIONS = [
  'Chant',
  'Guitare',
  'Basse',
  'Batterie',
  'Clavier',
  'Percussions',
  'Cuivres',
  'Cordes',
  'Technicien son',
  'Technicien lumière',
  'Management',
]

const props = defineProps({
  nom: { type: String, required: true },
  fonctions: { type: Array, default: () => [] },
  modifiable: { type: Boolean, default: false },
  // Enregistre la nouvelle liste (renvoie une promesse).
  changer: { type: Function, required: true },
})

const { enCours, erreur, lancer } = useAction()
const edition = ref(false)
const choisies = ref([])
const libre = ref('')
const propositions = computed(() => [...new Set([...SUGGESTIONS, ...choisies.value])])

function ouvrir() {
  choisies.value = [...props.fonctions]
  libre.value = ''
  erreur.value = ''
  edition.value = true
}

function basculer(f) {
  choisies.value = choisies.value.includes(f)
    ? choisies.value.filter((x) => x !== f)
    : [...choisies.value, f]
}

async function enregistrer() {
  const liste = [...choisies.value, libre.value.trim()].filter(Boolean)
  if (await lancer(() => props.changer(liste))) edition.value = false
}
</script>

<style scoped>
.fonctions,
.choix,
.rangee {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.fonctions {
  margin-top: 4px;
}

.edition {
  display: grid;
  gap: 8px;
  width: 100%;
}

.fonction {
  padding: 2px 10px;
  border: 1px solid transparent;
  border-radius: 20px;
  background: var(--fond-gris);
  color: var(--texte);
  font: inherit;
  font-size: 0.78rem;
  font-weight: 600;
}

button.fonction {
  padding: 5px 12px;
  border-color: var(--bord-fort);
  background: transparent;
  cursor: pointer;
}

button.fonction[aria-pressed='true'] {
  border-color: var(--encre);
  background: var(--encre);
  color: var(--sur-bouton);
}

.lien {
  padding: 2px 4px;
  border: none;
  background: none;
  color: var(--bleu-texte);
  font: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

input {
  flex: 1 1 140px;
  min-width: 0;
  padding: 8px 12px;
  border: 1px solid var(--bord-fort);
  border-radius: 12px;
  background: var(--fond);
  color: var(--texte);
  font: inherit;
  font-size: 0.85rem;
}

.btn-enregistrer {
  padding: 7px 14px;
  border: none;
  border-radius: 30px;
  background: var(--bouton);
  color: var(--sur-bouton);
  font: inherit;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.erreur {
  margin: 0;
  color: var(--rouge);
  font-size: 0.85rem;
}
</style>
