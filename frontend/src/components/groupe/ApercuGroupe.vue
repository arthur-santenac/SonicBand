<!-- Onglet Aperçu : évènements à venir du groupe, réponses et « Fixer une date ». -->
<template>
  <section>
    <div class="section-head">
      <h2 class="section-title">Prochains événements</h2>
      <button
        v-if="estAdmin && !chargement && evenements.length"
        type="button"
        class="btn-dark"
        @click="formulaireOuvert = true"
      >
        + Fixer une date
      </button>
    </div>

    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <SqueletteChargement v-else-if="chargement" :lignes="3" :hauteur="84" />
    <EtatVide
      v-else-if="evenements.length === 0"
      :icone="ICONES.dispos"
      titre="Aucun évènement prévu pour le moment"
      :texte="
        estAdmin
          ? 'Fixe une répétition ou un concert : les membres pourront y répondre.'
          : 'Les admins du groupe fixent les dates ; elles apparaîtront ici.'
      "
    >
      <button v-if="estAdmin" type="button" class="btn-dark" @click="formulaireOuvert = true">
        + Fixer une date
      </button>
    </EtatVide>

    <BaseAlerte v-if="erreurAction">{{ erreurAction }}</BaseAlerte>
    <BaseAlerte v-else-if="message" type="succes">{{ message }}</BaseAlerte>

    <ul v-if="!chargement && evenements.length" class="events-list">
      <CarteEvenement
        v-for="event in evenements"
        :key="event.code_event"
        :groupe="groupe"
        :event="event"
        :est-admin="estAdmin"
        :occupe="enCours === event.code_event"
        @repondre="(reponse, commentaire) => repondre(event, reponse, commentaire)"
        @relancer="relancer(event)"
        @supprimer="demanderSuppression(event)"
      />
    </ul>

    <SupprimerSerie
      v-if="serieASupprimer"
      :event="serieASupprimer"
      @fermer="serieASupprimer = null"
      @supprimer="supprimerSerie"
    />

    <!-- Fixer une date depuis l'aperçu (admins) -->
    <BaseModal v-if="formulaireOuvert" class="fixer-date" @fermer="formulaireOuvert = false">
      <FormulaireEvenement
        :code-grp="groupe.code_grp"
        annulable
        @annuler="formulaireOuvert = false"
        @cree="evenementCree"
      />
    </BaseModal>
  </section>
</template>

<script setup>
import EtatVide from '@/components/ui/EtatVide.vue'
import SqueletteChargement from '@/components/ui/SqueletteChargement.vue'
import { ICONES } from '@/utils/icones'
import { onActivated, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import CarteEvenement from '@/components/groupe/CarteEvenement.vue'
import SupprimerSerie from '@/components/groupe/SupprimerSerie.vue'
import FormulaireEvenement from '@/components/FormulaireEvenement.vue'
import { useAction } from '@/composables/useAction'
import { confirmer } from '@/composables/useConfirmation'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'
import { libelleJours } from '@/utils/evenements'

const props = defineProps({
  groupe: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
})

const auth = useAuthStore()
const store = useGroupesStore()

const evenements = ref([])
const { chargement, erreur, charger } = useChargement(
  () => evenementsApi.aVenir(auth.token, props.groupe.code_grp),
  (data) => (evenements.value = data),
)
const recharger = () => charger({ silencieux: true })

const { enCours, erreur: erreurAction, lancer } = useAction()
const formulaireOuvert = ref(false)

// La page garde cet onglet en mémoire (KeepAlive) : on recharge à chaque retour.
onActivated(recharger)
watch(
  () => props.groupe.code_grp,
  () => {
    evenements.value = []
    charger()
  },
)
// Les évènements à venir et les réponses des autres se mettent à jour seuls.
useTempsReel(recharger, { codeGrp: () => props.groupe.code_grp, occupe: enCours })

function remplacer(maj) {
  const i = evenements.value.findIndex((e) => e.code_event === maj.code_event)
  if (i !== -1) evenements.value[i] = maj
}

function repondre(event, reponse, commentaire) {
  lancer(async () => {
    remplacer(
      await evenementsApi.repondre(
        auth.token,
        props.groupe.code_grp,
        event.code_event,
        reponse,
        commentaire,
      ),
    )
  }, event.code_event)
}

const message = ref('')
function relancer(event) {
  message.value = ''
  lancer(async () => {
    const { nb_relances: nb } = await evenementsApi.relancer(
      auth.token,
      props.groupe.code_grp,
      event.code_event,
    )
    message.value = nb
      ? `Rappel envoyé à ${nb} musicien${nb > 1 ? 's' : ''} pour « ${event.titre} ».`
      : "Ces musiciens ont déjà été relancés aujourd'hui."
  }, event.code_event)
}

const serieASupprimer = ref(null)

async function demanderSuppression(event) {
  if (event.id_serie) {
    serieASupprimer.value = event
    return
  }
  const accord = await confirmer({
    titre: `Supprimer « ${event.titre} » ?`,
    texte: `${libelleJours(event)}. Les réponses, la setlist et les infos seront perdues.`,
  })
  if (accord) supprimer(event)
}

function supprimerSerie(suivants) {
  const event = serieASupprimer.value
  serieASupprimer.value = null
  supprimer(event, suivants)
}

function supprimer(event, suivants = false) {
  lancer(async () => {
    await evenementsApi.supprimer(auth.token, props.groupe.code_grp, event.code_event, suivants)
    evenements.value = evenements.value.filter(
      (e) =>
        e.code_event !== event.code_event &&
        !(suivants && e.id_serie === event.id_serie && e.date_debut >= event.date_debut),
    )
    store.rafraichirGroupe(props.groupe.code_grp).catch(() => {})
  }, event.code_event)
}

function evenementCree() {
  formulaireOuvert.value = false
  recharger()
}
</script>

<style scoped>
button {
  font-family: inherit;
}

.empty-state {
  font-size: 0.95rem;
}

.events-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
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

/* Le formulaire apporte déjà son fond blanc et ses marges. */
.fixer-date :deep(.modale) {
  max-width: 420px;
  max-height: calc(100vh - 32px);
  overflow-y: auto;
  padding: 0;
  background: none;
  border-radius: 20px;
}
</style>
