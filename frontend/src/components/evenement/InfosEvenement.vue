<template>
  <div class="ev-grid">
    <div class="ev-col">
      <!-- Admins : horaires, heure d'arrivée, lieu et nom. -->
      <form v-if="estAdmin" class="card" @submit.prevent="enregistrer">
        <h2 class="card-title">Horaires et lieu</h2>
        <p class="card-label">
          Quand l'évènement a lieu, quand les musiciens doivent être là, et où.
        </p>

        <div v-if="!evenement.toute_journee" class="row">
          <label class="field heure">
            <span class="field-label">Début</span>
            <input v-model="form.heure_debut" type="time" step="300" required />
          </label>
          <label class="field heure">
            <span class="field-label">Fin</span>
            <input v-model="form.heure_fin" type="time" step="300" required />
          </label>
        </div>
        <div class="row">
          <label class="field heure">
            <span class="field-label">Heure d'arrivée</span>
            <input v-model="form.heure_arrivee" type="time" step="300" />
          </label>
          <label class="field">
            <span class="field-label">Lieu</span>
            <input v-model="form.lieu" type="text" maxlength="255" placeholder="La Cave" />
          </label>
        </div>
        <label v-if="evenement.type === 'autre'" class="field">
          <span class="field-label">Nom de l'événement</span>
          <input v-model="form.titre" type="text" maxlength="255" required />
        </label>

        <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
        <BaseAlerte v-if="succes" type="succes">{{ succes }}</BaseAlerte>
        <button type="submit" class="btn-dark" :disabled="envoi">
          {{ envoi ? 'Enregistrement…' : 'Enregistrer' }}
        </button>
      </form>

      <section class="card">
        <h2 class="card-title">Infos pratiques</h2>
        <p v-if="estAdmin" class="card-label">
          Tout ce que les musiciens doivent savoir avant de venir. Tous les membres du groupe
          peuvent les voir.
        </p>

        <p v-if="infos.length === 0 && !(evenement.heure_arrivee && !estAdmin)" class="muted vide">
          {{
            estAdmin
              ? 'Aucune info pour l’instant. Ajoute-en une ci-dessous.'
              : 'Les admins n’ont pas encore ajouté d’infos pour cet événement.'
          }}
        </p>

        <dl v-if="!estAdmin && (evenement.heure_arrivee || infos.length)" class="infos">
          <template v-if="evenement.heure_arrivee">
            <dt>Heure d'arrivée</dt>
            <dd>{{ libelleHeure(evenement.heure_arrivee) }}</dd>
          </template>
          <template v-for="info in infos" :key="info.id_info">
            <dt>{{ info.titre }}</dt>
            <dd>{{ info.description || '—' }}</dd>
          </template>
        </dl>

        <ul v-if="estAdmin && infos.length" class="liste-infos">
          <li v-for="info in infos" :key="info.id_info" class="info">
            <form
              v-if="edition && edition.id_info === info.id_info"
              class="info-edition"
              @submit.prevent="enregistrerInfo"
            >
              <input
                v-model="edition.titre"
                type="text"
                maxlength="100"
                required
                aria-label="Titre de l'info"
              />
              <textarea
                v-model="edition.description"
                rows="2"
                maxlength="2000"
                aria-label="Description de l'info"
              />
              <div class="info-actions">
                <button type="submit" class="btn-dark" :disabled="envoiInfo">Enregistrer</button>
                <button type="button" class="btn-light" @click="edition = null">Annuler</button>
              </div>
            </form>
            <template v-else>
              <div class="info-texte">
                <strong>{{ info.titre }}</strong>
                <p v-if="info.description">{{ info.description }}</p>
              </div>
              <div class="info-actions">
                <button type="button" class="btn-light" @click="modifier(info)">Modifier</button>
                <button
                  type="button"
                  class="btn-remove"
                  :disabled="envoiInfo"
                  @click="retirer(info)"
                >
                  Retirer
                </button>
              </div>
            </template>
          </li>
        </ul>

        <form v-if="estAdmin" class="ajout" @submit.prevent="ajouter">
          <h3>Ajouter une info</h3>
          <label class="field">
            <span class="field-label">Titre</span>
            <input
              v-model="nouvelle.titre"
              type="text"
              maxlength="100"
              placeholder="Logement, Repas, Contact sur place…"
              required
            />
          </label>
          <label class="field">
            <span class="field-label">Description</span>
            <textarea
              v-model="nouvelle.description"
              rows="3"
              maxlength="2000"
              placeholder="Hôtel Ibis, 2 chambres, check-in à partir de 15h…"
            />
          </label>
          <BaseAlerte v-if="erreurInfo">{{ erreurInfo }}</BaseAlerte>
          <button type="submit" class="btn-dark" :disabled="envoiInfo || !nouvelle.titre.trim()">
            {{ envoiInfo ? 'Ajout…' : "Ajouter l'info" }}
          </button>
        </form>
      </section>
    </div>

    <!-- Résumé -->
    <aside class="ev-col">
      <section class="card resume">
        <h2 class="card-title">{{ libelleType(evenement.type, evenement.titre) }}</h2>
        <dl class="infos">
          <dt>Date</dt>
          <dd>{{ libelleDateLongue(evenement) }}</dd>
          <dt>Horaires</dt>
          <dd>{{ libelleHoraire(evenement) }}</dd>
          <template v-if="evenement.heure_arrivee">
            <dt>Arrivée</dt>
            <dd>{{ libelleHeure(evenement.heure_arrivee) }}</dd>
          </template>
          <dt>Lieu</dt>
          <dd>{{ evenement.lieu || 'À préciser' }}</dd>
          <dt>Présents</dt>
          <dd>
            {{ evenement.presents.length }}/{{ nbMusiciens(evenement) }}
            <span v-if="evenement.presents.length" class="muted">
              ({{ listeNoms(evenement.presents) }})
            </span>
          </dd>
        </dl>
      </section>
      <section class="card liens">
        <RouterLink :to="{ name: 'event', params: { ...route.params, section: 'setlist' } }">
          <strong>Setlist</strong>
          <span>{{ nbMorceauxTexte(evenement.nb_morceaux) }} ›</span>
        </RouterLink>
        <RouterLink :to="{ name: 'event', params: { ...route.params, section: 'materiel' } }">
          <strong>Matériel</strong>
          <span
            >{{ evenement.nb_equipements }} prévu{{
              evenement.nb_equipements > 1 ? 's' : ''
            }}
            ›</span
          >
        </RouterLink>
      </section>
    </aside>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useSuppressionDifferee } from '@/composables/useSuppressionDifferee'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'
