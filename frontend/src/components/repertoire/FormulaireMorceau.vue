<!-- Ajout d'un morceau au répertoire, avec ses pièces jointes, ou modification de `morceau`. -->
<template>
  <aside class="add-card">
    <h3 :id="morceau ? 'titre-modification' : undefined">
      {{ morceau ? 'Modifier le morceau' : 'Ajouter un morceau' }}
    </h3>
    <form class="manual-form" @submit.prevent="envoyer">
      <label :for="`titre-morceau${suffixe}`">Titre</label>
      <input :id="`titre-morceau${suffixe}`" v-model="titre" maxlength="255" required />
      <label :for="`artiste-morceau${suffixe}`">Artiste</label>
      <input :id="`artiste-morceau${suffixe}`" v-model="artiste" maxlength="255" />
      <label :for="`duree-morceau${suffixe}`">Durée</label>
      <input :id="`duree-morceau${suffixe}`" v-model="duree" maxlength="5" placeholder="3:45" />
      <label :for="`youtube-morceau${suffixe}`">Lien d'écoute (YouTube, Spotify…)</label>
      <input
        :id="`youtube-morceau${suffixe}`"
        v-model="lien"
        type="url"
        maxlength="255"
        placeholder="https://youtube.com/…"
      />
      <label v-if="!morceau" for="pj-morceau">Pièces jointes</label>
      <div v-if="!morceau" class="file-drop">
        <input id="pj-morceau" type="file" multiple @change="choisirFichiers" />
        <p class="hint">
          Partition, tablature, maquette audio, paroles… {{ NB_MAX_PJ }} fichiers de
          {{ TAILLE_MAX_MO }} Mo maximum.
        </p>
        <ul v-if="fichiers.length" class="file-list">
          <li v-for="(f, i) in fichiers" :key="i" class="file-chip">
            <span class="file-open static">
              <span aria-hidden="true">{{
                iconeFichier({ type_mime: f.type, nom_fichier: f.name })
              }}</span>
              {{ f.name }}
            </span>
            <button
              type="button"
              class="file-remove"
              :aria-label="`Ne pas joindre ${f.name}`"
              @click="fichiers.splice(i, 1)"
            >
              ×
            </button>
          </li>
        </ul>
      </div>
      <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
      <button type="submit" class="btn-primary" :disabled="envoi">
        <template v-if="morceau">{{ envoi ? 'Enregistrement…' : 'Enregistrer' }}</template>
        <template v-else>{{ envoi ? 'Ajout…' : 'Ajouter au répertoire' }}</template>
      </button>
    </form>
  </aside>
</template>

<script setup>
import { ref } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { ERREUR_DUREE, formatDuree, lireDuree } from '@/utils/duree'
import { NB_MAX_PJ, TAILLE_MAX_MO, iconeFichier, verifierFichiers } from '@/utils/fichiers'

const props = defineProps({
  // Morceau à modifier ; null pour en ajouter un.
  morceau: { type: Object, default: null },
  erreur: { type: String, default: '' },
  envoi: { type: Boolean, default: false },
})
// `probleme` : message d'erreur à afficher, ou '' pour l'effacer.
const emit = defineEmits(['ajouter', 'probleme'])

const suffixe = props.morceau ? '-modif' : ''
const titre = ref(props.morceau?.titre_song ?? '')
const artiste = ref(props.morceau?.compositeur ?? '')
const duree = ref(props.morceau?.duree ? formatDuree(props.morceau.duree) : '')
const lien = ref(props.morceau?.lien_youtube ?? '')
const fichiers = ref([])

function choisirFichiers(event) {
  const nouveaux = [...fichiers.value, ...event.target.files]
  event.target.value = ''
  const probleme = verifierFichiers(nouveaux)
  emit('probleme', probleme)
  if (!probleme) fichiers.value = nouveaux
}

function envoyer() {
  if (!titre.value.trim()) return
  const secondes = lireDuree(duree.value)
  if (secondes === undefined) return emit('probleme', ERREUR_DUREE)
  const morceau = {
    titre_song: titre.value.trim(),
    compositeur: artiste.value.trim() || null,
    lien_youtube: lien.value.trim() || null,
    url_img: props.morceau?.url_img ?? null,
    duree: secondes,
  }
  emit('ajouter', morceau, [...fichiers.value])
}

// Appelé par le répertoire une fois le morceau enregistré.
function vider() {
  titre.value = ''
  artiste.value = ''
  duree.value = ''
  lien.value = ''
  fichiers.value = []
}

defineExpose({ vider })
</script>

<style scoped>
.manual-form input {
  box-sizing: border-box;
  min-height: 44px;
  padding: 10px 14px;
  border: 1px solid var(--bord-doux);
  border-radius: 12px;
  color: var(--texte);
  background: var(--champ);
  font: inherit;
}

.btn-primary {
  min-height: 42px;
  padding: 9px 16px;
  border: 0;
  border-radius: 22px;
  color: var(--sur-bouton);
  background: var(--bouton);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.add-card {
  min-width: 0;
  padding: 24px;
  border: 1px solid var(--bord-doux);
  border-radius: 20px;
  background: var(--surface);
  box-shadow: 0 1px 4px rgb(0 0 0 / 3%);
}

.file-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 6px;
  padding: 0;
  list-style: none;
}

.file-chip {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  border: 1px solid var(--bord-doux);
  border-radius: 16px;
  background: var(--champ);
}

.file-open {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 190px;
  overflow: hidden;
  padding: 4px 4px 4px 10px;
  border: 0;
  color: var(--texte);
  background: none;
  font: inherit;
  font-size: 0.8rem;
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: pointer;
}

.file-open:hover {
  text-decoration: underline;
}

.file-open.static {
  cursor: default;
  text-decoration: none;
}

.file-remove {
  padding: 2px 9px 2px 4px;
  border: 0;
  color: var(--texte-pale);
  background: none;
  font: inherit;
  font-size: 1rem;
  line-height: 1;
  cursor: pointer;
}

.file-remove:hover {
  color: var(--rouge);
}

.file-drop {
  display: grid;
  gap: 8px;
  padding: 12px;
  border: 1px dashed var(--bord);
  border-radius: 12px;
  background: var(--champ);
}

.file-drop input[type='file'] {
  min-height: 0;
  padding: 2px;
  border: 0;
  background: none;
  font-size: 0.85rem;
}

.file-drop .hint {
  margin: 0;
  color: var(--texte-gris);
  font-size: 0.78rem;
}

.file-drop .file-list {
  margin: 0;
}

.add-card h3 {
  margin: 0 0 16px;
  color: var(--texte);
  font-size: 1.05rem;
}

.manual-form {
  display: grid;
  gap: 8px;
}

.manual-form label {
  margin-top: 4px;
  color: var(--texte);
  font-size: 0.86rem;
  font-weight: 600;
}

.manual-form .btn-primary {
  width: 100%;
  margin-top: 4px;
}

@media (max-width: 1000px) {
  .add-card {
    max-width: none;
  }
}

@media (max-width: 640px) {
  .add-card {
    padding: 16px;
  }
}
</style>
