<template>
  <AppLayout>
    <template #header-center>
      <NavigationGroupe
        :id-grp="route.params.id"
        :active-tab="activeTab"
        @select="activeTab = $event"
      />
    </template>

    <!-- Contenu principal -->
    <main class="main-content" v-if="group">
      <header class="group-header">
        <button
          v-if="estAdmin"
          type="button"
          class="group-bubble bubble-editable"
          :class="group.colorClass"
          :disabled="photo.envoi.value"
          :title="group.photo ? 'Changer la photo du groupe' : 'Ajouter une photo du groupe'"
          :aria-label="group.photo ? 'Changer la photo du groupe' : 'Ajouter une photo du groupe'"
          @click="inputPhoto?.click()"
        >
          <PhotoGroupe :nom="group.name" :url="group.photo" />
          <span v-if="!group.photo" class="bubble-camera" aria-hidden="true">
            <svg
              viewBox="0 0 24 24"
              width="14"
              height="14"
              stroke="currentColor"
              stroke-width="2"
              fill="none"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path
                d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"
              />
              <circle cx="12" cy="13" r="4" />
            </svg>
          </span>
        </button>
        <div v-else class="group-bubble" :class="group.colorClass">
          <PhotoGroupe :nom="group.name" :url="group.photo" />
        </div>
        <input
          v-if="estAdmin"
          ref="inputPhoto"
          type="file"
          accept="image/jpeg,image/png,image/webp,image/gif"
          hidden
          @change="photo.choisir"
        />
        <h1>{{ group.name }}</h1>
      </header>
      <p v-if="photo.erreur.value" class="load-error" role="alert">{{ photo.erreur.value }}</p>

      <!-- Onglet Membres : inviter et retirer des musiciens, quitter ou supprimer le groupe -->
      <section v-if="activeTab === 'membres'" class="members-section">
        <h2 class="section-title">Membres</h2>
        <MembresGroupe :id-grp="group.id" :mon-role="group.role" @admins="nbAdmins = $event" />
        <h2 class="section-title section-gap">Le groupe</h2>
        <ActionsGroupe
          :id-grp="group.id"
          :nom-groupe="group.name"
          :url-photo="group.photo"
          :mon-role="group.role"
          :nb-admins="nbAdmins"
        />
      </section>

      <RepertoireGroupe v-else-if="activeTab === 'repertoires'" :id-grp="group.id" />

      <section v-else-if="activeTab === 'apercu'">
        <div class="section-head">
          <h2 class="section-title">Prochains événements</h2>
          <button v-if="estAdmin" type="button" class="btn-dark" @click="formulaireOuvert = true">
            + Fixer une date
          </button>
        </div>

        <p v-if="erreurEvenements" class="load-error" role="alert">{{ erreurEvenements }}</p>
        <p v-else-if="chargementEvenements" class="empty-state">Chargement…</p>
        <p v-else-if="evenements.length === 0" class="empty-state">
          Aucun événement prévu pour le moment.
          <template v-if="estAdmin">Clique sur « Fixer une date » pour en ajouter un.</template>
        </p>

        <p v-if="erreurAction" class="load-error" role="alert">{{ erreurAction }}</p>

        <ul v-if="!chargementEvenements && evenements.length" class="events-list">
          <li class="event-card" v-for="event in evenements" :key="event.id_event">
            <div class="event-date">
              <strong>{{ libelleJours(event) }}</strong>
              <span>{{ libelleHoraire(event) }}</span>
              <span v-if="event.heure_arrivee" class="arrivee">
                Arrivée {{ libelleHeure(event.heure_arrivee) }}
              </span>
            </div>

            <div class="event-info">
              <span class="event-type" :class="'type-' + event.type" :title="event.titre">
                {{ libelleType(event.type, event.titre) }}
              </span>
              <span class="event-place">{{ event.lieu || 'Lieu à préciser' }}</span>
            </div>

            <nav class="event-links" :aria-label="`Préparer : ${event.titre}`">
              <RouterLink
                v-for="lien in LIENS_EVENEMENT"
                :key="lien.section"
                class="btn-outline"
                :to="{
                  name: 'event',
                  params: { id: group.id, idEvent: event.id_event, section: lien.section },
                }"
              >
                {{ lien.libelle }}
              </RouterLink>
            </nav>

            <div class="event-stats">
              <span
                v-for="c in compteurs(event)"
                :key="c.cle"
                class="stat"
                tabindex="0"
                :aria-label="`${c.musiciens.length} sur ${total(event)} ${c.libelle} : ${listeNoms(c.musiciens)}`"
              >
                <span class="dot" :class="'dot-' + c.cle"></span>
                <strong>{{ c.musiciens.length }}/{{ total(event) }}</strong> {{ c.libelle }}
                <span class="tip" role="tooltip">{{ listeNoms(c.musiciens) }}</span>
              </span>
            </div>

            <div class="event-actions">
              <button
                type="button"
                class="btn-answer"
                :class="{ selected: event.ma_reponse === 'present' }"
                :aria-pressed="event.ma_reponse === 'present'"
                :disabled="enCours === event.id_event"
                @click="repondre(event, 'present')"
              >
                Je viens
              </button>
              <button
                type="button"
                class="btn-answer"
                :class="{ selected: event.ma_reponse === 'absent' }"
                :aria-pressed="event.ma_reponse === 'absent'"
                :disabled="enCours === event.id_event"
                @click="repondre(event, 'absent')"
              >
                Je ne peux pas
              </button>
              <button
                v-if="estAdmin"
                type="button"
                class="btn-delete"
                :aria-label="`Supprimer ${event.titre}`"
                title="Supprimer l'événement"
                @click="supprimer(event)"
              >
                <svg
                  viewBox="0 0 24 24"
                  width="16"
                  height="16"
                  stroke="currentColor"
                  stroke-width="2"
                  fill="none"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="M3 6h18" />
                  <path d="M8 6V4h8v2" />
                  <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
                </svg>
              </button>
            </div>
          </li>
        </ul>

        <!-- Fixer une date depuis l'aperçu (admins) -->
        <div v-if="formulaireOuvert" class="modal-overlay" @click.self="formulaireOuvert = false">
          <div class="modal" role="dialog" aria-modal="true">
            <FormulaireEvenement
              :id-grp="group.id"
              annulable
              @annuler="formulaireOuvert = false"
              @cree="evenementCree"
            />
          </div>
        </div>
      </section>
    </main>

    <main class="main-content" v-else-if="!store.charge">
      <p class="empty-state">{{ store.erreur || 'Chargement…' }}</p>
    </main>

    <!-- Groupe introuvable -->
    <main class="main-content" v-else>
      <h1 class="not-found-title">Groupe introuvable</h1>
      <p class="empty-state">
        Ce groupe n'existe pas ou tu n'en fais pas partie.
        <RouterLink to="/home">Retour à l'accueil</RouterLink>
      </p>
    </main>
  </AppLayout>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'
