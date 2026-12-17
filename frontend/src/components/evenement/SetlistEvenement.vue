<template>
  <div class="ev-grid" :class="{ seul: !estAdmin }">
    <div class="ev-col">
      <!-- Horaires : modifiables par les admins -->
      <section class="card horaires no-print">
        <p v-if="evenement.toute_journee" class="muted">Toute la journée</p>
        <div v-else class="horaires-row">
          <label class="field">
            <span class="field-label">Début {{ complement }}</span>
            <input
              v-if="estAdmin"
              v-model="debut"
              type="time"
              step="300"
              @change="enregistrerHoraires"
            />
            <strong v-else>{{ libelleHeure(evenement.heure_debut) }}</strong>
          </label>
          <label class="field">
            <span class="field-label">Fin {{ complement }}</span>
            <input
              v-if="estAdmin"
              v-model="fin"
              type="time"
              step="300"
              @change="enregistrerHoraires"
            />
            <strong v-else>{{ libelleHeure(evenement.heure_fin) }}</strong>
          </label>
        </div>
        <BaseAlerte v-if="erreurHoraires">{{ erreurHoraires }}</BaseAlerte>
      </section>

      <section class="card">
        <div class="ordre-head">
          <p class="card-label">Ordre {{ complement }}</p>
          <button
            v-if="estAdmin && setlist.length"
            type="button"
            class="lien-vider no-print"
            :disabled="occupe"
            @click="vider"
          >
            Tout retirer
          </button>
        </div>
        <BaseAlerte v-if="erreurAction || erreur">{{ erreurAction || erreur }}</BaseAlerte>
        <p v-if="chargement" class="muted">Chargement…</p>
        <p v-else-if="setlist.length === 0" class="muted">
          Aucun morceau pour le moment.
          <template v-if="estAdmin">Ajoute-les depuis les répertoires, à droite.</template>
        </p>
        <ol v-else class="setlist">
          <li v-for="(m, i) in setlist" :key="m.id_song" class="setlist-item">
            <span class="numero">{{ m.position }}</span>
            <div class="pick-text">
              <strong>{{ m.titre_song }}</strong>
              <span>{{ m.compositeur || m.repertoires.join(', ') }}</span>
            </div>
            <span class="duree">{{ m.duree ? formatDuree(m.duree) : '—' }}</span>
            <template v-if="estAdmin">
              <button
                type="button"
                class="icon-btn no-print"
                :disabled="occupe || i === 0"
                :aria-label="`Monter ${m.titre_song}`"
                title="Monter"
                @click="deplacer(i, -1)"
              >
                ↑
              </button>
              <button
                type="button"
                class="icon-btn no-print"
                :disabled="occupe || i === setlist.length - 1"
                :aria-label="`Descendre ${m.titre_song}`"
                title="Descendre"
                @click="deplacer(i, 1)"
              >
                ↓
              </button>
              <button
                type="button"
                class="btn-remove no-print"
                :disabled="occupe"
                @click="retirer(m)"
              >
                Supprimer
              </button>
            </template>
          </li>
        </ol>
        <DureeSetlist
          v-if="setlist.length"
          :id-grp="idGrp"
          :evenement="evenement"
          :setlist="setlist"
          :est-admin="estAdmin"
          @maj="emit('maj', $event)"
        />
      </section>
    </div>

    <!-- Ajout : admins seulement. D'abord des répertoires entiers, puis des morceaux. -->
    <div v-if="estAdmin" class="ev-col no-print">
      <section class="card">
        <h2 class="card-title">Ajouter un répertoire</h2>
        <p class="card-label">Tous ses morceaux sont ajoutés d'un coup, à la fin de la setlist.</p>
        <p v-if="repertoires.length === 0" class="muted">
          Aucun répertoire. Crée-en un dans l'onglet Répertoires.
        </p>
        <ul v-else class="pick-list">
          <li v-for="r in resumeRepertoires" :key="r.id_rep" class="pick-item">
            <div class="pick-text">
              <strong>{{ r.nom_rep }}</strong>
              <span>
                {{ nbMorceauxTexte(r.total) }}
                <template v-if="r.total && r.restants === 0"> · tous dans la setlist</template>
                <template v-else-if="r.restants < r.total"> · {{ r.restants }} à ajouter </template>
              </span>
            </div>
            <button
              type="button"
              class="btn-dark"
              :disabled="occupe || r.restants === 0"
              @click="ajouterRepertoire(r)"
            >
              Ajouter tout
            </button>
          </li>
        </ul>
      </section>

      <section class="card">
        <h2 class="card-title">Ou un morceau</h2>
        <p class="card-label">Choisis des morceaux un par un.</p>
        <div class="chips" role="group" aria-label="Filtrer par répertoire">
          <button
            type="button"
            class="chip"
            :class="{ selected: filtre === null }"
            :aria-pressed="filtre === null"
            @click="filtre = null"
          >
            Tous
          </button>
          <button
            v-for="r in repertoires"
            :key="r.id_rep"
            type="button"
            class="chip"
            :class="{ selected: filtre === r.id_rep }"
            :aria-pressed="filtre === r.id_rep"
            @click="filtre = r.id_rep"
          >
            {{ r.nom_rep }}
          </button>
        </div>
        <input
          v-model="recherche"
          class="search"
          type="search"
          placeholder="Rechercher un morceau"
          aria-label="Rechercher un morceau"
        />
        <p v-if="catalogueFiltre.length === 0" class="muted">Aucun morceau à ajouter.</p>
        <ul v-else class="pick-list scroll">
          <li v-for="m in catalogueFiltre" :key="m.id_song" class="pick-item">
            <div class="pick-text">
              <strong>{{ m.titre_song }}</strong>
              <span>{{
                [m.compositeur, m.repertoires.join(', ')].filter(Boolean).join(' · ')
              }}</span>
            </div>
            <button type="button" class="btn-light" :disabled="occupe" @click="ajouter(m)">
              Ajouter
            </button>
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import DureeSetlist from '@/components/evenement/DureeSetlist.vue'
import { useAction } from '@/composables/useAction'
import { confirmer } from '@/composables/useConfirmation'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { evenementsApi } from '@/services/evenements'
import { repertoiresApi } from '@/services/repertoires'
import { useAuthStore } from '@/stores/auth'
import { formatDuree } from '@/utils/duree'
import {
  catalogueMorceaux,
  filtrerCatalogue,
  libelleHeure,
  nbMorceauxTexte,
  resumeRepertoires as resumer,
} from '@/utils/evenements'

