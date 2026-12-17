<template>
  <section class="repertoire-page">
    <header class="page-heading">
      <div>
        <h2>Répertoire</h2>
        <p>Les morceaux du groupe, visibles de ses seuls membres.</p>
      </div>
    </header>

    <p v-if="erreur || erreurChargement" class="notice notice-error" role="alert">
      {{ erreur || erreurChargement }}
    </p>
    <p v-if="message" class="notice notice-success" role="status">{{ message }}</p>

    <div class="repertoire-toolbar">
      <label class="repertoire-select">
        <span>Répertoire du groupe</span>
        <select v-model="idRepertoire" :disabled="chargement || repertoires.length === 0">
          <option v-for="rep in repertoires" :key="rep.id_rep" :value="rep.id_rep">
            {{ rep.nom_rep }} ({{ rep.morceaux.length }})
          </option>
        </select>
      </label>
      <form class="create-repertoire" @submit.prevent="creerRepertoire">
        <label class="sr-only" for="nouveau-repertoire">Nom du nouveau répertoire</label>
        <input
          id="nouveau-repertoire"
          v-model="nouveauNom"
          maxlength="255"
          placeholder="Nom du répertoire"
          required
        />
        <button type="submit" class="btn-secondary" :disabled="envoiRepertoire">
          {{ envoiRepertoire ? 'Création…' : 'Créer un répertoire' }}
        </button>
      </form>
    </div>

    <p v-if="chargement" class="empty-state">Chargement des répertoires…</p>
    <div v-else-if="repertoireActif" class="repertoire-grid">
      <section class="songs-card" :aria-label="`Morceaux de ${repertoireActif.nom_rep}`">
        <div class="songs-count">
          <strong>{{ repertoireActif.morceaux.length }} morceaux</strong>
          <span>{{ repertoireActif.nom_rep }}</span>
        </div>

        <p v-if="repertoireActif.morceaux.length === 0" class="empty-state">
          Aucun morceau pour le moment. Ajoute le premier depuis le panneau à droite.
        </p>
        <TableMorceaux
          v-else
          :morceaux="repertoireActif.morceaux"
          :envoi="morceauEnEnvoi"
          :suppression="morceauEnSuppression"
          @duree="changerDuree"
          @joindre="ajouterAuMorceau"
          @telecharger="telecharger"
          @supprimer-fichier="supprimerPieceJointe"
          @retirer="retirerMorceau"
        />
      </section>

      <FormulaireMorceau
        ref="formulaire"
        :envoi="envoiManuel"
        @ajouter="ajouterMorceau"
        @probleme="erreur = $event"
      />
    </div>
    <p v-else class="empty-state">Crée un répertoire pour commencer à ajouter des morceaux.</p>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import FormulaireMorceau from '@/components/repertoire/FormulaireMorceau.vue'
import TableMorceaux from '@/components/repertoire/TableMorceaux.vue'
import { useAction } from '@/composables/useAction'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { repertoiresApi } from '@/services/repertoires'
import { useAuthStore } from '@/stores/auth'
import { enregistrerFichier, verifierFichiers } from '@/utils/fichiers'

