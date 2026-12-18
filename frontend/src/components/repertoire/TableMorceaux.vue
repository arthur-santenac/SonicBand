<template>
  <!-- Miller : au-delà de 7 morceaux, on filtre au lieu de parcourir toute la liste. -->
  <label v-if="morceaux.length > SEUIL_FILTRE" class="filtre">
    <span class="sr-only">Filtrer les morceaux</span>
    <input v-model="filtre" type="search" placeholder="Filtrer par titre ou artiste…" />
  </label>

  <div class="table-scroll">
    <table>
      <thead>
        <tr>
          <th
            v-for="col in COLONNES_TRIABLES"
            :key="col.cle"
            scope="col"
            :aria-sort="ariaTri(col.cle)"
          >
            <button type="button" class="tri" @click="trier(col.cle)">
              {{ col.libelle }}
              <span aria-hidden="true">{{ flecheTri(col.cle) }}</span>
            </button>
          </th>
          <th scope="col">Écouter</th>
          <th scope="col">Pièces jointes</th>
          <th scope="col"><span class="sr-only">Actions</span></th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="affiches.length === 0">
          <td colspan="6" class="aucun">Aucun morceau ne correspond à « {{ filtre.trim() }} ».</td>
        </tr>
        <tr v-for="morceau in affiches" :key="morceau.id_song">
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
              <PuceFichier
                v-for="pj in fichiers(morceau)"
                :key="pj.id_pj"
                ouvrable
                :nom="pj.nom_fichier"
                :icone="iconeFichier(pj)"
                :titre="`Télécharger ${pj.nom_fichier} (${tailleLisible(pj.taille)})`"
                :libelle-retirer="`Supprimer ${pj.nom_fichier}`"
                titre-retirer="Supprimer la pièce jointe"
                @ouvrir="emit('telecharger', morceau, pj)"
                @retirer="emit('supprimer-fichier', morceau, pj)"
              />
            </ul>
            <span v-if="envoi === morceau.id_song" class="envoi">Envoi…</span>
            <span v-else-if="!fichiers(morceau).length" class="aucun">—</span>
            <input
              :ref="(el) => (entreesFichier[morceau.id_song] = el)"
              type="file"
              multiple
              hidden
              @change="joindre(morceau, $event)"
            />
          </td>
          <td class="song-actions">
            <!-- Hick et Fitts : une seule cible par ligne, la suppression isolée dans le menu. -->
            <MenuActions :libelle="`Actions pour ${morceau.titre_song}`">
              <button type="button" role="menuitem" @click="emit('modifier', morceau)">
                Modifier
              </button>
              <button
                type="button"
                role="menuitem"
                :disabled="envoi === morceau.id_song"
                @click="entreesFichier[morceau.id_song]?.click()"
              >
                Joindre un fichier
              </button>
              <button
                type="button"
                role="menuitem"
                class="danger"
                @click="emit('retirer', morceau)"
              >
                Retirer du répertoire
              </button>
            </MenuActions>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import DureeMorceau from '@/components/repertoire/DureeMorceau.vue'
import PuceFichier from '@/components/repertoire/PuceFichier.vue'
import MenuActions from '@/components/ui/MenuActions.vue'
import { masque } from '@/composables/useSuppressionDifferee'
import { useAuthStore } from '@/stores/auth'
import { normaliser } from '@/utils/evenements'
import { liensEcoute, rechercheEcoute } from '@/utils/musique'
import { iconeFichier, tailleLisible } from '@/utils/fichiers'

const props = defineProps({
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

// Un champ fichier caché par morceau, ouvert depuis le menu.
const entreesFichier = {}

// Sans les fichiers dont la suppression peut encore être annulée.
const fichiers = (morceau) =>
  (morceau.pieces_jointes ?? []).filter((pj) => !masque(`pj-${pj.id_pj}`))

function joindre(morceau, event) {
  const choisis = [...event.target.files]
  event.target.value = ''
  if (choisis.length) emit('joindre', morceau, choisis)
}

// --- Filtre et tri ---------------------------------------------------------------
const SEUIL_FILTRE = 7
const COLONNES_TRIABLES = [
  { cle: 'titre_song', libelle: 'Titre' },
  { cle: 'compositeur', libelle: 'Artiste' },
  { cle: 'duree', libelle: 'Durée' },
]
const filtre = ref('')
// Colonne et sens du tri ; sans colonne, l'ordre du répertoire.
const tri = ref({ cle: null, sens: 1 })

function trier(cle) {
  const { cle: actuelle, sens } = tri.value
  if (actuelle !== cle) tri.value = { cle, sens: 1 }
  else if (sens === 1) tri.value = { cle, sens: -1 }
  else tri.value = { cle: null, sens: 1 }
}

const flecheTri = (cle) => (tri.value.cle !== cle ? '' : tri.value.sens === 1 ? '▲' : '▼')
const ariaTri = (cle) =>
  tri.value.cle !== cle ? undefined : tri.value.sens === 1 ? 'ascending' : 'descending'

function comparer(a, b) {
  const { cle, sens } = tri.value
  const va = a[cle]
  const vb = b[cle]
  // Les valeurs manquantes vont toujours à la fin.
  if (va == null || va === '') return vb == null || vb === '' ? 0 : 1
  if (vb == null || vb === '') return -1
  const ordre = typeof va === 'number' ? va - vb : normaliser(va).localeCompare(normaliser(vb))
  return ordre * sens
}

const affiches = computed(() => {
  const cherche = normaliser(filtre.value.trim())
  let liste = props.morceaux
  if (cherche) {
    liste = liste.filter((m) =>
      normaliser(`${m.titre_song} ${m.compositeur ?? ''}`).includes(cherche),
    )
  }
  return tri.value.cle ? [...liste].sort(comparer) : liste
})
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

.song-artist {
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

.envoi,
.aucun {
  color: var(--texte-pale);
  font-size: 0.85rem;
}

.filtre input {
  box-sizing: border-box;
  width: 100%;
  max-width: 320px;
  min-height: 40px;
  margin-bottom: 8px;
  padding: 8px 14px;
  border: 1px solid var(--bord-doux);
  border-radius: 12px;
  color: var(--texte);
  background: var(--champ);
  font: inherit;
}

/* En-têtes triables : un clic trie, un deuxième inverse, un troisième revient à l'ordre. */
.tri {
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  cursor: pointer;
}

.tri:hover {
  color: var(--texte);
}

.tri span {
  font-size: 0.7rem;
}

@media (max-width: 640px) {
  th,
  td {
    padding-inline: 6px;
  }
}
</style>
