<template>
  <div class="actions-card">
    <form v-if="estAdmin" class="action-row identite" @submit.prevent="enregistrer">
      <label class="field">
        <span class="field-label">Nom du groupe</span>
        <input id="nom-groupe" v-model="identite.nom" maxlength="255" required />
      </label>
      <label class="field">
        <span class="field-label">Description</span>
        <textarea
          id="description-groupe"
          v-model="identite.description"
          rows="3"
          maxlength="2000"
          placeholder="Style, ville, projet en cours…"
        />
      </label>
      <BaseAlerte v-if="erreurIdentite">{{ erreurIdentite }}</BaseAlerte>
      <button
        type="submit"
        class="btn-outline"
        :disabled="envoiIdentite || identiteInchangee || !identite.nom.trim()"
      >
        Enregistrer
      </button>
    </form>

    <div v-if="estAdmin" class="action-row">
      <div class="photo-bubble" :class="couleur(idGrp)">
        <PhotoGroupe :nom="nomGroupe" :url="urlPhoto" />
      </div>
      <div class="action-text">
        <strong>Photo du groupe</strong>
        <span v-if="photo.erreur.value" class="photo-error" role="alert">
          {{ photo.erreur.value }}
        </span>
        <span v-else-if="photo.envoi.value">Envoi en cours…</span>
        <span v-else>
          Elle remplace l'initiale partout où le groupe apparaît. JPEG, PNG, WebP ou GIF.
        </span>
      </div>
      <button
        v-if="urlPhoto"
        type="button"
        class="btn-outline"
        :disabled="photo.envoi.value"
        @click="photo.retirer()"
      >
        Retirer
      </button>
      <button
        type="button"
        class="btn-outline"
        :disabled="photo.envoi.value"
        @click="inputPhoto?.click()"
      >
        {{ urlPhoto ? 'Changer la photo' : 'Ajouter une photo' }}
      </button>
      <input
        ref="inputPhoto"
        type="file"
        accept="image/jpeg,image/png,image/webp,image/gif"
        hidden
        @change="photo.choisir"
      />
    </div>

    <div class="action-row">
      <div class="action-text">
        <strong>Quitter le groupe</strong>
        <span v-if="seulAdmin">
          Tu es le seul admin : nomme d'abord un autre admin, ou supprime le groupe.
        </span>
        <span v-else>Tu ne verras plus ce groupe. Un admin pourra te réinviter.</span>
      </div>
      <button
        type="button"
        class="btn-danger-outline"
        :disabled="seulAdmin"
        :title="seulAdmin ? 'Nomme d\'abord un autre admin' : undefined"
        @click="ouvrir('quitter')"
      >
        Quitter le groupe
      </button>
    </div>

    <div v-if="estAdmin" class="action-row">
      <div class="action-text">
        <strong>Supprimer le groupe</strong>
        <span>
          Supprime définitivement le groupe pour tous ses membres, avec ses répertoires, ses
          événements et son matériel.
        </span>
      </div>
      <button type="button" class="btn-danger" @click="ouvrir('supprimer')">
        Supprimer le groupe
      </button>
    </div>

    <!-- Confirmation -->
    <BaseModal v-if="confirmation" class="confirmation" id-titre="confirm-title" @fermer="fermer">
      <form @submit.prevent="valider">
        <template v-if="confirmation === 'supprimer'">
          <h2 id="confirm-title">Supprimer « {{ nomGroupe }} » ?</h2>
          <p class="modal-subtitle">
            Le groupe, ses répertoires, ses morceaux, ses événements et son matériel seront
            supprimés pour tous les membres. Cette action est définitive.
          </p>
          <label class="field">
            <span class="field-label">Tape le nom du groupe pour confirmer</span>
            <input v-model="saisie" type="text" autocomplete="off" :placeholder="nomGroupe" />
          </label>
        </template>
        <template v-else>
          <h2 id="confirm-title">Quitter « {{ nomGroupe }} » ?</h2>
          <p class="modal-subtitle">
            Tu ne verras plus ce groupe ni ses événements. Pour revenir, un admin devra t'inviter à
            nouveau.
          </p>
        </template>

        <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>

        <div class="modal-actions">
          <button type="button" class="btn-outline" @click="fermer">Annuler</button>
          <button type="submit" class="btn-danger" :disabled="envoi || !confirmable">
            {{ confirmation === 'supprimer' ? 'Supprimer définitivement' : 'Quitter' }}
          </button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import { useAction } from '@/composables/useAction'
import { useEnvoiPhoto } from '@/composables/envoiPhoto'
import { couleur, useGroupesStore } from '@/stores/groupes'

const props = defineProps({
  // id : couleur de la pastille ; code : appels à l'API.
  idGrp: { type: Number, required: true },
  codeGrp: { type: String, required: true },
  nomGroupe: { type: String, required: true },
  description: { type: String, default: null },
  urlPhoto: { type: String, default: null },
  monRole: { type: String, default: 'membre' },
  // Nombre d'admins du groupe (null tant que la liste des membres n'est pas chargée).
  nbAdmins: { type: Number, default: null },
})

