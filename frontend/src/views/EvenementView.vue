<template>
  <PageGroupe onglet="apercu">
    <main class="main-content ev-page">
      <RouterLink
        class="back-link no-print"
        :to="{ name: 'group', params: { groupe: route.params.groupe } }"
      >
        ‹ Retour à l'aperçu
      </RouterLink>

      <BaseAlerte v-if="erreur" class="no-print">{{ erreur }}</BaseAlerte>
      <SqueletteChargement v-else-if="!evenement" class="no-print" :lignes="3" :hauteur="72" />

      <template v-if="evenement">
        <header class="ev-header">
          <div>
            <h1>
              <template v-if="section === 'materiel'">Matériel · </template>
              <template v-else-if="section === 'infos'">Infos pratiques · </template>
              <template v-else-if="section === 'feuille'">Feuille de route · </template>
              {{ titreEvenement(evenement) }}
            </h1>
            <p class="subtitle">{{ sousTitre }}</p>
            <EtatConcert
              v-if="evenement.type === 'concert' && section === 'infos'"
              class="no-print"
              :etat="evenement.etat"
              :modifiable="estAdmin"
              :occupe="enCours"
              @changer="changerEtat"
            />
          </div>
          <div class="ev-header-actions no-print">
            <nav class="toggle" aria-label="Préparer l'événement">
              <RouterLink
                v-for="s in SECTIONS"
                :key="s.id"
                :to="{ name: 'event', params: { ...route.params, section: s.id } }"
                :class="{ active: section === s.id }"
                :aria-current="section === s.id ? 'page' : undefined"
              >
                {{ s.libelle }}
              </RouterLink>
            </nav>
            <button
              v-if="section === 'setlist' || section === 'feuille'"
              type="button"
              class="btn-dark"
              title="Imprimer, ou choisir « Enregistrer au format PDF » dans la fenêtre d'impression"
              @click="imprimer"
            >
              Exporter en PDF
            </button>
          </div>
        </header>

        <BaseAlerte v-if="erreurEtat" class="no-print">{{ erreurEtat }}</BaseAlerte>
        <SetlistEvenement
          v-if="section === 'setlist'"
          :code-grp="codeGrp"
          :evenement="evenement"
          :est-admin="estAdmin"
          @maj="evenement = $event"
        />
        <MaterielEvenement
          v-else-if="section === 'materiel'"
          :code-grp="codeGrp"
          :evenement="evenement"
          :est-admin="estAdmin"
          @maj="recharger"
        />
        <FeuilleDeRoute
          v-else-if="section === 'feuille'"
          :code-grp="codeGrp"
          :evenement="evenement"
        />
        <InfosEvenement
          v-else
          :code-grp="codeGrp"
          :evenement="evenement"
          :est-admin="estAdmin"
          @maj="evenement = $event"
        />
      </template>
    </main>
  </PageGroupe>
</template>

<script setup>
import SqueletteChargement from '@/components/ui/SqueletteChargement.vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import PageGroupe from '@/components/PageGroupe.vue'
import EtatConcert from '@/components/evenement/EtatConcert.vue'
import SetlistEvenement from '@/components/evenement/SetlistEvenement.vue'
import MaterielEvenement from '@/components/evenement/MaterielEvenement.vue'
import InfosEvenement from '@/components/evenement/InfosEvenement.vue'
import FeuilleDeRoute from '@/components/evenement/FeuilleDeRoute.vue'
import { useAction } from '@/composables/useAction'
import { useGroupeCourant } from '@/composables/useGroupeCourant'
import { useTempsReel } from '@/composables/useTempsReel'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { codeDe, segment } from '@/utils/adresses'
import {
  libelleDateLongue,
  libelleHoraire,
  nbMorceauxTexte,
  titreEvenement,
} from '@/utils/evenements'
import '@/assets/evenement.css'

const SECTIONS = [
  { id: 'infos', libelle: 'Infos pratiques' },
  { id: 'setlist', libelle: 'Setlist' },
  { id: 'materiel', libelle: 'Matériel' },
  { id: 'feuille', libelle: 'Feuille de route' },
]

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const { codeGrp, estAdmin } = useGroupeCourant()
const codeEvent = computed(() => codeDe(route.params.evenement))

const section = computed(() => route.params.section)

const evenement = ref(null)
const erreur = ref('')

const sousTitre = computed(() => {
  const ev = evenement.value
  const morceaux = section.value === 'setlist' ? ` · ${nbMorceauxTexte(ev.nb_morceaux)}` : ''
  const materiel =
    section.value === 'materiel'
      ? ` · Choisis le matériel à emporter${ev.type === 'concert' ? ' pour ce concert' : ''}.`
      : ''
  return `${libelleDateLongue(ev)} · ${libelleHoraire(ev)}${morceaux}${materiel}`
})

// Si un rechargement échoue, l'évènement déjà affiché reste à l'écran sous le message
// d'erreur, sauf s'il n'existe plus (404).
async function recharger() {
  const code = codeEvent.value
  try {
    const data = await evenementsApi.detail(auth.token, codeGrp.value, code)
    if (code !== codeEvent.value) return
    evenement.value = data
    erreur.value = ''
  } catch (err) {
    if (code !== codeEvent.value) return
    if (err.status === 404) evenement.value = null
    erreur.value = err.message
  }
}

watch(
  () => [codeGrp.value, codeEvent.value],
  () => {
    evenement.value = null
    erreur.value = ''
    recharger()
  },
  { immediate: true },
)

// Temps réel : titre, horaires, présences et infos suivent les changements des autres.
useTempsReel(recharger, { codeGrp })

// Titre changé : l'adresse prend le nouveau titre, sans recharger la page.
watch(
  () => {
    const ev = evenement.value
    return [ev?.code_event === codeEvent.value && segment(ev.titre, ev.code_event), route.params]
  },
  ([attendu]) => {
    if (!attendu || route.name !== 'event' || route.params.evenement === attendu) return
    router.replace({
      name: 'event',
      params: { ...route.params, evenement: attendu },
      query: route.query,
      hash: route.hash,
    })
  },
)

const { enCours, erreur: erreurEtat, lancer } = useAction()
const changerEtat = (etat) =>
  lancer(async () => {
    const { code_event } = evenement.value
    const maj = await evenementsApi.modifier(auth.token, codeGrp.value, code_event, { etat })
    if (evenement.value?.code_event === code_event) evenement.value = maj
  })

function imprimer() {
  window.print()
}
</script>
