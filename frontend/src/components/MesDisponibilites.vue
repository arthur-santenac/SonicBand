<template>
  <div class="mes-dispos">
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>

    <CalendrierSemaine
      :lundi="lundi"
      :blocs="blocs"
      @update:lundi="emit('update:lundi', $event)"
      @bloc="cliquerBloc"
    >
      <template #actions>
        <button type="button" class="btn-outline" @click="ouvrirListe">Modifier</button>
        <button type="button" class="btn-dark" @click="ouvrirAjout">Ajouter</button>
      </template>
    </CalendrierSemaine>

    <p class="legend">
      <span class="swatch swatch-type"></span> Planning type (chaque semaine)
      <span class="swatch swatch-semaine"></span> Cette semaine seulement
      <span class="swatch swatch-retiree"></span> Retirée cette semaine (clique pour la remettre)
      <span class="swatch swatch-occupe"></span> Pas disponible : tu as dit « Je viens » à un
      événement
    </p>

    <!-- Ajouter / modifier une plage -->
    <FormulaireDispo
      v-if="formulaireOuvert"
      :plage="plageModifiee"
      :libelle="libelle"
      :occupe="occupe"
      :erreur="formErreur"
      @enregistrer="enregistrer"
      @fermer="formulaireOuvert = false"
    />

    <!-- Liste des plages de la semaine -->
    <ListePlages
      v-if="listeOuverte"
      :plages="plages"
      :libelle="libelle"
      :occupe="occupe"
      :erreur="listeErreur"
      @fermer="listeOuverte = false"
      @modifier="ouvrirEdition"
      @remettre="remettre"
      @retirer="retirer"
      @supprimer="supprimer"
    />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import CalendrierSemaine from '@/components/CalendrierSemaine.vue'
import FormulaireDispo from '@/components/dispos/FormulaireDispo.vue'
import ListePlages from '@/components/dispos/ListePlages.vue'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { disponibilitesApi } from '@/services/disponibilites'
import { useAuthStore } from '@/stores/auth'
import { JOURS_LONGS, formatPlage, libelleSemaine, toIso, versMinutes } from '@/utils/semaine'

const props = defineProps({
  lundi: { type: Date, required: true },
})
const emit = defineEmits(['update:lundi'])

const auth = useAuthStore()
const router = useRouter()

const plages = ref([])
// Évènements acceptés (« Je viens ») : créneaux où je ne suis plus disponible.
const occupations = ref([])
const occupe = ref(false)
const formulaireOuvert = ref(false)
const plageModifiee = ref(null) // null : ajout d'une plage
const formErreur = ref('')
const listeOuverte = ref(false)
const listeErreur = ref('')

const semaine = computed(() => toIso(props.lundi))
const libelle = computed(() => libelleSemaine(props.lundi))

function appliquer(data) {
  plages.value = data.plages
  occupations.value = data.occupations ?? []
}

const { erreur, charger, ignorerEnCours } = useChargement(
  () => disponibilitesApi.semaine(auth.token, semaine.value),
  appliquer,
)

watch(semaine, () => charger(), { immediate: true })

// Temps réel : mes dispos changées depuis un autre onglet, ou un évènement accepté.
useTempsReel(() => charger({ silencieux: true }), { occupe })

const blocsOccupes = computed(() =>
  occupations.value.map((o) => ({
    cle: `ev-${o.id_event}-${o.date}`,
    jour: o.jour,
    debut: o.debut,
    fin: o.fin,
    libelle: `Occupé · ${o.titre}`,
    aria: `${JOURS_LONGS[o.jour]} ${formatPlage(o.debut, o.fin)} : pas disponible, ${o.titre} (${o.nom_grp})`,
    classe: 'bloc-occupe',
    occupation: o,
  })),
)

const blocs = computed(() => [
  ...plages.value.map((p) => {
    const debut = versMinutes(p.heure_debut)
    const fin = versMinutes(p.heure_fin, true)
    const libelleBloc = p.retiree ? 'Retirée cette semaine' : formatPlage(debut, fin)
    return {
      cle: `${p.id_dispo}-${p.date}`,
      jour: p.jour,
      debut,
      fin,
      libelle: libelleBloc,
      aria: `${JOURS_LONGS[p.jour]} ${formatPlage(debut, fin)} : ${libelleBloc}`,
      classe: p.retiree ? 'bloc-retiree' : p.recurrente ? 'bloc-type' : 'bloc-semaine',
      plage: p,
    }
  }),
  // Après les plages : les créneaux occupés passent par-dessus.
  ...blocsOccupes.value,
])