const router = useRouter()
const store = useGroupesStore()

const estAdmin = computed(() => props.monRole === 'admin')

const identiteActuelle = () => ({ nom: props.nomGroupe, description: props.description ?? '' })
const identite = reactive(identiteActuelle())
const { enCours: envoiIdentite, erreur: erreurIdentite, lancer: lancerIdentite } = useAction()
const identiteInchangee = computed(() => {
  const { nom, description } = identiteActuelle()
  return identite.nom.trim() === nom && identite.description.trim() === description
})

// Changement fait par un autre admin : on le reprend, sans écraser une saisie en cours.
watch(identiteActuelle, (actuelle, ancienne) => {
  for (const champ of ['nom', 'description']) {
    if (identite[champ] === ancienne[champ]) identite[champ] = actuelle[champ]
  }
})
watch(
  () => props.codeGrp,
  () => Object.assign(identite, identiteActuelle()),
)

const enregistrer = () =>
  lancerIdentite(async () => {
    await store.modifier(props.codeGrp, {
      nom: identite.nom.trim(),
      description: identite.description.trim(),
    })
    Object.assign(identite, identiteActuelle())
  })

const inputPhoto = ref(null)
const photo = useEnvoiPhoto(() => props.codeGrp)
// Même règle que l'API : un admin ne part que s'il reste au moins un autre admin.
const seulAdmin = computed(() => estAdmin.value && props.nbAdmins !== null && props.nbAdmins <= 1)

const confirmation = ref(null)
const saisie = ref('')
const { enCours: envoi, erreur, lancer } = useAction()

const confirmable = computed(
  () =>
    confirmation.value !== 'supprimer' ||
    saisie.value.trim().toLowerCase() === props.nomGroupe.trim().toLowerCase(),
)

function ouvrir(action) {
  confirmation.value = action
  saisie.value = ''
  erreur.value = ''
}

function fermer() {
  if (!envoi.value) confirmation.value = null
}

function valider() {
  if (!confirmable.value) return
  lancer(async () => {
    if (confirmation.value === 'supprimer') await store.supprimer(props.codeGrp)
    else await store.quitter(props.codeGrp)
    confirmation.value = null
    router.push({ name: 'home' })
  })
}
</script>

<style scoped>
.actions-card {
  background: var(--surface);
  border-radius: 20px;
  padding: 8px 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.action-row {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 0;
}

.action-row + .action-row {
  border-top: 1px solid var(--bord-pale);
}

.action-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-right: auto;
}

.action-text strong {
  font-size: 0.95rem;
  color: var(--texte-fort);
}

.action-text span {
  font-size: 0.85rem;
  color: var(--texte-doux);
}

button {
  font-family: inherit;
  border-radius: 30px;
  padding: 9px 18px;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

button:disabled {
  opacity: 0.5;
  cursor: default;
}

.photo-bubble {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.1rem;
  font-weight: 700;
  color: #000000;
}

.action-text .photo-error {
  color: var(--rouge);
}

.btn-outline:not(:disabled):hover {
  background: var(--fond-appuye);
}

.btn-danger-outline {
  background: var(--surface);
  border: 1px solid var(--rouge-bord);
  color: var(--rouge);
}

.btn-danger-outline:not(:disabled):hover {
  background: var(--rouge-pale);
}

.btn-danger {
  background: #c0322b;
  border: 1px solid var(--rouge);
  color: #ffffff;
}

.btn-danger:not(:disabled):hover {
  background: #a5281f;
}

.btn-outline {
  background: var(--surface);
  border: 1px solid var(--bord);
  color: var(--texte);
}

.confirmation :deep(.modale) {
  max-width: 480px;
}

.confirmation h2 {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 700;
  color: var(--texte-fort);
}

.modal-subtitle {
  margin: 8px 0 18px;
  color: var(--texte-doux);
  font-size: 0.92rem;
  line-height: 1.4;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
}

.field-label {
  font-size: 0.85rem;
  color: var(--texte-doux);
}

.field input {
  border: 1px solid var(--bord-doux);
  background: var(--fond);
  border-radius: 12px;
  padding: 11px 14px;
  height: 52px;
  font: inherit;
  font-size: 0.95rem;
  color: inherit;
  outline: none;
  transition:
    border-color 0.15s,
    background-color 0.15s;
}

.identite {
  flex-direction: column;
  align-items: stretch;
  gap: 0;
}

.identite button {
  align-self: flex-start;
}

.field textarea {
  padding: 11px 14px;
  border: 1px solid var(--bord-doux);
  border-radius: 12px;
  background: var(--fond);
  color: inherit;
  font: inherit;
  font-size: 0.95rem;
  resize: vertical;
}

.field input::placeholder {
  color: var(--texte-pale);
}

.alerte {
  padding: 9px 12px;
  font-size: 0.85rem;
}

.modal-actions {
  display: flex;
  gap: 12px;
}

.modal-actions button {
  flex: 1;
  padding: 12px 18px;
}

@media (max-width: 600px) {
  .action-row {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
