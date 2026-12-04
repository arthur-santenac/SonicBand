<template>
  <div class="ev-grid" :class="{ seul: !estAdmin }">
    <section class="card">
      <p v-if="erreur" class="form-error" role="alert">{{ erreur }}</p>
      <table class="materiel">
        <thead>
          <tr>
            <th>Matériel prévu ({{ materiel.length }})</th>
            <th>Membre</th>
            <th v-if="estAdmin"><span class="sr-only">Action</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="chargement">
            <td colspan="3" class="muted">Chargement…</td>
          </tr>
          <tr v-else-if="materiel.length === 0">
            <td colspan="3" class="muted">
              Aucun matériel prévu.
              <template v-if="estAdmin">Ajoute-le depuis l'équipement, à droite.</template>
            </td>
          </tr>
          <tr v-for="m in materiel" :key="m.id_equipement">
            <td>{{ m.nom_equipement }}</td>
            <td>{{ m.proprietaire || '—' }}</td>
            <td v-if="estAdmin" class="action">
              <button type="button" class="btn-remove" :disabled="occupe" @click="retirer(m)">
                Retirer
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="estAdmin" class="card">
      <h2 class="card-title">Ajouter depuis l'équipement</h2>
      <p class="card-label">Matériel du groupe et des membres.</p>
      <input
        v-model="recherche"
        class="search"
        type="search"
        placeholder="Rechercher"
        aria-label="Rechercher un équipement"
      />
      <p v-if="disponibles.length === 0" class="muted">
        {{
          equipements.length === 0
            ? "Aucun équipement. Ajoutes-en dans l'onglet Équipement."
            : 'Tout le matériel est déjà prévu.'
        }}
      </p>
      <ul v-else class="pick-list">
        <li v-for="e in disponibles" :key="e.id_equipement" class="pick-item">
          <div class="pick-text">
            <strong>{{ e.nom_equipement }}</strong>
            <span>{{ proprietaire(e) }}</span>
          </div>
          <button type="button" class="btn-dark" :disabled="occupe" @click="ajouter(e)">
            Ajouter
          </button>
        </li>
      </ul>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useTempsReel } from '@/composables/useTempsReel'
import { equipementsApi } from '@/services/equipements'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { normaliser } from '@/utils/evenements'

const props = defineProps({
  idGrp: { type: Number, required: true },
  evenement: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
})
const emit = defineEmits(['maj'])

const auth = useAuthStore()
const materiel = ref([])
const equipements = ref([])
const chargement = ref(true)
const erreur = ref('')
const occupe = ref(false)
const recherche = ref('')

function proprietaire(e) {
  return e.est_equipement_groupe ? `${e.proprietaire} (groupe)` : e.proprietaire
}

const disponibles = computed(() => {
  const prevus = new Set(materiel.value.map((m) => m.id_equipement))
  const q = normaliser(recherche.value)
  return equipements.value.filter(
    (e) =>
      !prevus.has(e.id_equipement) &&
      (!q || normaliser(`${e.nom_equipement} ${e.proprietaire ?? ''}`).includes(q)),
  )
})

let sequence = 0
// `silencieux` : rechargement en temps réel, sans afficher « Chargement… ».
async function charger({ silencieux = false } = {}) {
  const n = ++sequence
  if (!silencieux) chargement.value = true
  erreur.value = ''
  try {
    const data = await evenementsApi.materiel(auth.token, props.idGrp, props.evenement.id_event)
    if (n === sequence) materiel.value = data
  } catch (err) {
    erreur.value = err.message
  } finally {
    chargement.value = false
  }
}

async function action(appel) {
  erreur.value = ''
  occupe.value = true
  try {
    const data = await appel()
    sequence += 1 // un rechargement encore en cours ne doit pas écraser ce résultat
    materiel.value = data
    emit('maj')
  } catch (err) {
    erreur.value = err.message
  } finally {
    occupe.value = false
  }
}

function ajouter(e) {
  action(() =>
    evenementsApi.ajouterMateriel(
      auth.token,
      props.idGrp,
      props.evenement.id_event,
      e.id_equipement,
    ),
  )
}

function retirer(m) {
  action(() =>
    evenementsApi.retirerMateriel(
      auth.token,
      props.idGrp,
      props.evenement.id_event,
      m.id_equipement,
    ),
  )
}

// L'équipement disponible ne sert qu'aux admins (le rôle peut arriver après le
// premier affichage, quand on ouvre la page directement).
async function chargerEquipements() {
  try {
    equipements.value = await equipementsApi.duGroupe(auth.token, props.idGrp)
  } catch (err) {
    erreur.value = err.message
  }
}

onMounted(() => charger())
// Temps réel : matériel prévu et équipements du groupe (ajoutés ailleurs) à jour.
useTempsReel(
  () => {
    charger({ silencieux: true })
    if (props.estAdmin) chargerEquipements()
  },
  { idGrp: () => props.idGrp, occupe: () => occupe.value },
)
watch(
  () => props.estAdmin,
  (admin) => admin && chargerEquipements(),
  { immediate: true },
)
</script>

<style scoped>
.materiel {
  width: 100%;
  border-collapse: collapse;
}

.materiel th {
  text-align: left;
  font-size: 0.85rem;
  font-weight: 500;
  color: #65676b;
  padding: 0 0 10px;
  border-bottom: 1px solid #e4e6eb;
}

.materiel td {
  padding: 10px 0;
  border-bottom: 1px solid #f0f2f5;
  font-size: 0.95rem;
  color: #1c1e21;
}

.materiel td:first-child {
  width: 55%;
  padding-right: 12px;
}

.materiel .action {
  text-align: right;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
}
</style>
