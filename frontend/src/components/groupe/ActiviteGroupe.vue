<!-- Onglet Activité : qui a fait quoi dans le groupe, du plus récent au plus ancien. -->
<template>
  <section class="activite">
    <h2 class="titre-activite">Activité</h2>

    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <SqueletteChargement v-if="chargement" :lignes="5" :hauteur="36" />
    <EtatVide
      v-else-if="activites.length === 0"
      :icone="ICONES.activite"
      titre="Rien pour le moment"
      texte="Les ajouts et modifications faits dans le groupe apparaîtront ici."
    />

    <div v-for="j in jours" :key="j.jour" class="jour">
      <h3>{{ j.jour }}</h3>
      <ul>
        <li v-for="a in j.activites" :key="a.id_activite">
          <time :datetime="a.date">{{ libelleHeureActivite(a.date) }}</time>
          <span>{{ phraseActivite(a) }}</span>
        </li>
      </ul>
    </div>

    <button v-if="encore" type="button" class="plus" :disabled="suite" @click="chargerSuite">
      {{ suite ? 'Chargement…' : 'Voir plus' }}
    </button>
  </section>
</template>

<script setup>
import EtatVide from '@/components/ui/EtatVide.vue'
import SqueletteChargement from '@/components/ui/SqueletteChargement.vue'
import { ICONES } from '@/utils/icones'
import { computed, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { activiteApi } from '@/services/activite'
import { useAuthStore } from '@/stores/auth'
import { libelleHeureActivite, parJour, phraseActivite } from '@/utils/activite'

const TAILLE_PAGE = 30

const props = defineProps({ codeGrp: { type: String, required: true } })

const auth = useAuthStore()
const activites = ref([])
const encore = ref(false)
const jours = computed(() => parJour(activites.value))

// Un rechargement (temps réel) relit autant de lignes qu'il y en a d'affichées.
const { chargement, erreur, charger } = useChargement(
  async () => {
    const pages = Math.max(1, Math.ceil(activites.value.length / TAILLE_PAGE))
    const lignes = []
    for (let i = 0; i < pages; i++) {
      const page = await activiteApi.lister(auth.token, props.codeGrp, i * TAILLE_PAGE)
      lignes.push(...page)
      if (page.length < TAILLE_PAGE) break
    }
    return lignes
  },
  (lignes) => {
    activites.value = lignes
    encore.value = lignes.length > 0 && lignes.length % TAILLE_PAGE === 0
  },
)

const { enCours: suite, lancer } = useAction(erreur)
const chargerSuite = () =>
  lancer(async () => {
    const page = await activiteApi.lister(auth.token, props.codeGrp, activites.value.length)
    const connus = new Set(activites.value.map((a) => a.id_activite))
    activites.value.push(...page.filter((a) => !connus.has(a.id_activite)))
    encore.value = page.length === TAILLE_PAGE
  })

watch(
  () => props.codeGrp,
  () => {
    activites.value = []
    charger()
  },
  { immediate: true },
)
useTempsReel(() => charger({ silencieux: true }), { codeGrp: () => props.codeGrp, occupe: suite })
</script>

<style scoped>
.activite {
  max-width: 760px;
}

.titre-activite {
  margin: 0 0 16px;
  font-size: 1.2rem;
  color: var(--texte-fort);
}

.jour {
  margin-bottom: 20px;
  padding: 16px 20px;
  border-radius: 20px;
  background: var(--surface);
  box-shadow: 0 1px 4px rgb(0 0 0 / 4%);
}

h3 {
  margin: 0 0 10px;
  color: var(--texte-doux);
  font-size: 0.85rem;
  font-weight: 600;
}

ul {
  display: grid;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  display: flex;
  gap: 14px;
  color: var(--texte);
  font-size: 0.92rem;
  line-height: 1.4;
}

time {
  flex-shrink: 0;
  width: 44px;
  color: var(--texte-pale);
  font-variant-numeric: tabular-nums;
}

span {
  overflow-wrap: anywhere;
}

.plus {
  padding: 9px 18px;
  border: 1px solid var(--bord-fort);
  border-radius: 30px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}
</style>
