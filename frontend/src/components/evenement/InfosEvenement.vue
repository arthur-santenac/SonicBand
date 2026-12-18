<template>
  <div class="ev-grid">
    <div class="ev-col">
      <!-- Admins : horaires, heure d'arrivée, lieu et nom. -->
      <HorairesEvenement
        v-if="estAdmin"
        :code-grp="codeGrp"
        :evenement="evenement"
        @maj="emit('maj', $event)"
      />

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
              : 'Les admins n’ont pas encore ajouté d’infos pour cet évènement.'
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
                <button type="button" class="btn-outline btn-petit" @click="edition = null">
                  Annuler
                </button>
              </div>
            </form>
            <template v-else>
              <div class="info-texte">
                <strong>{{ info.titre }}</strong>
                <p v-if="info.description">{{ info.description }}</p>
              </div>
              <div class="info-actions">
                <button type="button" class="btn-outline btn-petit" @click="modifier(info)">
                  Modifier
                </button>
                <button
                  type="button"
                  class="btn-danger btn-petit"
                  :disabled="envoiInfo"
                  @click="retirer(info)"
                >
                  Supprimer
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
    <ResumeEvenement :evenement="evenement" />
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import HorairesEvenement from '@/components/evenement/HorairesEvenement.vue'
import ResumeEvenement from '@/components/evenement/ResumeEvenement.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useSuppressionDifferee } from '@/composables/useSuppressionDifferee'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { libelleHeure } from '@/utils/evenements'

const props = defineProps({
  codeGrp: { type: String, required: true },
  evenement: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
})
const emit = defineEmits(['maj'])

const auth = useAuthStore()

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
    texte: `Info « ${info.titre} » supprimée.`,
    envoyer: async (options) => {
      maj = await evenementsApi.supprimerInfo(token, codeGrp, codeEvent, info.id_info, options)
    },
    apres: () => props.evenement.code_event === codeEvent && emit('maj', maj),
  })
}
</script>

<style scoped>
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
</style>
