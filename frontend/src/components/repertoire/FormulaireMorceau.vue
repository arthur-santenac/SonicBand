<!-- Ajout d'un morceau au répertoire, avec ses pièces jointes, ou modification de `morceau`. -->
<template>
  <aside class="add-card">
    <h3 :id="morceau ? 'titre-modification' : undefined">
      {{ morceau ? 'Modifier le morceau' : 'Ajouter un morceau' }}
    </h3>
    <form class="manual-form" @submit.prevent="envoyer">
      <label :for="`titre-morceau${suffixe}`">Titre</label>
      <div class="titre-ligne">
        <input :id="`titre-morceau${suffixe}`" v-model="titre" maxlength="255" required />
        <button
          type="button"
          class="btn-chercher"
          :disabled="enRecherche || texteRecherche.length < 2"
          title="Chercher sur Apple Music à partir du titre, de l'artiste ou des deux"
          @click="chercher"
        >
          {{ enRecherche ? 'Recherche…' : 'Rechercher' }}
        </button>
      </div>

      <div v-if="semblables.length" class="propositions" role="status">
        <p class="hint">
          {{
            semblables[0].score >= SEUIL_DOUBLON
              ? 'Ce morceau existe déjà dans le groupe : le réutiliser ?'
              : 'Déjà dans le groupe :'
          }}
        </p>
        <ul>
          <li v-for="{ morceau: m } in semblables" :key="m.id_song">
            <span>
              <strong>{{ m.titre_song }}</strong>
              {{ [m.compositeur, `dans ${m.repertoires.join(', ')}`].filter(Boolean).join(' · ') }}
            </span>
            <button type="button" :disabled="envoi" @click="emit('reutiliser', m)">
              Réutiliser
            </button>
          </li>
        </ul>
        <p class="hint">Il garde ses liens, sa durée et ses pièces jointes.</p>
      </div>

      <BaseAlerte v-if="erreurRecherche">{{ erreurRecherche }}</BaseAlerte>
      <ul v-if="resultats" class="resultats" aria-label="Résultats de la recherche">
        <li v-if="resultats.length === 0" class="hint">Aucun morceau trouvé.</li>
        <li v-for="(r, i) in resultats" :key="i">
          <button type="button" @click="choisir(r)">
            <img v-if="r.pochette" :src="r.pochette" alt="" />
            <span>
              <strong>{{ r.titre }}</strong>
              {{
                [r.artiste, r.album, r.duree && formatDuree(r.duree)].filter(Boolean).join(' · ')
              }}
            </span>
          </button>
        </li>
      </ul>
      <label :for="`artiste-morceau${suffixe}`">Artiste</label>
      <input :id="`artiste-morceau${suffixe}`" v-model="artiste" maxlength="255" />
      <label :for="`duree-morceau${suffixe}`">Durée</label>
      <input :id="`duree-morceau${suffixe}`" v-model="duree" maxlength="5" placeholder="3:45" />
      <fieldset class="liens">
        <legend>Liens d'écoute</legend>
        <label :for="`youtube-morceau${suffixe}`">YouTube ou autre site</label>
        <input
          :id="`youtube-morceau${suffixe}`"
          v-model="liens.lien_youtube"
          type="url"
          maxlength="255"
          placeholder="https://youtube.com/…"
        />
        <label :for="`spotify-morceau${suffixe}`">Spotify</label>
        <input
          :id="`spotify-morceau${suffixe}`"
          v-model="liens.lien_spotify"
          type="url"
          maxlength="255"
          placeholder="https://open.spotify.com/track/…"
        />
        <label :for="`apple-morceau${suffixe}`">Apple Music</label>
        <input
          :id="`apple-morceau${suffixe}`"
          v-model="liens.lien_apple"
          type="url"
          maxlength="255"
          placeholder="https://music.apple.com/…"
        />
      </fieldset>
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
import { computed, reactive, ref } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { musiqueApi } from '@/services/musique'
import { useAuthStore } from '@/stores/auth'
import { ERREUR_DUREE, formatDuree, lireDuree } from '@/utils/duree'
import { SEUIL_DOUBLON, morceauxSemblables } from '@/utils/ressemblance'
import { NB_MAX_PJ, TAILLE_MAX_MO, iconeFichier, verifierFichiers } from '@/utils/fichiers'

