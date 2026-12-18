<template>
  <PageGroupe onglet="dispos">
    <main class="main-content">
      <template v-if="groupe">
        <header class="content-header">
          <div>
            <h1>{{ vue === 'groupe' ? 'Disponibilités du groupe' : 'Disponibilités' }}</h1>
            <p class="subtitle">
              <template v-if="vue === 'groupe'">
                Plus le bleu est foncé, plus il y a de musiciens libres. Passe la souris sur une
                plage pour voir qui est libre.
              </template>
              <template v-else>
                Ajoute tes plages horaires libres pour chaque jour. Elles sont les mêmes dans tous
                tes groupes.
              </template>
            </p>
          </div>
          <div class="toggle" role="tablist" aria-label="Affichage">
            <button
              type="button"
              role="tab"
              :aria-selected="vue === 'moi'"
              :class="{ active: vue === 'moi' }"
              @click="choisirVue('moi')"
            >
              Mes dispos
            </button>
            <button
              type="button"
              role="tab"
              :aria-selected="vue === 'groupe'"
              :class="{ active: vue === 'groupe' }"
              @click="choisirVue('groupe')"
            >
              Le groupe
            </button>
          </div>
        </header>

        <MesDisponibilites v-if="vue === 'moi'" v-model:lundi="lundi" />
        <div v-else class="groupe-layout" :class="{ 'avec-panneau': estAdmin }">
          <div>
            <DisponibilitesGroupe v-model:lundi="lundi" :code-grp="groupe.code_grp" />
            <SuggestionsDates
              ref="suggestions"
              :code-grp="groupe.code_grp"
              :est-admin="estAdmin"
              @choisir="choisirCreneau"
            />
          </div>
          <!-- Fixer une date : réservé aux admins (manuel §4) -->
          <aside v-if="estAdmin" ref="panneau" class="panneau">
            <FormulaireEvenement
              :code-grp="groupe.code_grp"
              :creneau="creneau"
              @cree="suggestions?.recharger()"
            />
            <RouterLink class="lien-apercu" :to="lienGroupe(groupe)">
              Voir les événements dans l'aperçu ›
            </RouterLink>
          </aside>
        </div>
      </template>

      <p v-else-if="!store.charge" class="empty-state">{{ store.erreur || 'Chargement…' }}</p>

      <template v-else>
        <h1>Groupe introuvable</h1>
        <p class="empty-state">
          Ce groupe n'existe pas ou tu n'en fais pas partie.
          <RouterLink to="/home">Retour à l'accueil</RouterLink>
        </p>
      </template>
    </main>
  </PageGroupe>
</template>

<script setup>
import { computed, ref, useTemplateRef } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import PageGroupe from '@/components/PageGroupe.vue'
import MesDisponibilites from '@/components/MesDisponibilites.vue'
import DisponibilitesGroupe from '@/components/DisponibilitesGroupe.vue'
import FormulaireEvenement from '@/components/FormulaireEvenement.vue'
import SuggestionsDates from '@/components/dispos/SuggestionsDates.vue'
import { useGroupeCourant } from '@/composables/useGroupeCourant'
import { useGroupesStore } from '@/stores/groupes'
import { lienGroupe } from '@/utils/adresses'
import { lundiDe, parseIso } from '@/utils/semaine'

const route = useRoute()
const router = useRouter()
const store = useGroupesStore()
const { groupe, estAdmin } = useGroupeCourant()

// Semaine affichée, partagée entre « Mes dispos » et « Le groupe ».
const lundi = ref(lundiDe())

const creneau = ref(null)
const panneau = useTemplateRef('panneau')
const suggestions = useTemplateRef('suggestions')

// Remplit le formulaire et montre la semaine de la date choisie.
function choisirCreneau(suggestion) {
  creneau.value = { ...suggestion }
  lundi.value = lundiDe(parseIso(suggestion.date))
  panneau.value?.scrollIntoView?.({ behavior: 'smooth', block: 'nearest' })
}

const vue = computed(() => (route.query.vue === 'groupe' ? 'groupe' : 'moi'))

function choisirVue(v) {
  router.replace({ query: { ...route.query, vue: v === 'groupe' ? 'groupe' : undefined } })
}
</script>

<style scoped>
button {
  font-family: inherit;
}

.main-content {
  flex: 1;
  min-width: 0;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

h1 {
  font-size: 2rem;
  margin: 0;
  font-weight: 700;
  color: var(--texte-fort);
  letter-spacing: -0.5px;
}

.subtitle {
  margin: 4px 0 0;
  color: var(--texte-doux);
  font-size: 0.95rem;
  max-width: 640px;
}

.toggle {
  display: flex;
  gap: 4px;
  background: var(--fond-gris);
  border-radius: 30px;
  padding: 5px;
}

.toggle button {
  border: none;
  background: transparent;
  border-radius: 30px;
  padding: 9px 16px;
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--texte-doux);
  cursor: pointer;
}

.toggle button.active {
  background: var(--surface);
  color: var(--texte);
  font-weight: 600;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.empty-state {
  color: var(--texte-doux);
}

.groupe-layout.avec-panneau {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 20px;
  align-items: start;
}

.panneau {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.lien-apercu {
  align-self: center;
  color: var(--texte);
  font-size: 0.85rem;
  font-weight: 600;
  text-decoration: none;
}

.lien-apercu:hover {
  text-decoration: underline;
}

@media (max-width: 1100px) {
  .groupe-layout.avec-panneau {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