import NavigationGroupe from '@/components/NavigationGroupe.vue'
import MembresGroupe from '@/components/MembresGroupe.vue'
import ActionsGroupe from '@/components/ActionsGroupe.vue'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import { useEnvoiPhoto } from '@/composables/envoiPhoto'
import RepertoireGroupe from '@/components/RepertoireGroupe.vue'
import FormulaireEvenement from '@/components/FormulaireEvenement.vue'
import { useTempsReel } from '@/composables/useTempsReel'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { couleur, useGroupesStore } from '@/stores/groupes'
import {
  libelleHeure,
  libelleHoraire,
  libelleJours,
  libelleType,
  listeNoms,
} from '@/utils/evenements'

const LIENS_EVENEMENT = [
  { section: 'infos', libelle: 'Infos' },
  { section: 'setlist', libelle: 'Setlist' },
  { section: 'materiel', libelle: 'Matériel' },
]

const route = useRoute()
const store = useGroupesStore()
const auth = useAuthStore()

const group = computed(() => {
  const g = store.groupes.find((x) => x.id_grp === Number(route.params.id))
  if (!g) return null
  return {
    id: g.id_grp,
    name: g.nom_grp,
    photo: g.url_photo,
    colorClass: couleur(g.id_grp),
    membersCount: g.nb_membres,
    role: g.mon_role,
  }
})

const estAdmin = computed(() => group.value?.role === 'admin')

// Photo du groupe : un admin clique sur la pastille pour la changer.
const inputPhoto = ref(null)
const photo = useEnvoiPhoto(() => group.value?.id)
const nbAdmins = ref(null)

const activeTab = ref('apercu')
watch(
  () => [route.params.id, route.query.tab],
  () => {
    const tab = route.query.tab
    activeTab.value = ['apercu', 'repertoires', 'membres'].includes(tab) ? tab : 'apercu'
  },
  { immediate: true },
)

// --- Évènements à venir ------------------------------------------------------

const evenements = ref([])
const chargementEvenements = ref(true)
const erreurEvenements = ref('')
const erreurAction = ref('')
const enCours = ref(null)
const formulaireOuvert = ref(false)

