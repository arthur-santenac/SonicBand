<!-- Morceaux d'un répertoire, avec leurs liens d'écoute et leurs pièces jointes. -->
<template>
  <div class="table-scroll">
    <table>
      <thead>
        <tr>
          <th scope="col">Titre</th>
          <th scope="col">Artiste</th>
          <th scope="col">Durée</th>
          <th scope="col">Écouter</th>
          <th scope="col">Pièces jointes</th>
          <th scope="col"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="morceau in morceaux" :key="morceau.id_song">
          <td class="song-title">
            <img v-if="morceau.url_img" :src="morceau.url_img" alt="" />
            {{ morceau.titre_song }}
          </td>
          <td class="song-artist">{{ morceau.compositeur || 'Artiste inconnu' }}</td>
          <td><DureeMorceau :morceau="morceau" @changer="emit('duree', morceau, $event)" /></td>
          <td class="song-links">
            <template v-if="liensEcoute(morceau, preferee).length">
              <a
                v-for="lien in liensEcoute(morceau, preferee)"
                :key="lien.url"
                :href="lien.url"
                target="_blank"
                rel="noopener noreferrer"
              >
                {{ lien.libelle }}
              </a>
            </template>
            <a
              v-else
              class="recherche"
              :href="rechercheEcoute(morceau, preferee).url"
              target="_blank"
              rel="noopener noreferrer"
              :title="`Chercher ${morceau.titre_song} sur ${rechercheEcoute(morceau, preferee).libelle}`"
            >
              Chercher
            </a>
          </td>
          <td class="song-files">
            <ul v-if="fichiers(morceau).length" class="file-list">
              <li v-for="pj in fichiers(morceau)" :key="pj.id_pj" class="file-chip">
                <button
                  type="button"
                  class="file-open"
                  :title="`Télécharger ${pj.nom_fichier} (${tailleLisible(pj.taille)})`"
                  @click="emit('telecharger', morceau, pj)"
                >
                  <span aria-hidden="true">{{ iconeFichier(pj) }}</span>
                  {{ pj.nom_fichier }}
                </button>
                <button
                  type="button"
                  class="file-remove"
                  :aria-label="`Supprimer ${pj.nom_fichier}`"
                  title="Supprimer la pièce jointe"
                  @click="emit('supprimer-fichier', morceau, pj)"
                >
                  ×
                </button>
              </li>
            </ul>
            <label class="file-add" :class="{ busy: envoi === morceau.id_song }">
              <input
                type="file"
                multiple
                class="sr-only"
                :disabled="envoi === morceau.id_song"
                @change="joindre(morceau, $event)"
              />
              {{ envoi === morceau.id_song ? 'Envoi…' : '+ Joindre' }}
            </label>
          </td>
          <td class="song-actions">
            <button type="button" class="btn-edit" @click="emit('modifier', morceau)">
              Modifier
            </button>
            <button type="button" class="btn-delete" @click="emit('retirer', morceau)">
              Supprimer
            </button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import DureeMorceau from '@/components/repertoire/DureeMorceau.vue'
import { computed } from 'vue'
import { masque } from '@/composables/useSuppressionDifferee'
import { useAuthStore } from '@/stores/auth'
import { liensEcoute, rechercheEcoute } from '@/utils/musique'
import { iconeFichier, tailleLisible } from '@/utils/fichiers'

defineProps({
  morceaux: { type: Array, required: true },
  // id du morceau dont on envoie les fichiers, ou false
  envoi: { type: [Number, Boolean], default: false },
})
const auth = useAuthStore()
const preferee = computed(() => auth.user?.plateforme_musique ?? null)
const emit = defineEmits([
  'duree',
  'joindre',
  'telecharger',
  'supprimer-fichier',
  'modifier',
  'retirer',
])

// Sans les fichiers dont la suppression peut encore être annulée.
const fichiers = (morceau) =>
  (morceau.pieces_jointes ?? []).filter((pj) => !masque(`pj-${pj.id_pj}`))

function joindre(morceau, event) {
  const fichiers = [...event.target.files]
  event.target.value = ''
  if (fichiers.length) emit('joindre', morceau, fichiers)
}
</script>

<style scoped>
button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.table-scroll {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

th,
td {
  padding: 12px 8px;
  border-bottom: 1px solid var(--bord-pale);
  font-size: 0.9rem;
}

th {
  color: var(--texte-gris);
  font-size: 0.82rem;
  font-weight: 600;
}

.song-title {
  min-width: 140px;
  color: var(--texte);
  font-weight: 600;
}

.song-title img {
  width: 38px;
  height: 38px;
  margin-right: 8px;
  border-radius: 6px;
  object-fit: cover;
  vertical-align: middle;
}

.song-artist,
.no-link {
  color: var(--texte-gris);
}

td a {
  color: var(--texte);
  text-decoration: underline;
}

.song-links a {
  display: block;
  white-space: nowrap;
}

.song-links a + a {
  font-size: 0.8rem;
  color: var(--texte-doux);
}

.song-links .recherche {
  color: var(--texte-doux);
}

.song-actions {
  text-align: right;
}

.song-files {
  min-width: 150px;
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

.file-add {
  display: inline-block;
  padding: 4px 10px;
  border: 1px dashed var(--bord-fort);
  border-radius: 16px;
  color: var(--texte-doux);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.file-add:hover {
  border-color: var(--bouton);
  color: var(--texte);
}

.file-add.busy {
  cursor: wait;
  opacity: 0.6;
}

.btn-edit,
.btn-delete {
  padding: 7px 12px;
  border: 1px solid var(--bord-fort);
  border-radius: 22px;
  margin: 2px;
  color: var(--texte);
  background: var(--surface);
  font: inherit;
  font-size: 0.82rem;
  cursor: pointer;
}

.btn-delete {
  border-color: var(--rouge);
  color: var(--rouge);
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  clip-path: inset(50%);
}

@media (max-width: 640px) {
  th,
  td {
    padding-inline: 6px;
  }

  .btn-edit,
  .btn-delete {
    padding: 6px 9px;
  }
}
</style>
