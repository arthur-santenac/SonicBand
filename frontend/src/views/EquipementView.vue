<template>
  <PageGroupe onglet="equipement">
    <main class="main-content equipment-page">
      <header class="content-header">
        <div>
          <h1>Équipement</h1>
          <p class="subtitle">
            Tout le matériel de {{ groupe?.nom_grp || 'ce groupe' }} et à qui il appartient.
          </p>
        </div>
      </header>

      <p v-if="loadError" class="error-message" role="alert">
        {{ loadError }}
      </p>
      <p v-if="loading" class="empty-state" aria-live="polite">Chargement des équipements…</p>

      <template v-else-if="groupe">
        <section class="equipment-section" aria-labelledby="group-equipment-title">
          <header class="section-header">
            <div>
              <h2 id="group-equipment-title">Équipements du groupe</h2>
              <p class="subtitle">Le matériel du groupe et celui des autres musiciens.</p>
            </div>
            <button
              type="button"
              class="btn-secondary"
              :disabled="busy"
              @click="openModal('groupe')"
            >
              + Ajouter un équipement du groupe
            </button>
          </header>
          <div class="table-header" aria-hidden="true">
            <span class="col-name">Équipement</span>
            <span class="col-owner">Membre</span>
            <span class="col-actions"></span>
          </div>

          <div class="equipment-list">
            <div
              class="equipment-item"
              v-for="item in visibleGroupEquipment"
              :key="item.id_equipement"
            >
              <span class="item-name">{{ item.nom_equipement }}</span>
              <span class="item-owner">{{ item.proprietaire }}</span>
              <button
                v-if="item.est_equipement_groupe"
                type="button"
                class="btn-text-danger"
                :disabled="busy"
                @click="removeGroupEquipment(item)"
              >
                Supprimer
              </button>
            </div>
            <p v-if="visibleGroupEquipment.length === 0" class="empty-state">
              Aucun équipement du groupe ni des autres musiciens.
            </p>
          </div>
        </section>

        <section class="my-equipment-section" aria-labelledby="my-equipment-title">
          <header class="section-header">
            <div>
              <h2 id="my-equipment-title">Mes équipements</h2>
              <p class="subtitle">Visibles par tous les membres du groupe.</p>
            </div>
            <button
              type="button"
              class="btn-secondary"
              :disabled="busy"
              @click="openModal('personnel')"
            >
              + Ajouter un équipement
            </button>
          </header>

          <div class="equipment-list">
            <div
              class="equipment-item equipment-item--perso"
              v-for="item in visibleMyEquipment"
              :key="item.id_equipement"
            >
              <span class="item-name">{{ item.nom_equipement }}</span>
              <button
                type="button"
                class="btn-text-danger"
                :disabled="busy"
                @click="removeMyEquipment(item)"
              >
                Supprimer
              </button>
            </div>
            <p v-if="visibleMyEquipment.length === 0" class="empty-state">
              Tu n'as pas encore ajouté d'équipement personnel.
            </p>
          </div>
        </section>
      </template>

      <section v-else-if="store.charge" class="equipment-section">
        <h1>Groupe introuvable</h1>
        <p class="empty-state">
          Ce groupe n'existe pas ou tu n'en fais pas partie.
          <RouterLink to="/home">Retour à l'accueil</RouterLink>
        </p>
      </section>
    </main>

    <AjoutEquipement
      v-if="modalType"
      :type="modalType"
      :busy="busy"
      :erreur="modalError"
      @ajouter="addEquipment"
      @fermer="modalType = null"
    />
  </PageGroupe>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import AjoutEquipement from '@/components/AjoutEquipement.vue'
import PageGroupe from '@/components/PageGroupe.vue'
import { useAction } from '@/composables/useAction'
import { useGroupeCourant } from '@/composables/useGroupeCourant'
import { useSuppressionDifferee } from '@/composables/useSuppressionDifferee'
import { useTempsReel } from '@/composables/useTempsReel'
import { equipementsApi } from '@/services/equipements'
import { useAuthStore } from '@/stores/auth'
import { useGroupesStore } from '@/stores/groupes'

const auth = useAuthStore()
const store = useGroupesStore()
const { codeGrp, groupe } = useGroupeCourant()
const groupEquipment = ref([])
const myEquipment = ref([])
const loading = ref(true)
const loadError = ref('') // échec du dernier chargement, effacé dès qu'un chargement réussit
const { masque, supprimerPlusTard } = useSuppressionDifferee()
const { enCours: busy, erreur: modalError, lancer: lancerAjout } = useAction()
const modalType = ref(null)
const cle = (item) =>
  item.est_equipement_groupe
    ? `materiel-${codeGrp.value}-${item.id_equipement}`
    : `mon-materiel-${item.id_equipement}`
// Mes équipements personnels sont déjà dans « Mes équipements » : la liste du groupe ne
// garde que ceux du groupe et ceux des autres musiciens.
const rienQueAMoi = (e) =>
  !e.est_equipement_groupe &&
  e.ids_proprietaires?.length > 0 &&
  e.ids_proprietaires.every((id) => id === auth.user?.id_user)
const visibleGroupEquipment = computed(() =>
  groupEquipment.value.filter((e) => !masque(cle(e)) && !rienQueAMoi(e)),
)
const visibleMyEquipment = computed(() =>
  myEquipment.value.filter((e) => !masque(`mon-materiel-${e.id_equipement}`)),
)
let loadSequence = 0
let loadedGroupId = null // groupe dont les listes sont affichées