let sequence = 0
async function chargerEvenements() {
  const idGrp = group.value?.id
  if (!idGrp) return
  const n = ++sequence
  erreurEvenements.value = ''
  try {
    const data = await evenementsApi.aVenir(auth.token, idGrp)
    if (n === sequence) evenements.value = data
  } catch (err) {
    if (n === sequence) erreurEvenements.value = err.message
  } finally {
    if (n === sequence) chargementEvenements.value = false
  }
}

watch(
  () => [group.value?.id, activeTab.value],
  ([id, tab], ancien) => {
    if (!id || tab !== 'apercu') return
    if (!ancien || ancien[0] !== id) {
      evenements.value = []
      chargementEvenements.value = true
    }
    chargerEvenements()
  },
  { immediate: true },
)

function total(event) {
  return event.presents.length + event.absents.length + event.sans_reponse.length
}

function compteurs(event) {
  return [
    { cle: 'present', libelle: 'Présents', musiciens: event.presents },
    { cle: 'absent', libelle: 'Absents', musiciens: event.absents },
    { cle: 'none', libelle: 'Sans rép.', musiciens: event.sans_reponse },
  ]
}

function remplacer(maj) {
  const i = evenements.value.findIndex((e) => e.id_event === maj.id_event)
  if (i !== -1) evenements.value[i] = maj
}

// Recliquer sur le même bouton ne retire pas la réponse (manuel §3).
async function repondre(event, reponse) {
  if (event.ma_reponse === reponse) return
  erreurAction.value = ''
  enCours.value = event.id_event
  try {
    remplacer(await evenementsApi.repondre(auth.token, group.value.id, event.id_event, reponse))
  } catch (err) {
    erreurAction.value = err.message
  } finally {
    enCours.value = null
  }
}

async function supprimer(event) {
  if (!window.confirm(`Supprimer « ${event.titre} » (${libelleJours(event)}) ?`)) return
  erreurAction.value = ''
  try {
    await evenementsApi.supprimer(auth.token, group.value.id, event.id_event)
    evenements.value = evenements.value.filter((e) => e.id_event !== event.id_event)
    store.rafraichirGroupe(group.value.id).catch(() => {})
  } catch (err) {
    erreurAction.value = err.message
  }
}

function evenementCree() {
  formulaireOuvert.value = false
  chargerEvenements()
}

// Temps réel : les évènements à venir et les réponses des autres se mettent à jour seuls.
useTempsReel(
  () => {
    if (activeTab.value === 'apercu') chargerEvenements()
  },
  { idGrp: () => group.value?.id, occupe: () => enCours.value !== null },
)
</script>

<style scoped>
button {
  font-family: inherit;
}

.group-tabs {
  display: flex;
  gap: 4px;
  background-color: #e4e6eb;
  border-radius: 30px;
  padding: 5px;
}

.tab {
  display: flex;
  align-items: center;
  gap: 8px;
  border: none;
  background: transparent;
  border-radius: 30px;
  padding: 10px 18px;
  font-size: 0.95rem;
  font-weight: 500;
  color: #65676b;
  white-space: nowrap;
}

.tab:not(:disabled) {
  cursor: pointer;
}

.tab:disabled {
  cursor: default;
}

.tab.active {
  background: white;
  color: #1c1e21;
  font-weight: 600;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.main-content {
  flex: 1;
  min-width: 0;
}

.members-section {
  max-width: 720px;
}

.group-header {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 32px;
}

.group-header h1 {
  font-size: 2.5rem;
  margin: 0;
  font-weight: 700;
  color: #000000;
  letter-spacing: -0.5px;
}

.group-bubble {
  position: relative;
  padding: 0;
  border: none;
  font-family: inherit;
  width: 64px;
  height: 64px;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.6rem;
  font-weight: 700;
  color: #000;
  flex-shrink: 0;
}

.bubble-editable {
  cursor: pointer;
}

.bubble-editable:disabled {
  cursor: progress;
  opacity: 0.6;
}

.bubble-editable:focus-visible {
  outline: 3px solid #1c1e21;
  outline-offset: 3px;
}

.bubble-camera {
  position: absolute;
  right: -6px;
  bottom: -6px;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: #1c1e21;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 0 0 2px white;
  transition: transform 0.15s;
}

.bubble-editable:not(:disabled):hover .bubble-camera {
  transform: scale(1.1);
}

.section-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: #000;
  margin: 0 0 16px 0;
}

.empty-state {
  color: #65676b;
  font-size: 0.95rem;
}

.empty-state a {
  color: #1c1e21;
  font-weight: 600;
}

.not-found-title {
  font-size: 2rem;
  margin: 0 0 8px 0;
  color: #000;
}