const props = defineProps({
  // Morceau à modifier ; null pour en ajouter un.
  morceau: { type: Object, default: null },
  erreur: { type: String, default: '' },
  // Morceaux des autres répertoires du groupe, proposés pendant la saisie du titre.
  catalogue: { type: Array, default: () => [] },
  envoi: { type: Boolean, default: false },
})
// `probleme` : message d'erreur à afficher, ou '' pour l'effacer.
const emit = defineEmits(['ajouter', 'reutiliser', 'probleme'])

const suffixe = props.morceau ? '-modif' : ''
const titre = ref(props.morceau?.titre_song ?? '')
const artiste = ref(props.morceau?.compositeur ?? '')
const duree = ref(props.morceau?.duree ? formatDuree(props.morceau.duree) : '')
const CHAMPS_LIENS = ['lien_youtube', 'lien_spotify', 'lien_apple']
const liensDe = (m) => Object.fromEntries(CHAMPS_LIENS.map((c) => [c, m?.[c] ?? '']))
const liens = reactive(liensDe(props.morceau))
const pochette = ref(props.morceau?.url_img ?? null)
const fichiers = ref([])

const semblables = computed(() =>
  props.morceau ? [] : morceauxSemblables(titre.value, props.catalogue),
)

// --- Recherche dans le catalogue d'Apple ------------------------------------------
const auth = useAuthStore()
const resultats = ref(null) // null tant qu'on n'a rien cherché
const { enCours: enRecherche, erreur: erreurRecherche, lancer } = useAction()

// Le titre, l'artiste ou les deux : Apple cherche aussi dans le nom de l'artiste.
const texteRecherche = computed(() =>
  [titre.value, artiste.value]
    .map((t) => t.trim())
    .filter(Boolean)
    .join(' '),
)

const chercher = () =>
  lancer(async () => {
    resultats.value = null
    resultats.value = await musiqueApi.rechercher(auth.token, texteRecherche.value)
  })

function choisir(r) {
  titre.value = r.titre
  artiste.value = r.artiste ?? artiste.value
  if (r.duree) duree.value = formatDuree(r.duree)
  if (r.lien_apple) liens.lien_apple = r.lien_apple
  pochette.value = r.pochette
  resultats.value = null
}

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
    ...Object.fromEntries(CHAMPS_LIENS.map((c) => [c, liens[c].trim() || null])),
    url_img: pochette.value,
    duree: secondes,
  }
  emit('ajouter', morceau, [...fichiers.value])
}

// Appelé par le répertoire une fois le morceau enregistré.
function vider() {
  titre.value = ''
  artiste.value = ''
  duree.value = ''
  Object.assign(liens, liensDe(null))
  pochette.value = null
  resultats.value = null
  erreurRecherche.value = ''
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

.titre-ligne {
  display: flex;
  gap: 8px;
}

.titre-ligne input {
  flex: 1;
  min-width: 0;
}

.btn-chercher,
.propositions button {
  padding: 0 14px;
  border: 1px solid var(--bord-fort);
  border-radius: 12px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.propositions {
  padding: 10px 12px;
  border: 1px solid var(--bleu-bord);
  border-radius: 12px;
  background: var(--bleu-pale);
}

.propositions .hint {
  margin: 0;
  color: var(--texte-doux);
  font-size: 0.8rem;
}

.propositions ul,
.resultats {
  display: grid;
  gap: 6px;
  margin: 6px 0;
  padding: 0;
  list-style: none;
}

.propositions li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.85rem;
}

.propositions button {
  min-height: 32px;
  background: var(--surface);
}

.resultats {
  max-height: 260px;
  overflow-y: auto;
}

.resultats button {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 6px;
  border: 1px solid var(--bord-doux);
  border-radius: 10px;
  background: var(--champ);
  color: var(--texte-doux);
  font: inherit;
  font-size: 0.8rem;
  text-align: left;
  cursor: pointer;
}

.resultats button:hover {
  border-color: var(--bord-fort);
}

.resultats img {
  width: 40px;
  height: 40px;
  border-radius: 6px;
  object-fit: cover;
}

.resultats strong {
  display: block;
  color: var(--texte);
}

.liens {
  display: grid;
  gap: 6px;
  margin: 4px 0 0;
  padding: 0;
  border: 0;
}

.liens legend {
  margin-bottom: 4px;
  padding: 0;
  color: var(--texte);
  font-size: 0.86rem;
  font-weight: 600;
}

.liens label {
  margin-top: 0;
  color: var(--texte-doux);
  font-weight: 400;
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
