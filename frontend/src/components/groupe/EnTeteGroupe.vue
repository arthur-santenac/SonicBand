<!-- Photo et nom du groupe. Un admin clique sur la pastille pour changer la photo. -->
<template>
  <header class="group-header">
    <button
      v-if="estAdmin"
      type="button"
      class="group-bubble bubble-editable"
      :class="couleur(groupe.code_grp)"
      :disabled="photo.envoi.value"
      :title="groupe.url_photo ? 'Changer la photo du groupe' : 'Ajouter une photo du groupe'"
      :aria-label="groupe.url_photo ? 'Changer la photo du groupe' : 'Ajouter une photo du groupe'"
      @click="inputPhoto?.click()"
    >
      <PhotoGroupe :nom="groupe.nom_grp" :url="groupe.url_photo" />
      <span v-if="!groupe.url_photo" class="bubble-camera" aria-hidden="true">
        <svg
          viewBox="0 0 24 24"
          width="14"
          height="14"
          stroke="currentColor"
          stroke-width="2"
          fill="none"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path
            d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"
          />
          <circle cx="12" cy="13" r="4" />
        </svg>
      </span>
    </button>
    <div v-else class="group-bubble" :class="couleur(groupe.code_grp)">
      <PhotoGroupe :nom="groupe.nom_grp" :url="groupe.url_photo" />
    </div>
    <input
      v-if="estAdmin"
      ref="inputPhoto"
      type="file"
      accept="image/jpeg,image/png,image/webp,image/gif"
      hidden
      @change="photo.choisir"
    />
    <div class="group-titre">
      <h1>{{ groupe.nom_grp }}</h1>
      <p v-if="groupe.description_grp">{{ groupe.description_grp }}</p>
    </div>
  </header>
  <BaseAlerte v-if="photo.erreur.value">{{ photo.erreur.value }}</BaseAlerte>
</template>

<script setup>
import { ref } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import { useEnvoiPhoto } from '@/composables/envoiPhoto'
import { couleur } from '@/stores/groupes'

const props = defineProps({
  groupe: { type: Object, required: true },
  estAdmin: { type: Boolean, default: false },
})

const inputPhoto = ref(null)
const photo = useEnvoiPhoto(() => props.groupe.code_grp)
</script>

<style scoped>
button {
  font-family: inherit;
}

.group-header {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 32px;
}

.group-header h1 {
  font-size: 2.5rem;
  margin: 0;
  font-weight: 700;
  color: var(--texte-fort);
  letter-spacing: -0.5px;
}

.group-bubble {
  position: relative;
  padding: 0;
  border: none;
  font-family: inherit;
  width: 64px;
  height: 64px;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.6rem;
  font-weight: 700;
  color: #000000;
  flex-shrink: 0;
}

.bubble-editable {
  cursor: pointer;
}

.bubble-editable:disabled {
  cursor: progress;
  opacity: 0.6;
}

.bubble-editable:focus-visible {
  outline: 3px solid var(--encre);
  outline-offset: 3px;
}

.bubble-camera {
  position: absolute;
  right: -6px;
  bottom: -6px;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--encre);
  color: var(--sur-bouton);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 0 0 2px var(--surface);
  transition: transform 0.15s;
}

.bubble-editable:not(:disabled):hover .bubble-camera {
  transform: scale(1.1);
}

/* Infobulle : le nom des musiciens qui ont donné cette réponse */

/* Le formulaire apporte déjà son fond blanc et ses marges. */

@media (max-width: 768px) {
  .group-header h1 {
    font-size: 2rem;
  }
}

.group-titre {
  min-width: 0;
}

.group-titre p {
  margin: 4px 0 0;
  color: var(--texte-doux);
  overflow-wrap: anywhere;
  white-space: pre-line;
}
</style>