const props = defineProps({
  idGrp: { type: Number, required: true },
  evenement: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
})
const emit = defineEmits(['maj'])

const auth = useAuthStore()

const setlist = ref([])
const repertoires = ref([])
const { enCours: occupe, erreur: erreurAction, lancer } = useAction()
const filtre = ref(null)
const recherche = ref('')

const complement = computed(
  () =>
    ({ concert: 'du concert', repetition: 'de la répétition' })[props.evenement.type] ??
    "de l'événement",
)

const dansLaSetlist = computed(() => new Set(setlist.value.map((m) => m.id_song)))
const catalogueFiltre = computed(() =>
  filtrerCatalogue(catalogueMorceaux(repertoires.value), {
    idRep: filtre.value,
    recherche: recherche.value,
    exclus: dansLaSetlist.value,
  }),
)

const { chargement, erreur, charger, ignorerEnCours } = useChargement(
  () => evenementsApi.setlist(auth.token, props.idGrp, props.evenement.id_event),
  (data) => (setlist.value = data),
)

// Après chaque changement, l'API renvoie la setlist à jour.
function action(appel) {
  lancer(async () => {
    try {
      const data = await appel()
      ignorerEnCours()
      setlist.value = data
      emit('maj', { ...props.evenement, nb_morceaux: setlist.value.length })
    } catch (err) {
      // 409 : un autre admin a modifié la setlist, on affiche sa version avec le message.
      if (err.status === 409) await charger({ silencieux: true })
      throw err
    }
  })
}

const resumeRepertoires = computed(() => resumer(repertoires.value, dansLaSetlist.value))

