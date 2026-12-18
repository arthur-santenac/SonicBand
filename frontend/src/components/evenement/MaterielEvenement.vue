<template>
  <div class="ev-grid" :class="{ seul: !estAdmin }">
    <section class="card">
      <BaseAlerte v-if="erreurAction || erreur">{{ erreurAction || erreur }}</BaseAlerte>
      <table class="materiel">
        <thead>
          <tr>
            <th>Matériel chargé ({{ nbCharges }}/{{ materiel.length }})</th>
            <th>Apporté par</th>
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
            <td>
              <label class="case" :class="{ charge: m.charge }">
                <input
                  type="checkbox"
                  :checked="m.charge"
                  :disabled="occupe"
                  :aria-label="`${m.nom_equipement} chargé`"
                  @click.prevent="modifier(m, { charge: !m.charge })"
                />
                <span>
                  <span class="nom">{{ m.nom_equipement }}</span>
                  <small>{{ m.proprietaire || '—' }}</small>
                </span>
              </label>
            </td>
            <td>
              <select
                v-if="estAdmin"
                :value="m.apporte_par?.id_user ?? ''"
                :disabled="occupe"
                :aria-label="`Qui apporte ${m.nom_equipement} ?`"
                @change="designer(m, $event.target)"
              >
                <option value="">Personne</option>
                <option v-for="p in musiciens" :key="p.id_user" :value="p.id_user">
                  {{ p.nom_user }}
                </option>
              </select>
              <template v-else>
                <span v-if="m.apporte_par" class="porteur">{{ m.apporte_par.nom_user }}</span>
                <button
                  v-if="!m.apporte_par || m.apporte_par.id_user === monId"
                  type="button"
                  class="btn-outline btn-petit"
                  :disabled="occupe"
                  @click="modifier(m, { apporte_par: m.apporte_par ? null : monId })"
                >
                  {{ m.apporte_par ? 'Annuler' : "Je l'apporte" }}
                </button>
              </template>
            </td>
            <td v-if="estAdmin" class="action">
              <button
                type="button"
                class="btn-danger btn-petit"
                :disabled="occupe"
                @click="retirer(m)"
              >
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
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { equipementsApi } from '@/services/equipements'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { normaliser, tousLesMusiciens } from '@/utils/evenements'

const props = defineProps({
  codeGrp: { type: String, required: true },
  evenement: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
})
const emit = defineEmits(['maj'])

const auth = useAuthStore()
const materiel = ref([])
const equipements = ref([])
const { enCours: occupe, erreur: erreurAction, lancer } = useAction()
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

const { chargement, erreur, charger, ignorerEnCours } = useChargement(
  () => evenementsApi.materiel(auth.token, props.codeGrp, props.evenement.code_event),
  (data) => (materiel.value = data),
)

function action(appel) {
  lancer(async () => {
    const data = await appel()
    ignorerEnCours()
    materiel.value = data
    emit('maj')
  })
}

function ajouter(e) {
  action(() =>
    evenementsApi.ajouterMateriel(
      auth.token,
      props.codeGrp,
      props.evenement.code_event,
      e.id_equipement,
    ),
  )
}

const monId = computed(() => auth.user?.id_user)
const nbCharges = computed(() => materiel.value.filter((m) => m.charge).length)
const musiciens = computed(() => tousLesMusiciens(props.evenement))

function modifier(m, champs) {
  action(() =>
    evenementsApi.cocherMateriel(
      auth.token,
      props.codeGrp,
      props.evenement.code_event,
      m.id_equipement,
      champs,
    ),
  )
}

function designer(m, liste) {
  const choix = liste.value
  modifier(m, { apporte_par: choix === '' ? null : Number(choix) })
  // La liste suit ce qui est enregistré : elle change quand le serveur a répondu.
  nextTick(() => (liste.value = m.apporte_par?.id_user ?? ''))
}

function retirer(m) {
  action(() =>
    evenementsApi.retirerMateriel(
      auth.token,
      props.codeGrp,
      props.evenement.code_event,
      m.id_equipement,
    ),
  )
}

// L'équipement disponible ne sert qu'aux admins (le rôle peut arriver après le
// premier affichage, quand on ouvre la page directement).
async function chargerEquipements() {
  try {
    equipements.value = await equipementsApi.duGroupe(auth.token, props.codeGrp)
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
  { codeGrp: () => props.codeGrp, occupe: () => occupe.value },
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
  color: var(--texte-doux);
  padding: 0 0 10px;
  border-bottom: 1px solid var(--bord-doux);
}

.materiel td {
  padding: 10px 0;
  border-bottom: 1px solid var(--bord-pale);
  font-size: 0.95rem;
  color: var(--texte);
}

.materiel td:first-child {
  width: 50%;
  padding-right: 12px;
}

.case {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
}

.case input {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
}

.case small {
  display: block;
  color: var(--texte-doux);
}

.charge {
  color: var(--texte-doux);
}

.charge .nom {
  text-decoration: line-through;
}

.porteur {
  margin-right: 8px;
}

.materiel select {
  max-width: 100%;
  padding: 7px 10px;
  border: 1px solid var(--bord-doux);
  border-radius: 10px;
  background: var(--fond);
  color: var(--texte);
  font: inherit;
  font-size: 0.85rem;
}

.materiel .action {
  text-align: right;
}
</style>
