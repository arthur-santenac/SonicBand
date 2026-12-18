<!-- Accueil : mes prochaines dates, les réponses à donner et le matériel à apporter,
     tous groupes confondus. -->
<template>
  <section v-if="tableau" class="tableau" aria-label="Tableau de bord">
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>

    <article v-if="tableau.a_repondre.length" class="carte a-repondre">
      <!-- Miller : le nombre d'abord, puis 5 dates au plus. -->
      <h2>
        À répondre
        <span class="compteur">{{ tableau.a_repondre.length }}</span>
      </h2>
      <p class="resume">{{ resumeARepondre }}</p>
      <ul>
        <li v-for="d in limite('a_repondre')" :key="d.code_event">
          <LienDate :date="d" />
          <div class="reponses" role="group" :aria-label="`Réponse pour ${titreEvenement(d)}`">
            <button
              v-for="r in REPONSES"
              :key="r.id"
              type="button"
              :disabled="enCours"
              @click="repondre(d, r.id)"
            >
              {{ r.libelle }}
            </button>
          </div>
        </li>
      </ul>
      <button
        v-if="tableau.a_repondre.length > MAX"
        type="button"
        class="btn-discret btn-petit voir-tout"
        @click="basculer('a_repondre')"
      >
        {{ libelleVoirTout('a_repondre') }}
      </button>
    </article>

    <article class="carte">
      <h2>Prochaines dates</h2>
      <p v-if="tableau.prochaines.length === 0" class="vide">Rien de prévu pour l'instant.</p>
      <ul v-else>
        <li v-for="d in limite('prochaines')" :key="d.code_event">
          <LienDate :date="d" />
          <span v-if="d.ma_reponse" class="ma-reponse" :class="d.ma_reponse">
            {{ libelleReponse(d.ma_reponse) }}
          </span>
        </li>
      </ul>
      <button
        v-if="tableau.prochaines.length > MAX"
        type="button"
        class="btn-discret btn-petit voir-tout"
        @click="basculer('prochaines')"
      >
        {{ libelleVoirTout('prochaines') }}
      </button>
    </article>

    <article v-if="tableau.a_apporter.length" class="carte">
      <h2>À apporter</h2>
      <ul>
        <li v-for="m in limite('a_apporter')" :key="`${m.evenement.code_event}-${m.id_equipement}`">
          <RouterLink class="lien" :to="lienEvenement(m.evenement, m.evenement, 'materiel')">
            <strong>{{ m.nom_equipement }}</strong>
            <span>{{ libelleJours(m.evenement) }} · {{ titreEvenement(m.evenement) }}</span>
          </RouterLink>
          <span v-if="m.charge" class="ma-reponse present">Chargé</span>
        </li>
      </ul>
      <button
        v-if="tableau.a_apporter.length > MAX"
        type="button"
        class="btn-discret btn-petit voir-tout"
        @click="basculer('a_apporter')"
      >
        {{ libelleVoirTout('a_apporter') }}
      </button>
    </article>
  </section>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import LienDate from '@/components/accueil/LienDate.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { evenementsApi } from '@/services/evenements'
import { tableauApi } from '@/services/tableau'
import { useAuthStore } from '@/stores/auth'
import { lienEvenement } from '@/utils/adresses'
import { REPONSES, libelleJours, titreEvenement } from '@/utils/evenements'

const auth = useAuthStore()
const tableau = ref(null)

const { erreur, charger, ignorerEnCours } = useChargement(
  () => tableauApi.lire(auth.token),
  (data) => (tableau.value = data),
)
charger()

// Chaque liste montre 5 éléments au plus, le reste sur demande.
const MAX = 5
const tout = reactive({ a_repondre: false, prochaines: false, a_apporter: false })
const limite = (cle) => (tout[cle] ? tableau.value[cle] : tableau.value[cle].slice(0, MAX))
const basculer = (cle) => (tout[cle] = !tout[cle])
const libelleVoirTout = (cle) =>
  tout[cle] ? 'Voir moins' : `Voir tout (${tableau.value[cle].length})`

const resumeARepondre = computed(() => {
  const n = tableau.value?.a_repondre.length ?? 0
  return n > 1 ? `${n} dates attendent ta réponse.` : 'Une date attend ta réponse.'
})

const libelleReponse = (id) => REPONSES.find((r) => r.id === id)?.libelle ?? ''

const { enCours, lancer } = useAction(erreur)
const repondre = (d, reponse) =>
  lancer(async () => {
    await evenementsApi.repondre(auth.token, d.code_grp, d.code_event, reponse)
    ignorerEnCours()
    const t = tableau.value
    t.a_repondre = t.a_repondre.filter((x) => x.code_event !== d.code_event)
    for (const x of t.prochaines) if (x.code_event === d.code_event) x.ma_reponse = reponse
  })

useTempsReel(() => charger({ silencieux: true }), { occupe: enCours })
</script>

<style scoped>
.tableau {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 24px;
  margin-bottom: 40px;
}

.tableau > :deep(.alerte) {
  grid-column: 1 / -1;
}

.carte {
  padding: 20px 24px;
  border-radius: 20px;
  background: var(--surface);
  box-shadow: 0 1px 4px rgb(0 0 0 / 4%);
}

.a-repondre {
  border: 1px solid var(--bleu-bord);
}

.compteur {
  display: inline-block;
  min-width: 22px;
  margin-left: 6px;
  padding: 1px 7px;
  border-radius: 12px;
  background: var(--bleu-vif);
  color: #ffffff;
  font-size: 0.8rem;
  text-align: center;
  vertical-align: 2px;
}

.resume {
  margin: -6px 0 12px;
  color: var(--texte-doux);
  font-size: 0.88rem;
}

.voir-tout {
  margin-top: 10px;
}

h2 {
  margin: 0 0 12px;
  color: var(--texte-fort);
  font-size: 1.05rem;
}

ul {
  display: grid;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.vide {
  margin: 0;
  color: var(--texte-doux);
  font-size: 0.9rem;
}

.lien {
  display: grid;
  min-width: 0;
  color: var(--texte);
  font-size: 0.9rem;
  text-decoration: none;
}

.lien span {
  color: var(--texte-doux);
  font-size: 0.82rem;
}

.lien:hover strong {
  text-decoration: underline;
}

.reponses {
  display: flex;
  gap: 6px;
}

/* Fitts : 36 px sur ordinateur, 44 px et toute la largeur au téléphone. */
.reponses button {
  min-height: 36px;
  padding: 6px 14px;
  border: 1px solid var(--bord-fort);
  border-radius: 20px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.reponses button:hover:not(:disabled) {
  background: var(--champ);
}

@media (max-width: 768px) {
  .reponses {
    width: 100%;
  }
  .reponses button {
    flex: 1;
    min-height: 44px;
  }
}

.ma-reponse {
  padding: 3px 10px;
  border-radius: 20px;
  background: var(--champ);
  color: var(--texte-doux);
  font-size: 0.75rem;
  font-weight: 600;
  white-space: nowrap;
}

.ma-reponse.present {
  background: var(--vert-pale);
  color: var(--vert);
}
</style>