const props = defineProps({
  idGrp: {
    type: Number,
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
const { enCours: morceauEnSuppression, lancer: lancerSuppression } = useAction(erreur)
const { enCours: morceauEnEnvoi, lancer: lancerEnvoi } = useAction(erreur)
const { enCours: dureeEnCours, lancer: lancerDuree } = useAction(erreur)
const nouveauNom = ref('')
const formulaire = ref(null)

const repertoireActif = computed(
  () => repertoires.value.find((repertoire) => repertoire.id_rep === idRepertoire.value) ?? null,
)

const {
  chargement,
  erreur: erreurChargement,
  charger,
} = useChargement(
  () => repertoiresApi.lister(auth.token, props.idGrp),
  (data) => {
    repertoires.value = data
    if (!repertoireActif.value) idRepertoire.value = data[0]?.id_rep ?? null
  },
)

watch(
  () => props.idGrp,
  () => {
    erreur.value = ''
    message.value = ''
    charger()
  },
  { immediate: true },
)

useTempsReel(() => charger({ silencieux: true }), {
  idGrp: () => props.idGrp,
  occupe: () =>
    envoiRepertoire.value ||
    envoiManuel.value ||
    morceauEnSuppression.value ||
    morceauEnEnvoi.value ||
    dureeEnCours.value,
})

function creerRepertoire() {
  if (!nouveauNom.value.trim()) return
  message.value = ''
  lancerCreation(async () => {
    const repertoire = await repertoiresApi.creer(auth.token, props.idGrp, nouveauNom.value.trim())
    repertoires.value.push(repertoire)
    idRepertoire.value = repertoire.id_rep
    nouveauNom.value = ''
    message.value = 'Répertoire créé.'
  })
}

async function envoyerPiecesJointes(morceau, fichiers) {
  const ajoutees = await repertoiresApi.ajouterPiecesJointes(
    auth.token,
    props.idGrp,
    repertoireActif.value.id_rep,
    morceau.id_song,
    fichiers,
  )
  morceau.pieces_jointes = [...(morceau.pieces_jointes ?? []), ...ajoutees]
}

function ajouterAuMorceau(morceau, fichiers) {
  message.value = ''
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
      props.idGrp,
      repertoireActif.value.id_rep,
      morceau.id_song,
      pj.id_pj,
    )
    enregistrerFichier(blob, pj.nom_fichier)
  } catch (err) {
    erreur.value = err.message
  }
}

async function supprimerPieceJointe(morceau, pj) {
  if (!window.confirm(`Supprimer la pièce jointe « ${pj.nom_fichier} » ?`)) return
  erreur.value = ''
  message.value = ''
  try {
    await repertoiresApi.supprimerPieceJointe(
      auth.token,
      props.idGrp,
      repertoireActif.value.id_rep,
      morceau.id_song,
      pj.id_pj,
    )
    morceau.pieces_jointes = morceau.pieces_jointes.filter((x) => x.id_pj !== pj.id_pj)
    message.value = `${pj.nom_fichier} supprimé.`
  } catch (err) {
    erreur.value = err.message
  }
}

function ajouterMorceau(nouveau, fichiers) {
  message.value = ''
  const titre = nouveau.titre_song
  lancerAjout(async () => {
    const { id_rep: idRep, morceaux } = repertoireActif.value
    morceaux.push(await repertoiresApi.ajouterMorceau(auth.token, props.idGrp, idRep, nouveau))
    formulaire.value?.vider()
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

function changerDuree(morceau, duree) {
  message.value = ''
  const { id_rep: idRep } = repertoireActif.value
  lancerDuree(async () => {
    const maj = await repertoiresApi.changerDuree(
      auth.token,
      props.idGrp,
      idRep,
      morceau.id_song,
      duree,
    )
    // Un morceau peut être dans plusieurs répertoires.
    for (const m of repertoires.value.flatMap((r) => r.morceaux)) {
      if (m.id_song === maj.id_song) m.duree = maj.duree
    }
  })
}

function retirerMorceau(morceau) {
  message.value = ''
  lancerSuppression(async () => {
    await repertoiresApi.retirerMorceau(
      auth.token,
      props.idGrp,
      repertoireActif.value.id_rep,
      morceau.id_song,
    )
    repertoireActif.value.morceaux = repertoireActif.value.morceaux.filter(
      (item) => item.id_song !== morceau.id_song,
    )
    message.value = `${morceau.titre_song} retiré du répertoire.`
  }, morceau.id_song)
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

.notice {
  padding: 12px 16px;
  border-radius: 12px;
  margin: 0 0 16px;
}

.notice-error {
  color: var(--rouge-fonce);
  background: var(--rouge-pale);
}

.notice-success {
  color: var(--vert);
  background: var(--vert-pale);
}

.repertoire-toolbar {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.repertoire-select {
  display: grid;
  gap: 6px;
  color: var(--texte-doux);
  font-size: 0.85rem;
  font-weight: 600;
}

.repertoire-select select,
.create-repertoire input {
  box-sizing: border-box;
  min-height: 44px;
  padding: 10px 14px;
  border: 1px solid var(--bord-doux);
  border-radius: 12px;
  color: var(--texte);
  background: var(--champ);
  font: inherit;
}

.repertoire-select select {
  min-width: 220px;
}

.create-repertoire {
  display: flex;
  gap: 8px;
}

.create-repertoire input {
  width: min(230px, 30vw);
}

.btn-secondary {
  min-height: 42px;
  padding: 9px 16px;
  border: 0;
  border-radius: 22px;
  color: var(--sur-bouton);
  background: var(--bouton);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.repertoire-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.65fr) minmax(300px, 1fr);
  align-items: start;
  gap: 16px;
}

.songs-card {
  min-width: 0;
  padding: 24px;
  border: 1px solid var(--bord-doux);
  border-radius: 20px;
  background: var(--surface);
  box-shadow: 0 1px 4px rgb(0 0 0 / 3%);
}

.songs-count {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  color: var(--texte-gris);
  font-size: 0.9rem;
}

.songs-count strong {
  color: var(--texte);
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  clip-path: inset(50%);
}

@media (max-width: 1000px) {
  .repertoire-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .repertoire-toolbar {
    align-items: stretch;
    flex-direction: column;
  }

  .repertoire-select select,
  .create-repertoire input {
    width: 100%;
  }

  .create-repertoire {
    flex-direction: column;
  }

  .songs-card {
    padding: 16px;
  }
}
</style>
