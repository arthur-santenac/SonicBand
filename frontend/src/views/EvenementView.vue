<template>
  <AppLayout>
    <template #header-center>
      <NavigationGroupe :id-grp="route.params.id" active-tab="apercu" @select="allerOnglet" />
    </template>

    <main class="main-content ev-page">
      <RouterLink
        class="back-link no-print"
        :to="{ name: 'group', params: { id: route.params.id } }"
      >
        ‹ Retour à l'aperçu
      </RouterLink>

      <p v-if="erreur" class="load-error no-print" role="alert">{{ erreur }}</p>
      <p v-else-if="!evenement" class="muted">Chargement…</p>

      <template v-if="evenement">
        <header class="ev-header">
          <div>
            <h1>
              <template v-if="section === 'materiel'">Matériel · </template>
              <template v-else-if="section === 'infos'">Infos pratiques · </template>
              {{ titreEvenement(evenement) }}
            </h1>
            <p class="subtitle">{{ sousTitre }}</p>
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
            <button v-if="section === 'setlist'" type="button" class="btn-dark" @click="imprimer">
              Exporter en PDF
            </button>
          </div>
        </header>

        <SetlistEvenement
          v-if="section === 'setlist'"
          :id-grp="idGrp"
          :evenement="evenement"
          :est-admin="estAdmin"
          @maj="evenement = $event"
        />
        <MaterielEvenement
          v-else-if="section === 'materiel'"
          :id-grp="idGrp"
          :evenement="evenement"
          :est-admin="estAdmin"
          @maj="recharger"
        />
        <InfosEvenement
          v-else
          :id-grp="idGrp"
          :evenement="evenement"
          :est-admin="estAdmin"
          @maj="evenement = $event"
        />
      </template>
    </main>
  </AppLayout>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'
import NavigationGroupe from '@/components/NavigationGroupe.vue'
import SetlistEvenement from '@/components/evenement/SetlistEvenement.vue'
import MaterielEvenement from '@/components/evenement/MaterielEvenement.vue'
import InfosEvenement from '@/components/evenement/InfosEvenement.vue'
import { useTempsReel } from '@/composables/useTempsReel'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'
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
]

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const store = useGroupesStore()

const idGrp = computed(() => Number(route.params.id))
const section = computed(() => route.params.section)
const groupe = computed(() => store.groupes.find((g) => g.id_grp === idGrp.value))
const estAdmin = computed(() => groupe.value?.mon_role === 'admin')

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
  const { idEvent } = route.params
  try {
    const data = await evenementsApi.detail(auth.token, idGrp.value, idEvent)
    if (idEvent !== route.params.idEvent) return
    evenement.value = data
    erreur.value = ''
  } catch (err) {
    if (idEvent !== route.params.idEvent) return
    if (err.status === 404) evenement.value = null
    erreur.value = err.message
  }
}

watch(
  () => [route.params.id, route.params.idEvent],
  () => {
    evenement.value = null
    erreur.value = ''
    recharger()
  },
  { immediate: true },
)

// Temps réel : titre, horaires, présences et infos suivent les changements des autres.
useTempsReel(recharger, { idGrp })

function allerOnglet(onglet) {
  router.push({ name: 'group', params: { id: route.params.id }, query: { tab: onglet } })
}

function imprimer() {
  window.print()
}
</script>