function ajouterRepertoire(r) {
  action(() =>
    evenementsApi.ajouterRepertoire(auth.token, props.idGrp, props.evenement.id_event, r.id_rep),
  )
}

async function vider() {
  const accord = await confirmer({
    titre: 'Vider la setlist ?',
    texte: 'Tous ses morceaux seront retirés. Ils restent dans les répertoires.',
    bouton: 'Tout retirer',
  })
  if (!accord) return
  action(() => evenementsApi.viderSetlist(auth.token, props.idGrp, props.evenement.id_event))
}

function ajouter(m) {
  action(() =>
    evenementsApi.ajouterMorceau(auth.token, props.idGrp, props.evenement.id_event, m.id_song),
  )
}

function retirer(m) {
  action(() =>
    evenementsApi.retirerMorceau(auth.token, props.idGrp, props.evenement.id_event, m.id_song),
  )
}

function deplacer(i, sens) {
  const ordre = setlist.value.map((m) => m.id_song)
  ;[ordre[i], ordre[i + sens]] = [ordre[i + sens], ordre[i]]
  action(() =>
    evenementsApi.ordonnerSetlist(auth.token, props.idGrp, props.evenement.id_event, ordre),
  )
}

// --- Horaires ---------------------------------------------------------------------

const debut = ref('')
const fin = ref('')
const erreurHoraires = ref('')

// Horaires changés par quelqu'un d'autre : on les reprend, sauf si l'admin est en
// train de les modifier ici.
watch(
  () => [props.evenement.heure_debut, props.evenement.heure_fin],
  ([d, f], ancien) => {
    if (!ancien || debut.value === ancien[0]) debut.value = d
    if (!ancien || fin.value === ancien[1]) fin.value = f
  },
  { immediate: true },
)

async function enregistrerHoraires() {
  erreurHoraires.value = ''
  if (!debut.value || !fin.value) return
  try {
    const maj = await evenementsApi.modifier(auth.token, props.idGrp, props.evenement.id_event, {
      heure_debut: debut.value,
      heure_fin: fin.value,
    })
    debut.value = maj.heure_debut
    fin.value = maj.heure_fin
    emit('maj', maj)
  } catch (err) {
    erreurHoraires.value = err.message
    debut.value = props.evenement.heure_debut
    fin.value = props.evenement.heure_fin
  }
}

// Le catalogue des répertoires ne sert qu'aux admins (le rôle peut arriver après le
// premier affichage, quand on ouvre la page directement).
async function chargerCatalogue() {
  try {
    repertoires.value = await repertoiresApi.lister(auth.token, props.idGrp)
  } catch (err) {
    erreur.value = err.message
  }
}

onMounted(() => charger())
useTempsReel(
  () => {
    charger({ silencieux: true })
    if (props.estAdmin) chargerCatalogue()
  },
  { idGrp: () => props.idGrp, occupe: () => occupe.value },
)
watch(
  () => props.estAdmin,
  (admin) => admin && chargerCatalogue(),
  { immediate: true },
)
</script>

<style scoped>
.duree {
  color: var(--texte-doux);
  font-size: 0.9rem;
  font-variant-numeric: tabular-nums;
}

.horaires-row {
  display: flex;
  gap: 14px;
}

.horaires-row .field {
  margin-bottom: 0;
  width: 140px;
}

.horaires-row strong {
  font-size: 1rem;
}

.ordre-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}

.lien-vider {
  border: none;
  background: none;
  color: var(--rouge);
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  padding: 0;
}

.lien-vider:hover {
  text-decoration: underline;
}

.scroll {
  max-height: 420px;
  overflow-y: auto;
}

.setlist {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.setlist-item {
  display: flex;
  align-items: center;
  gap: 10px;
  background: var(--fond);
  border-radius: 12px;
  padding: 10px 12px;
}

.numero {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--bouton);
  color: var(--sur-bouton);
  font-size: 0.78rem;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}

@media print {
  .setlist-item {
    background: var(--surface);
    border-bottom: 1px solid var(--bord);
    border-radius: 0;
  }

  .numero {
    background: none;
    color: var(--texte-fort);
    border: 1px solid var(--bouton-survol);
  }
}
</style>
