<template>
  <section class="reglage">
    <h2>Nom affiché</h2>
    <p class="aide">C'est le nom que voient les membres de tes groupes.</p>
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <BaseAlerte v-else-if="enregistre && inchange" type="succes">Nom enregistré.</BaseAlerte>
    <form class="rangee" @submit.prevent="enregistrer">
      <input
        id="nom-affiche"
        v-model="nom"
        class="champ"
        maxlength="255"
        autocomplete="nickname"
        aria-label="Nom affiché"
      />
      <button type="submit" class="bouton-plein" :disabled="enCours || !nom.trim() || inchange">
        Enregistrer
      </button>
    </form>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const { enCours, erreur, lancer } = useAction()
const nom = ref('')
const enregistre = ref(false)
const inchange = computed(() => nom.value.trim() === auth.user?.nom_user)

// Le compte peut arriver après le premier affichage.
watch(
  () => auth.user?.nom_user,
  (actuel) => (nom.value = actuel ?? ''),
  { immediate: true },
)

const enregistrer = () =>
  lancer(async () => {
    enregistre.value = false
    auth.user = await authApi.changerNom(auth.token, nom.value.trim())
    enregistre.value = true
  })
</script>

<style scoped>
.alerte {
  margin-bottom: 12px;
}
</style>
