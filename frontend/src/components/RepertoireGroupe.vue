<template>
  <section class="repertoire-page">
    <header class="page-heading">
      <div>
        <h2>Répertoire</h2>
        <p>Les morceaux du groupe, visibles de ses seuls membres.</p>
      </div>
    </header>

    <BaseAlerte v-if="erreur || erreurChargement">{{ erreur || erreurChargement }}</BaseAlerte>
    <BaseAlerte v-if="message" type="succes">{{ message }}</BaseAlerte>

    <BarreRepertoires
      v-model:id-repertoire="idRepertoire"
      v-model:nouveau-nom="nouveauNom"
      :choix="choixRepertoires"
      :chargement="chargement"
      :envoi="envoiRepertoire"
      @creer="creerRepertoire"
    />

    <SqueletteChargement v-if="chargement" :lignes="4" :hauteur="48" />
    <section
      v-else-if="repertoireActif"
      class="songs-card"
      :aria-label="`Morceaux de ${repertoireActif.nom_rep}`"
    >
      <div class="songs-head">
        <EnTeteRepertoire
          v-model:nom-modifie="nomModifie"
          :nom="repertoireActif.nom_rep"
          :nb-morceaux="visibles(repertoireActif).length"
          :en-cours="repertoireEnCours"
          @renommer="renommer"
          @supprimer="supprimerRepertoire"
        />
        <button
          v-if="visibles(repertoireActif).length"
          type="button"
          class="btn-dark"
          @click="ouvrirAjout"
        >
          + Ajouter un morceau
        </button>
      </div>

      <EtatVide
        v-if="visibles(repertoireActif).length === 0"
        :icone="ICONES.repertoires"
        titre="Aucun morceau pour le moment"
        texte="Ajoute le premier : un titre suffit, la recherche complète l'artiste et la durée."
      >
        <button type="button" class="btn-dark" @click="ouvrirAjout">+ Ajouter un morceau</button>
      </EtatVide>
      <TableMorceaux
        v-else
        :morceaux="visibles(repertoireActif)"
        :envoi="morceauEnEnvoi"
        @duree="changerDuree"
        @joindre="ajouterAuMorceau"
        @telecharger="telecharger"
        @supprimer-fichier="supprimerPieceJointe"
        @modifier="ouvrirModification"
        @retirer="retirerMorceau"
      />
    </section>
    <EtatVide
      v-else
      :icone="ICONES.repertoires"
      titre="Aucun répertoire"
      texte="Crée un répertoire (par style, par projet…) pour commencer à ajouter des morceaux."
    />

    <!-- Hick : le formulaire n'apparaît que quand on décide d'ajouter. -->
    <BaseModal
      v-if="ajoutOuvert"
      class="modifier-morceau"
      id-titre="titre-ajout"
      @fermer="ajoutOuvert = false"
    >
      <FormulaireMorceau
        :envoi="envoiManuel"
        :erreur="erreur"
        :catalogue="autresMorceaux"
        @ajouter="ajouterMorceau"
        @reutiliser="reutiliserMorceau"
        @probleme="erreur = $event"
      />
      <button type="button" class="btn-outline fermer" @click="ajoutOuvert = false">Annuler</button>
    </BaseModal>

    <BaseModal
      v-if="morceauModifie"
      class="modifier-morceau"
      id-titre="titre-modification"
      @fermer="morceauModifie = null"
    >
      <FormulaireMorceau
        :morceau="morceauModifie"
        :envoi="modificationEnCours"
        :erreur="erreur"
        @ajouter="enregistrerMorceau"
        @probleme="erreur = $event"
      />
      <button type="button" class="btn-outline fermer" @click="morceauModifie = null">
        Annuler
      </button>
    </BaseModal>
  </section>
</template>