// Si les listes du groupe sont déjà affichées, elles le restent pendant le rechargement,
// et aussi s'il échoue.
async function loadEquipment() {
  const groupId = codeGrp.value
  const sequence = ++loadSequence
  if (!store.charge) {
    loading.value = !store.erreur
    loadError.value = store.erreur
    return
  }
  if (!groupe.value) {
    loading.value = false
    loadedGroupId = null
    groupEquipment.value = []
    myEquipment.value = []
    return
  }

  if (loadedGroupId !== groupId) {
    loadedGroupId = null
    loading.value = true
    loadError.value = ''
    groupEquipment.value = []
    myEquipment.value = []
  }
  try {
    const [groupItems, personalItems] = await Promise.all([
      equipementsApi.duGroupe(auth.token, groupId),
      equipementsApi.personnels(auth.token),
    ])
    if (sequence !== loadSequence) return
    groupEquipment.value = groupItems
    myEquipment.value = personalItems
    loadedGroupId = groupId
    loadError.value = ''
  } catch (error) {
    if (sequence !== loadSequence) return
    loadError.value = error.message
  } finally {
    if (sequence === loadSequence) loading.value = false
  }
}

watch([codeGrp, () => store.charge, () => store.erreur], () => loadEquipment(), {
  immediate: true,
})

useTempsReel(loadEquipment, {
  codeGrp,
  occupe: busy,
})

function openModal(type) {
  modalType.value = type
  modalError.value = ''
}

function addEquipment(name) {
  lancerAjout(async () => {
    if (modalType.value === 'groupe') {
      await equipementsApi.ajouterAuGroupe(auth.token, codeGrp.value, name)
    } else {
      await equipementsApi.ajouterPersonnel(auth.token, name)
    }
    modalType.value = null
    await loadEquipment()
  })
}

function removeGroupEquipment(item) {
  const { token } = auth
  const groupId = codeGrp.value
  supprimerPlusTard({
    cle: cle(item),
    texte: `« ${item.nom_equipement} » supprimé.`,
    envoyer: (options) =>
      equipementsApi.retirerDuGroupe(token, groupId, item.id_equipement, options),
    apres: loadEquipment,
  })
}

function removeMyEquipment(item) {
  const { token } = auth
  supprimerPlusTard({
    cle: `mon-materiel-${item.id_equipement}`,
    texte: `« ${item.nom_equipement} » supprimé.`,
    envoyer: (options) => equipementsApi.retirerPersonnel(token, item.id_equipement, options),
    apres: loadEquipment,
  })
}
</script>

<style scoped>
.main-content {
  flex: 1;
  min-width: 0;
  color: var(--texte);
}

.content-header,
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  margin-bottom: 24px;
}

h1,
h2 {
  margin: 0 0 8px;
  color: var(--texte-fort);
  font-weight: 700;
  letter-spacing: -0.5px;
}

h1 {
  font-size: 2rem;
}

h2 {
  font-size: 1.5rem;
}

.subtitle {
  margin: 0;
  color: var(--texte-doux);
  font-size: 1rem;
}

.equipment-section,
.my-equipment-section {
  padding: 24px;
  background: var(--surface);
  border-radius: 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.my-equipment-section {
  margin-top: 32px;
}

.table-header,
.equipment-item {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) 100px;
  align-items: center;
}

.table-header {
  padding-bottom: 12px;
  border-bottom: 2px solid var(--bord-pale);
  color: var(--texte-doux);
  font-size: 0.9rem;
  font-weight: 600;
}

.equipment-list {
  display: flex;
  flex-direction: column;
}

.equipment-item {
  min-height: 58px;
  padding: 12px 0;
  border-bottom: 1px solid var(--bord-pale);
}

.equipment-item--perso {
  grid-template-columns: minmax(0, 1fr) 100px;
}

.equipment-item .btn-text-danger {
  justify-self: end;
}

.equipment-item:last-child {
  border-bottom: 0;
}

.col-name,
.item-name {
  min-width: 0;
}

.col-owner,
.item-owner {
  min-width: 0;
}

.col-actions {
  width: 100px;
  text-align: right;
}

.item-name {
  color: var(--texte);
  font-weight: 600;
  overflow-wrap: anywhere;
}

.item-owner {
  color: var(--texte-doux);
  font-size: 0.95rem;
}

.empty-state {
  padding: 28px 12px;
  color: var(--texte-doux);
  text-align: center;
}

.btn-secondary {
  padding: 12px 24px;
  border-radius: 30px;
  font-family: inherit;
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
  transition:
    background-color 0.2s,
    border-color 0.2s;
  border: 1px solid var(--bord-fort);
  background: transparent;
  color: var(--texte);
}

.btn-secondary:hover:not(:disabled) {
  border-color: var(--encre);
  background: var(--surface);
}

.btn-secondary:disabled,
.btn-text-danger:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.btn-text-danger {
  padding: 8px 16px;
  border: 0;
  border-radius: 20px;
  background: transparent;
  color: var(--rouge-vif);
  font-family: inherit;
  font-weight: 600;
  cursor: pointer;
}

.btn-text-danger:hover:not(:disabled) {
  background: var(--rouge-pale);
}

.error-message {
  margin: 0 0 16px;
  color: var(--rouge-fonce);
}

@media (max-width: 768px) {
  .content-header,
  .section-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .table-header .col-owner,
  .item-owner {
    display: none;
  }

  .table-header,
  .equipment-item {
    grid-template-columns: minmax(0, 1fr) 100px;
  }
}
</style>