function cliquerBloc(bloc) {
  if (bloc.occupation) {
    const o = bloc.occupation
    router.push({
      name: 'event',
      params: { id: o.id_grp, idEvent: o.id_event, section: 'infos' },
    })
    return
  }
  if (bloc.plage.retiree) remettre(bloc.plage)
  else ouvrirEdition(bloc.plage)
}

function ouvrirFormulaire(plage) {
  listeOuverte.value = false
  formErreur.value = ''
  plageModifiee.value = plage
  formulaireOuvert.value = true
}

const ouvrirAjout = () => ouvrirFormulaire(null)
const ouvrirEdition = (plage) => ouvrirFormulaire(plage)

// L'API renvoie la semaine à jour après chaque modification.
async function envoyer(erreurAffichee, appel) {
  erreurAffichee.value = ''
  occupe.value = true
  try {
    const data = await appel()
    ignorerEnCours()
    appliquer(data)
    return true
  } catch (err) {
    erreurAffichee.value = err.message
    return false
  } finally {
    occupe.value = false
  }
}

async function enregistrer({ jours, repeter, horaires }) {
  const plage = plageModifiee.value
  const ok = await envoyer(formErreur, () =>
    plage
      ? disponibilitesApi.modifier(auth.token, plage.id_dispo, {
          semaine: semaine.value,
          jour: jours[0],
          ...horaires,
        })
      : disponibilitesApi.ajouter(auth.token, {
          semaine: semaine.value,
          jours,
          repeter,
          ...horaires,
        }),
  )
  if (ok) formulaireOuvert.value = false
}

function ouvrirListe() {
  listeErreur.value = ''
  listeOuverte.value = true
}

const action = (appel) => envoyer(listeOuverte.value ? listeErreur : erreur, appel)

const supprimer = (p) =>
  action(() => disponibilitesApi.supprimer(auth.token, p.id_dispo, semaine.value))
const retirer = (p) =>
  action(() => disponibilitesApi.retirerCetteSemaine(auth.token, p.id_dispo, semaine.value))
const remettre = (p) =>
  action(() => disponibilitesApi.remettreCetteSemaine(auth.token, p.id_dispo, semaine.value))
</script>

<style scoped>
button {
  font-family: inherit;
}

.btn-outline,
.btn-dark {
  border-radius: 30px;
  padding: 9px 18px;
  font-size: 0.9rem;
  font-weight: 500;
  cursor: pointer;
}

.btn-outline {
  background: white;
  color: #1c1e21;
  border: 1px solid #dcdfe4;
}

.btn-outline:hover {
  background: #f4f5f7;
}

.btn-dark {
  background: #111;
  color: white;
  border: 1px solid #111;
}

.btn-dark:hover {
  background: #000;
}

button:disabled {
  opacity: 0.6;
  cursor: default;
}

/* Blocs du calendrier (couleurs de la maquette) */
.mes-dispos :deep(.bloc-type) {
  background: #b9d0f5;
  color: #10284f;
}

.mes-dispos :deep(.bloc-semaine) {
  background: #2d62c8;
  color: white;
}

.mes-dispos :deep(.bloc-retiree) {
  background: white;
  color: #2d62c8;
  box-shadow: inset 0 0 0 1.5px #2d62c8;
}

.mes-dispos :deep(.bloc-occupe) {
  z-index: 2;
  left: 6px;
  right: 6px;
  background: repeating-linear-gradient(-45deg, #f1d9d6, #f1d9d6 6px, #fbecea 6px, #fbecea 12px);
  color: #8a2620;
  box-shadow: inset 3px 0 0 #c0322b;
  font-weight: 600;
}

.legend {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 8px;
  margin: 12px 4px 0;
  font-size: 0.8rem;
  color: #65676b;
}

.swatch {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 4px;
  margin-left: 8px;
}

.swatch:first-child {
  margin-left: 0;
}

.swatch-type {
  background: #b9d0f5;
}

.swatch-semaine {
  background: #2d62c8;
}

.swatch-occupe {
  background: repeating-linear-gradient(-45deg, #f1d9d6, #f1d9d6 3px, #fbecea 3px, #fbecea 6px);
  box-shadow: inset 2px 0 0 #c0322b;
}

.swatch-retiree {
  background: white;
  box-shadow: inset 0 0 0 1.5px #2d62c8;
}

/* --- Modales --- */
</style>
