<!-- Fenêtre « Mes plages de la semaine » : modifier, retirer ou supprimer une plage. -->
<template>
  <BaseModal class="modale-dispos" id-titre="dispo-list-title" @fermer="emit('fermer')">
    <div class="modal-head">
      <div>
        <h2 id="dispo-list-title">Mes plages de la semaine</h2>
        <p class="modal-subtitle">Semaine du {{ libelle }}</p>
      </div>
      <button type="button" class="close" aria-label="Fermer" @click="emit('fermer')">×</button>
    </div>

    <p v-if="erreur" class="form-error" role="alert">{{ erreur }}</p>
    <p v-if="plages.length === 0" class="empty">Aucune plage cette semaine.</p>

    <ul class="plage-list">
      <li v-for="p in plages" :key="`${p.id_dispo}-${p.date}`" class="plage-item">
        <div>
          <p class="plage-title">
            {{ JOURS_LONGS[p.jour] }} {{ numeroJour(p.date) }} · {{ horaires(p) }}
          </p>
          <p class="plage-kind">
            <template v-if="p.retiree">Planning type · retirée cette semaine</template>
            <template v-else-if="p.recurrente">Chaque semaine (planning type)</template>
            <template v-else>Cette semaine seulement</template>
          </p>
        </div>
        <div class="plage-actions">
          <template v-if="p.retiree">
            <button
              type="button"
              class="btn-outline small"
              :disabled="occupe"
              @click="emit('remettre', p)"
            >
              Remettre
            </button>
          </template>
          <template v-else>
            <button type="button" class="btn-outline small" @click="emit('modifier', p)">
              Modifier
            </button>
            <button
              v-if="p.recurrente"
              type="button"
              class="btn-outline small"
              :disabled="occupe"
              @click="emit('retirer', p)"
            >
              Retirer cette semaine
            </button>
          </template>
          <button
            type="button"
            class="btn-danger small"
            :disabled="occupe"
            :title="
              p.recurrente
                ? 'Retire la plage du planning type à partir de cette semaine'
                : undefined
            "
            @click="emit('supprimer', p)"
          >
            Supprimer
          </button>
        </div>
      </li>
    </ul>
    <p v-if="plages.some((p) => p.recurrente)" class="hint">
      Supprimer une plage du planning type la retire à partir de cette semaine, jamais des semaines
      précédentes.
    </p>
  </BaseModal>
</template>

<script setup>
import BaseModal from '@/components/ui/BaseModal.vue'
import { JOURS_LONGS, formatPlage, parseIso, versMinutes } from '@/utils/semaine'

defineProps({
  plages: { type: Array, required: true },
  // Semaine affichée, en toutes lettres.
  libelle: { type: String, required: true },
  occupe: { type: Boolean, default: false },
  erreur: { type: String, default: '' },
})
const emit = defineEmits(['fermer', 'modifier', 'remettre', 'retirer', 'supprimer'])

const numeroJour = (iso) => parseIso(iso).getDate()
const horaires = (p) => formatPlage(versMinutes(p.heure_debut), versMinutes(p.heure_fin, true))
</script>

<style scoped>
button {
  font-family: inherit;
}

.btn-outline,
.btn-danger {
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

.btn-danger {
  background: white;
  color: #b3261e;
  border: 1px solid #b3261e;
}

.btn-danger:hover {
  background: #fdf0ef;
}

.small {
  padding: 7px 14px;
  font-size: 0.85rem;
}

button:disabled {
  opacity: 0.6;
  cursor: default;
}

/* Blocs du calendrier (couleurs de la maquette) */

/* --- Modales --- */
.modale-dispos :deep(.modale) {
  max-width: 540px;
  max-height: calc(100vh - 32px);
  overflow-y: auto;
}

.modale-dispos h2 {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 700;
  color: #000;
}

.modal-subtitle {
  margin: 6px 0 20px;
  color: #65676b;
  font-size: 0.95rem;
}

.modal-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.close {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: none;
  background: #eef0f3;
  font-size: 1.3rem;
  cursor: pointer;
  flex-shrink: 0;
}

.form-error {
  color: #c0322b;
  font-size: 0.9rem;
  margin: 0 0 12px;
}

.empty {
  color: #65676b;
  text-align: center;
  padding: 16px 0;
}

.plage-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.plage-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  background: #f4f5f7;
  border-radius: 14px;
  padding: 12px 14px;
}

.plage-title {
  margin: 0;
  font-weight: 600;
  color: #000;
}

.plage-kind {
  margin: 2px 0 0;
  font-size: 0.85rem;
  color: #65676b;
}

.plage-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.hint {
  margin: 14px 0 0;
  font-size: 0.8rem;
  color: #65676b;
}

@media (max-width: 600px) {
  .plage-item {
    flex-direction: column;
    align-items: flex-start;
  }
  .plage-actions {
    justify-content: flex-start;
  }
  .modale-dispos :deep(.modale) {
    padding: 22px;
  }
}
</style>