<script setup>
import SqueletteChargement from '@/components/ui/SqueletteChargement.vue'
import { computed, ref, watch } from 'vue'
import BarreRepertoires from '@/components/repertoire/BarreRepertoires.vue'
import EnTeteRepertoire from '@/components/repertoire/EnTeteRepertoire.vue'
import FormulaireMorceau from '@/components/repertoire/FormulaireMorceau.vue'
import TableMorceaux from '@/components/repertoire/TableMorceaux.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import EtatVide from '@/components/ui/EtatVide.vue'
import { useAction } from '@/composables/useAction'
import { confirmer } from '@/composables/useConfirmation'
import { useChargement } from '@/composables/useChargement'
import { useSuppressionDifferee, validerSuppression } from '@/composables/useSuppressionDifferee'
import { useTempsReel } from '@/composables/useTempsReel'
import { repertoiresApi } from '@/services/repertoires'
import { useAuthStore } from '@/stores/auth'
import { catalogueMorceaux } from '@/utils/evenements'
import { ICONES } from '@/utils/icones'
import { enregistrerFichier, verifierFichiers } from '@/utils/fichiers'

const props = defineProps({
  codeGrp: {
    type: String,
    required: true,
  },
})

const auth = useAuthStore()
const repertoires = ref([])
const idRepertoire = ref(null)
const erreur = ref('') // dernière action
const message = ref('')
// Un verrou par type d'envoi (ils peuvent se chevaucher), mais un seul message d'erreur.
const { enCours: envoiRepertoire, lancer: lancerCreation } = useAction(erreur)
const { enCours: envoiManuel, lancer: lancerAjout } = useAction(erreur)
const { enCours: morceauEnEnvoi, lancer: lancerEnvoi } = useAction(erreur)
const { enCours: modificationEnCours, lancer: lancerModification } = useAction(erreur)
const { enCours: repertoireEnCours, lancer: lancerRepertoire } = useAction(erreur)
const nouveauNom = ref('')
const ajoutOuvert = ref(false)

function ouvrirAjout() {
  erreur.value = ''
  ajoutOuvert.value = true
}

const { masque, supprimerPlusTard } = useSuppressionDifferee()

// Morceaux d'un répertoire, sans ceux dont la suppression peut encore être annulée.
const visibles = (rep) => rep.morceaux.filter((m) => !masque(`morceau-${rep.id_rep}-${m.id_song}`))

// Choix du sélecteur : nom et nombre de morceaux de chaque répertoire.
const choixRepertoires = computed(() =>
  repertoires.value.map((rep) => ({
    id: rep.id_rep,
    libelle: `${rep.nom_rep} (${visibles(rep).length})`,
  })),
)

const repertoireActif = computed(
  () => repertoires.value.find((repertoire) => repertoire.id_rep === idRepertoire.value) ?? null,
)

// Morceaux des autres répertoires, que l'on peut réutiliser dans celui-ci.
const autresMorceaux = computed(() => {
  const actif = repertoireActif.value
  if (!actif) return []
  const deja = new Set(visibles(actif).map((m) => m.id_song))
  return catalogueMorceaux(repertoires.value.filter((r) => r.id_rep !== actif.id_rep)).filter(
    (m) => !deja.has(m.id_song),
  )
})

const {
  chargement,
  erreur: erreurChargement,
  charger,
  ignorerEnCours,
} = useChargement(
  () => repertoiresApi.lister(auth.token, props.codeGrp),
  (data) => {
    repertoires.value = data
    if (!repertoireActif.value) idRepertoire.value = data[0]?.id_rep ?? null
  },
)

watch(idRepertoire, () => (nomModifie.value = null))

watch(
  () => props.codeGrp,
  () => {
    erreur.value = ''
    message.value = ''
    charger()
  },
  { immediate: true },
)

useTempsReel(() => charger({ silencieux: true }), {
  codeGrp: () => props.codeGrp,
  occupe: () =>
    envoiRepertoire.value ||
    envoiManuel.value ||
    morceauEnEnvoi.value ||
    modificationEnCours.value ||
    repertoireEnCours.value,
})

function creerRepertoire() {
  if (!nouveauNom.value.trim()) return
  message.value = ''
  lancerCreation(async () => {
    const repertoire = await repertoiresApi.creer(
      auth.token,
      props.codeGrp,
      nouveauNom.value.trim(),
    )
    repertoires.value.push(repertoire)
    idRepertoire.value = repertoire.id_rep
    nouveauNom.value = ''
    message.value = 'Répertoire créé.'
  })
}