.events-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.event-card {
  background: white;
  border-radius: 20px;
  padding: 14px 16px 14px 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.event-date {
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 110px;
  flex-shrink: 0;
}

.event-date strong {
  font-size: 1rem;
  font-weight: 700;
  color: #000;
}

.event-date span {
  font-size: 0.85rem;
  color: #65676b;
}

.event-info {
  min-width: 170px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  margin-right: auto;
}

.event-type {
  font-size: 0.8rem;
  font-weight: 600;
  padding: 3px 10px;
  border-radius: 20px;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.section-head .section-title {
  margin: 0;
}

.section-gap {
  margin-top: 32px;
}

.btn-dark {
  background: #111;
  color: white;
  border: 1px solid #111;
  border-radius: 30px;
  padding: 9px 18px;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-dark:hover {
  background: #000;
}

.load-error {
  background: #fdf0ef;
  color: #c0322b;
  padding: 10px 14px;
  border-radius: 12px;
  margin: 0 0 12px;
  font-size: 0.9rem;
}

.type-repetition {
  background-color: #d6e4fd;
  color: #1c3d7a;
}

.type-autre {
  background-color: #fbe7c6;
  color: #6b4a12;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.arrivee {
  font-size: 0.78rem !important;
  color: #1c3d7a !important;
  font-weight: 500;
}

.type-concert {
  background-color: #ead9f9;
  color: #4b2a6b;
}

.event-place {
  font-size: 0.95rem;
  font-weight: 500;
  color: #1c1e21;
}

.event-links {
  display: flex;
  gap: 8px;
}

.btn-outline {
  text-decoration: none;
  background: white;
  border: 1px solid #1c1e21;
  color: #1c1e21;
  border-radius: 30px;
  padding: 7px 14px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-outline:hover {
  background-color: #f4f5f7;
}

.event-stats {
  display: flex;
  align-items: center;
  gap: 14px;
  background-color: #f4f5f7;
  border-radius: 14px;
  padding: 8px 14px;
  font-size: 0.85rem;
  color: #65676b;
  white-space: nowrap;
}

.stat {
  position: relative;
  display: flex;
  align-items: center;
  gap: 5px;
  cursor: default;
  border-radius: 8px;
}

.stat:focus-visible {
  outline: 2px solid #2f6fe0;
  outline-offset: 2px;
}

/* Infobulle : le nom des musiciens qui ont donné cette réponse */
.tip {
  display: none;
  position: absolute;
  bottom: calc(100% + 8px);
  left: 50%;
  transform: translateX(-50%);
  background: #1c1e21;
  color: white;
  font-size: 0.8rem;
  font-weight: 500;
  padding: 6px 10px;
  border-radius: 8px;
  white-space: nowrap;
  z-index: 10;
  pointer-events: none;
}

.stat:hover .tip,
.stat:focus .tip {
  display: block;
}

.stat strong {
  color: #000;
  font-weight: 700;
  font-size: 0.95rem;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.dot-present {
  background-color: #2f6fe0;
}

.dot-absent {
  background-color: #c0322b;
}

.dot-none {
  background-color: #8a8d93;
}

.event-actions {
  display: flex;
  gap: 8px;
}

.btn-answer {
  background: white;
  border: 1px solid #ccd0d5;
  color: #1c1e21;
  border-radius: 30px;
  padding: 8px 16px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color 0.2s,
    border-color 0.2s;
}

.btn-answer:hover {
  border-color: #1c1e21;
}

.btn-answer:disabled {
  cursor: default;
}

.btn-delete {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid transparent;
  background: transparent;
  color: #8a8d93;
  cursor: pointer;
}

.btn-delete:hover {
  color: #c0322b;
  background: #fdf0ef;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 16px;
}

.modal {
  width: 100%;
  max-width: 420px;
  max-height: calc(100vh - 32px);
  overflow-y: auto;
  border-radius: 20px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
}

.btn-answer.selected {
  background-color: #111;
  border-color: #111;
  color: white;
}

.bg-blue {
  background-color: #aecbfa;
}
.bg-purple {
  background-color: #d7b4f3;
}
.bg-green {
  background-color: #ceead6;
}
.bg-red {
  background-color: #fad2cf;
}

@media (max-width: 1200px) {
  .event-card {
    flex-wrap: wrap;
  }
  .event-links,
  .event-stats {
    order: 1;
  }
  .event-actions {
    order: 2;
    margin-left: auto;
  }
}

@media (max-width: 768px) {
  .group-header h1 {
    font-size: 2rem;
  }
  .event-card {
    padding: 16px;
  }
  .event-stats {
    flex-wrap: wrap;
    white-space: normal;
  }
  .event-actions {
    width: 100%;
    margin-left: 0;
  }
  .btn-answer {
    flex: 1;
  }
}
</style>
