<template>
  <div class="actions-card">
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
    <div v-if="confirmation" class="modal-overlay" @click.self="fermer">
      <form
        class="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="confirm-title"
        @submit.prevent="valider"
      >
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

        <p v-if="erreur" class="form-error" role="alert">{{ erreur }}</p>

        <div class="modal-actions">
          <button type="button" class="btn-outline" @click="fermer">Annuler</button>
          <button type="submit" class="btn-danger" :disabled="envoi || !confirmable">
            {{ confirmation === 'supprimer' ? 'Supprimer définitivement' : 'Quitter' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import { useEnvoiPhoto } from '@/composables/envoiPhoto'
import { couleur, useGroupesStore } from '@/stores/groupes'

const props = defineProps({
  idGrp: { type: Number, required: true },
  nomGroupe: { type: String, required: true },
  urlPhoto: { type: String, default: null },
  monRole: { type: String, default: 'membre' },
  // Nombre d'admins du groupe (null tant que la liste des membres n'est pas chargée).
  nbAdmins: { type: Number, default: null },
})

const router = useRouter()
const store = useGroupesStore()

const estAdmin = computed(() => props.monRole === 'admin')

const inputPhoto = ref(null)
const photo = useEnvoiPhoto(() => props.idGrp)
// Même règle que l'API : un admin ne part que s'il reste au moins un autre admin.
const seulAdmin = computed(() => estAdmin.value && props.nbAdmins !== null && props.nbAdmins <= 1)

const confirmation = ref(null)
const saisie = ref('')
const erreur = ref('')
const envoi = ref(false)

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

async function valider() {
  if (!confirmable.value) return
  erreur.value = ''
  envoi.value = true
  try {
    if (confirmation.value === 'supprimer') await store.supprimer(props.idGrp)
    else await store.quitter(props.idGrp)
    confirmation.value = null
    router.push({ name: 'home' })
  } catch (err) {
    erreur.value = err.message
  } finally {
    envoi.value = false
  }
}
</script>

<style scoped>
.actions-card {
  background: white;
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
  border-top: 1px solid #f0f2f5;
}

.action-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-right: auto;
}

.action-text strong {
  font-size: 0.95rem;
  color: #000;
}

.action-text span {
  font-size: 0.85rem;
  color: #65676b;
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
  color: #000;
}

.action-text .photo-error {
  color: #c0322b;
}

.btn-outline:not(:disabled):hover {
  background: #f0f2f5;
}

.bg-blue {
  background-color: #aecbfa;
}
.bg-purple {
  background-color: #d7b4f3;
}
.bg-green {
  background-color: #ceead6;
}
.bg-red {
  background-color: #fad2cf;
}

.btn-danger-outline {
  background: white;
  border: 1px solid #e3a6a2;
  color: #c0322b;
}

.btn-danger-outline:not(:disabled):hover {
  background: #fdf0ef;
}

.btn-danger {
  background: #c0322b;
  border: 1px solid #c0322b;
  color: white;
}

.btn-danger:not(:disabled):hover {
  background: #a5281f;
}

.btn-outline {
  background: white;
  border: 1px solid #dcdfe4;
  color: #1c1e21;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 16px;
}

.modal {
  background: white;
  border-radius: 24px;
  width: 100%;
  max-width: 480px;
  padding: 28px 32px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
}

.modal h2 {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 700;
  color: #000;
}

.modal-subtitle {
  margin: 8px 0 18px;
  color: #65676b;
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
  color: #65676b;
}

.field input {
  border: 1px solid #e4e6eb;
  background: #f4f5f7;
  border-radius: 12px;
  padding: 11px 14px;
  font-family: inherit;
  font-size: 0.95rem;
}

.form-error {
  background: #fdf0ef;
  color: #c0322b;
  border-radius: 12px;
  padding: 9px 12px;
  margin: 0 0 12px;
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