async function envoyerPiecesJointes(morceau, fichiers) {
  const ajoutees = await repertoiresApi.ajouterPiecesJointes(
    auth.token,
    props.codeGrp,
    repertoireActif.value.id_rep,
    morceau.id_song,
    fichiers,
  )
  morceau.pieces_jointes = [...(morceau.pieces_jointes ?? []), ...ajoutees]
}

async function ajouterAuMorceau(morceau, fichiers) {
  message.value = ''
  await validerSuppression() // le serveur compte encore le fichier en attente
  erreur.value = verifierFichiers(fichiers, morceau.pieces_jointes?.length ?? 0)
  if (erreur.value) return
  lancerEnvoi(async () => {
    await envoyerPiecesJointes(morceau, fichiers)
    message.value =
      fichiers.length > 1
        ? `${fichiers.length} fichiers joints à ${morceau.titre_song}.`
        : `${fichiers[0].name} joint à ${morceau.titre_song}.`
  }, morceau.id_song)
}

async function telecharger(morceau, pj) {
  erreur.value = ''
  try {
    const blob = await repertoiresApi.telechargerPieceJointe(
      auth.token,
      props.codeGrp,
      repertoireActif.value.id_rep,
      morceau.id_song,
      pj.id_pj,
    )
    enregistrerFichier(blob, pj.nom_fichier)
  } catch (err) {
    erreur.value = err.message
  }
}

function supprimerPieceJointe(morceau, pj) {
  const { token } = auth
  const { codeGrp } = props
  const idRep = repertoireActif.value.id_rep
  message.value = ''
  supprimerPlusTard({
    cle: `pj-${pj.id_pj}`,
    texte: `${pj.nom_fichier} supprimé.`,
    envoyer: (options) =>
      repertoiresApi.supprimerPieceJointe(
        token,
        codeGrp,
        idRep,
        morceau.id_song,
        pj.id_pj,
        options,
      ),
    apres: () => {
      ignorerEnCours()
      for (const m of repertoires.value.flatMap((r) => r.morceaux)) {
        if (m.id_song === morceau.id_song)
          m.pieces_jointes = m.pieces_jointes.filter((x) => x.id_pj !== pj.id_pj)
      }
    },
  })
}

function reutiliserMorceau(existant) {
  message.value = ''
  const rep = repertoireActif.value
  lancerAjout(async () => {
    await validerSuppression() // il était peut-être en train d'être retiré d'ici
    const morceau = await repertoiresApi.reutiliserMorceau(
      auth.token,
      props.codeGrp,
      rep.id_rep,
      existant.id_song,
    )
    ignorerEnCours()
    rep.morceaux.push(morceau)
    ajoutOuvert.value = false
    message.value = `${morceau.titre_song} ajouté au répertoire, comme dans ${existant.repertoires.join(', ')}.`
  })
}

function ajouterMorceau(nouveau, fichiers) {
  message.value = ''
  const titre = nouveau.titre_song
  lancerAjout(async () => {
    const { id_rep: idRep, morceaux } = repertoireActif.value
    morceaux.push(await repertoiresApi.ajouterMorceau(auth.token, props.codeGrp, idRep, nouveau))
    ajoutOuvert.value = false
    if (fichiers.length > 0) {
      try {
        await envoyerPiecesJointes(morceaux.at(-1), fichiers)
      } catch (err) {
        erreur.value = `${titre} a été ajouté, mais pas ses pièces jointes : ${err.message}`
        return
      }
    }
    const s = fichiers.length > 1 ? 's' : ''
    message.value = fichiers.length
      ? `${titre} ajouté au répertoire avec ${fichiers.length} pièce${s} jointe${s}.`
      : `${titre} ajouté au répertoire.`
  })
}

