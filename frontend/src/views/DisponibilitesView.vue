<template>
  <PageGroupe onglet="dispos">
    <template #aide>
      <template v-if="vue === 'groupe'">
        <li>Plus le bleu est foncé, plus il y a de musiciens libres.</li>
        <li>Passe la souris sur une plage pour voir qui est libre.</li>
        <li>
          Les suggestions donnent les créneaux où le plus de musiciens sont libres, dans les quatre
          semaines à venir, pour la durée choisie.
        </li>
        <li>Seuls les admins peuvent fixer une date à partir d'un créneau.</li>
      </template>
      <AideMesDispos v-else />
    </template>
    <main class="main-content">
      <template v-if="groupe">
        <EnTetePage :titre="vue === 'groupe' ? 'Disponibilités du groupe' : 'Disponibilités'">
          <template #actions>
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
          </template>
        </EnTetePage>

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

      <template v-else-if="!store.charge">
        <p v-if="store.erreur" class="empty-state">{{ store.erreur }}</p>
        <SqueletteChargement v-else :lignes="2" :hauteur="240" />
      </template>

      <template v-else>
        <h1 class="titre-page">Groupe introuvable</h1>
        <p class="empty-state">
          Ce groupe n'existe pas ou tu n'en fais pas partie.
          <RouterLink to="/home">Retour à l'accueil</RouterLink>
        </p>
      </template>
    </main>
  </PageGroupe>
</template>

<script setup>
import SqueletteChargement from '@/components/ui/SqueletteChargement.vue'
import { computed, ref, useTemplateRef } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import PageGroupe from '@/components/PageGroupe.vue'
import MesDisponibilites from '@/components/MesDisponibilites.vue'
import DisponibilitesGroupe from '@/components/DisponibilitesGroupe.vue'
import FormulaireEvenement from '@/components/FormulaireEvenement.vue'
import AideMesDispos from '@/components/dispos/AideMesDispos.vue'
import SuggestionsDates from '@/components/dispos/SuggestionsDates.vue'
import EnTetePage from '@/components/ui/EnTetePage.vue'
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
