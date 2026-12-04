<!--
  Contenu de la pastille d'un groupe : sa photo s'il en a une, sinon son initiale.
  À placer dans l'élément qui donne la taille, la forme et la couleur de la pastille.
-->
<template>
  <img v-if="src" class="photo-groupe" :src="src" :alt="alt" />
  <template v-else>{{ initiale(nom) }}</template>
</template>

<script setup>
import { computed } from 'vue'
import { usePhotoGroupe } from '@/composables/photoGroupe'
import { initiale } from '@/stores/groupes'

const props = defineProps({
  nom: { type: String, default: '' },
  url: { type: String, default: null },
  // Une image locale (aperçu avant envoi) passe avant la photo enregistrée.
  apercu: { type: String, default: null },
})

const enregistree = usePhotoGroupe(() => props.url)
const src = computed(() => props.apercu || enregistree.value)
const alt = computed(() => (props.nom ? `Photo de ${props.nom}` : 'Photo du groupe'))
</script>

<style scoped>
.photo-groupe {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: inherit;
}
</style>