function appliquerModification(morceau, champs) {
  message.value = ''
  const { id_rep: idRep } = repertoireActif.value
  return lancerModification(async () => {
    const maj = await repertoiresApi.modifierMorceau(
      auth.token,
      props.codeGrp,
      idRep,
      morceau.id_song,
      champs,
    )
    ignorerEnCours()
    // Un morceau peut être dans plusieurs répertoires, à une position différente.
    for (const m of repertoires.value.flatMap((r) => r.morceaux)) {
      if (m.id_song === maj.id_song) Object.assign(m, maj, { position: m.position })
    }
  })
}

const changerDuree = (morceau, duree) => appliquerModification(morceau, { duree })

const morceauModifie = ref(null)

function ouvrirModification(morceau) {
  erreur.value = ''
  morceauModifie.value = morceau
}

async function enregistrerMorceau(champs) {
  if (await appliquerModification(morceauModifie.value, champs)) morceauModifie.value = null
}

const nomModifie = ref(null) // nouveau nom en cours de saisie, ou null

function renommer() {
  message.value = ''
  const rep = repertoireActif.value
  lancerRepertoire(async () => {
    const maj = await repertoiresApi.renommer(
      auth.token,
      props.codeGrp,
      rep.id_rep,
      nomModifie.value.trim(),
    )
    rep.nom_rep = maj.nom_rep
    nomModifie.value = null
  })
}

async function supprimerRepertoire() {
  const rep = repertoireActif.value
  const accord = await confirmer({
    titre: `Supprimer le répertoire « ${rep.nom_rep} » ?`,
    texte:
      'Ses morceaux et leurs pièces jointes seront supprimés, et retirés des setlists, sauf ' +
      "ceux qui sont aussi dans un autre répertoire. C'est définitif.",
  })
  if (!accord) return
  message.value = ''
  lancerRepertoire(async () => {
    await validerSuppression()
    await repertoiresApi.supprimer(auth.token, props.codeGrp, rep.id_rep)
    ignorerEnCours()
    repertoires.value = repertoires.value.filter((r) => r.id_rep !== rep.id_rep)
    idRepertoire.value = repertoires.value[0]?.id_rep ?? null
    message.value = `Répertoire « ${rep.nom_rep} » supprimé.`
  })
}

function retirerMorceau(morceau) {
  const { token } = auth
  const { codeGrp } = props
  const idRep = repertoireActif.value.id_rep
  message.value = ''
  supprimerPlusTard({
    cle: `morceau-${idRep}-${morceau.id_song}`,
    texte: `${morceau.titre_song} retiré du répertoire.`,
    envoyer: (options) =>
      repertoiresApi.retirerMorceau(token, codeGrp, idRep, morceau.id_song, options),
    apres: () => {
      ignorerEnCours()
      const rep = repertoires.value.find((r) => r.id_rep === idRep)
      if (rep) rep.morceaux = rep.morceaux.filter((m) => m.id_song !== morceau.id_song)
    },
  })
}
</script>

<style scoped>
.repertoire-page {
  min-width: 0;
}

.page-heading {
  margin-bottom: 24px;
}

.page-heading h2 {
  margin: 0 0 8px;
  color: var(--texte);
  font-size: 1.8rem;
}

.page-heading p,
.empty-state {
  margin: 0;
  color: var(--texte-gris);
}

.alerte {
  padding: 12px 16px;
  margin-bottom: 16px;
  font-size: inherit;
}

.alerte-erreur {
  color: var(--rouge-fonce);
}

.songs-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.songs-card {
  min-width: 0;
  padding: 24px;
  border: 1px solid var(--bord-doux);
  border-radius: 20px;
  background: var(--surface);
  box-shadow: 0 1px 4px rgb(0 0 0 / 3%);
}

.modifier-morceau :deep(.modale) {
  max-width: 480px;
  max-height: calc(100vh - 32px);
  overflow-y: auto;
  box-sizing: border-box;
}

.modifier-morceau :deep(.add-card) {
  padding: 0;
  border: 0;
  box-shadow: none;
}

.fermer {
  width: 100%;
  margin-top: 8px;
}
</style>
