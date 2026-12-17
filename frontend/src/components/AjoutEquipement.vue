<!-- Fenêtre d'ajout d'un équipement, au groupe ou à mon matériel. -->
<template>
  <BaseModal class="ajout-equipement" id-titre="equipment-modal-title" @fermer="fermer">
    <div class="modal-header">
      <h2 id="equipment-modal-title">
        Ajouter un équipement {{ type === 'groupe' ? 'du groupe' : 'personnel' }}
      </h2>
    </div>
    <div class="modal-body">
      <p class="modal-subtitle">
        {{
          type === 'groupe'
            ? 'Il sera enregistré au nom du groupe.'
            : 'Il sera visible par tous les membres du groupe.'
        }}
      </p>

      <form @submit.prevent="ajouter">
        <div class="form-group">
          <label for="equipment-name">Nom de l'équipement</label>
          <input
            id="equipment-name"
            v-model="nom"
            type="text"
            maxlength="255"
            placeholder="Ex. Table de mixage 12 pistes"
            class="form-input"
            required
            autofocus
          />
        </div>

        <p v-if="erreur" class="error-message" role="alert">{{ erreur }}</p>
        <div class="modal-actions">
          <button type="button" class="btn-secondary" :disabled="busy" @click="fermer">
            Annuler
          </button>
          <button type="submit" class="btn-primary" :disabled="busy || !nom.trim()">
            {{ busy ? 'Ajout…' : 'Ajouter' }}
          </button>
        </div>
      </form>
    </div>
  </BaseModal>
</template>

<script setup>
import { ref } from 'vue'
import BaseModal from '@/components/ui/BaseModal.vue'

const props = defineProps({
  // 'groupe' ou 'personnel'
  type: { type: String, required: true },
  busy: { type: Boolean, default: false },
  erreur: { type: String, default: '' },
})
const emit = defineEmits(['ajouter', 'fermer'])

const nom = ref('')

function ajouter() {
  if (nom.value.trim()) emit('ajouter', nom.value.trim())
}

function fermer() {
  if (!props.busy) emit('fermer')
}
</script>

<style scoped>
h2 {
  margin: 0 0 8px;
  color: var(--texte-fort);
  font-weight: 700;
  letter-spacing: -0.5px;
}

h2 {
  font-size: 1.5rem;
}

.btn-primary,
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
}

.btn-primary {
  margin-top: 4px;
  border: 0;
  background: var(--encre);
  color: var(--sur-bouton);
}

.btn-primary:hover:not(:disabled) {
  background: var(--bouton-survol);
}

.btn-secondary {
  border: 1px solid var(--bord-fort);
  background: transparent;
  color: var(--texte);
}

.btn-secondary:hover:not(:disabled) {
  border-color: var(--encre);
  background: var(--surface);
}

.btn-primary:disabled,
.btn-secondary:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.error-message {
  margin: 0 0 16px;
  color: var(--rouge-fonce);
}

.ajout-equipement {
  padding: 20px;
}

.ajout-equipement :deep(.modale) {
  max-width: 450px;
  padding: 32px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
}

.modal-header h2 {
  margin-bottom: 8px;
  font-size: 1.5rem;
}

.modal-subtitle {
  margin: 0 0 24px;
  color: var(--texte-doux);
  font-size: 0.95rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 24px;
}

.form-group label {
  color: var(--texte);
  font-size: 0.9rem;
  font-weight: 600;
}

.form-input {
  padding: 14px 16px;
  border: 1px solid var(--bord-fort);
  border-radius: 12px;
  background: var(--champ);
  font: inherit;
}

.form-input:focus {
  border-color: var(--encre);
  outline: none;
  background: var(--surface);
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

@media (max-width: 768px) {
  .modal-actions {
    flex-direction: column-reverse;
  }

  .modal-actions button {
    width: 100%;
  }
}
</style>