import {
  libelleDateLongue,
  libelleHeure,
  libelleHoraire,
  libelleType,
  listeNoms,
  nbMorceauxTexte,
  nbMusiciens,
} from '@/utils/evenements'

const props = defineProps({
  codeGrp: { type: String, required: true },
  evenement: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
})
const emit = defineEmits(['maj'])

const route = useRoute()
const auth = useAuthStore()
const store = useGroupesStore()

const form = reactive({})
const { enCours: envoi, erreur, lancer } = useAction()
const succes = ref('')

const valeursForm = (ev) => ({
  heure_debut: ev.heure_debut ?? '',
  heure_fin: ev.heure_fin ?? '',
  heure_arrivee: ev.heure_arrivee ?? '',
  lieu: ev.lieu ?? '',
  titre: ev.titre,
})

// Quand l'évènement est rechargé (temps réel), on met à jour les champs, sauf ceux
// que l'admin est en train de modifier : sa saisie n'est pas écrasée.
watch(
  () => props.evenement,
  (ev, ancien) => {
    const avant = ancien ? valeursForm(ancien) : null
    for (const [champ, valeur] of Object.entries(valeursForm(ev))) {
      if (!avant || form[champ] === avant[champ]) form[champ] = valeur
    }
  },
  { immediate: true },
)

function enregistrer() {
  succes.value = ''
  const champs = {
    heure_arrivee: form.heure_arrivee || null,
    lieu: form.lieu,
  }
  if (!props.evenement.toute_journee) {
    champs.heure_debut = form.heure_debut
    champs.heure_fin = form.heure_fin
  }
  if (props.evenement.type === 'autre') champs.titre = form.titre
  lancer(async () => {
    const maj = await evenementsApi.modifier(
      auth.token,
      props.codeGrp,
      props.evenement.code_event,
      champs,
    )
    Object.assign(form, valeursForm(maj))
    emit('maj', maj)
    succes.value = 'Enregistré. Tous les membres du groupe peuvent le voir.'
    store.rafraichirGroupe(props.codeGrp).catch(() => {})
  })
}

// --- Infos libres : titre + description ---------------------------------------------

const { masque, supprimerPlusTard } = useSuppressionDifferee()
const infos = computed(() => props.evenement.infos.filter((i) => !masque(`info-${i.id_info}`)))

const nouvelle = reactive({ titre: '', description: '' })
const edition = ref(null) // { id_info, titre, description } en cours de modification
const { enCours: envoiInfo, erreur: erreurInfo, lancer: lancerInfo } = useAction()

const appelInfo = (appel) => lancerInfo(async () => emit('maj', await appel()))

async function ajouter() {
  const info = { titre: nouvelle.titre, description: nouvelle.description }
  const ok = await appelInfo(() =>
    evenementsApi.ajouterInfo(auth.token, props.codeGrp, props.evenement.code_event, info),
  )
  if (ok) {
    nouvelle.titre = ''
    nouvelle.description = ''
  }
}

function modifier(info) {
  edition.value = { id_info: info.id_info, titre: info.titre, description: info.description ?? '' }
}

async function enregistrerInfo() {
  const { id_info, titre, description } = edition.value
  const ok = await appelInfo(() =>
    evenementsApi.modifierInfo(auth.token, props.codeGrp, props.evenement.code_event, id_info, {
      titre,
      description,
    }),
  )
  if (ok) edition.value = null
}

function retirer(info) {
  const { token } = auth
  const { codeGrp } = props
  const codeEvent = props.evenement.code_event
  let maj
  supprimerPlusTard({
    cle: `info-${info.id_info}`,
    texte: `Info « ${info.titre} » retirée.`,
    envoyer: async (options) => {
      maj = await evenementsApi.supprimerInfo(token, codeGrp, codeEvent, info.id_info, options)
    },
    apres: () => props.evenement.code_event === codeEvent && emit('maj', maj),
  })
}
</script>

<style scoped>
.row {
  display: flex;
  gap: 14px;
}

.row .field:not(.heure) {
  flex: 1;
}

.heure {
  width: 150px;
  flex-shrink: 0;
}

.infos {
  margin: 8px 0 0;
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 10px 18px;
}

.infos dt {
  font-size: 0.85rem;
  color: var(--texte-doux);
}

.infos dd {
  margin: 0;
  font-size: 0.92rem;
  color: var(--texte);
  white-space: pre-line;
}

.vide {
  margin: 4px 0 16px;
}

.liste-infos {
  list-style: none;
  margin: 8px 0 18px;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.info {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  background: var(--fond);
  border-radius: 12px;
  padding: 12px 14px;
}

.info-texte {
  flex: 1;
  min-width: 0;
}

.info-texte strong {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--texte-fort);
}

.info-texte p {
  margin: 4px 0 0;
  font-size: 0.9rem;
  color: var(--texte);
  white-space: pre-line;
  overflow-wrap: anywhere;
}

.info-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.info-edition {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.info-edition input,
.info-edition textarea {
  background: var(--surface) !important;
}

.ajout {
  border-top: 1px solid var(--bord-pale);
  padding-top: 16px;
}

.ajout h3 {
  margin: 0 0 12px;
  font-size: 0.95rem;
  font-weight: 700;
}

.liens {
  display: flex;
  flex-direction: column;
  padding: 8px 22px;
}

.liens a {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  color: var(--texte);
  text-decoration: none;
  font-size: 0.92rem;
}

.liens a + a {
  border-top: 1px solid var(--bord-pale);
}

.liens span {
  color: var(--texte-doux);
}

.liens a:hover strong {
  text-decoration: underline;
}
</style>
