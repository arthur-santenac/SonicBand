<template>
  <section class="reglage">
    <h2 id="titre-plateforme">Écoute</h2>
    <p class="aide">
      Le lien de cette plateforme s'affiche en premier dans les répertoires. Sans lien, « Chercher »
      y lance la recherche du morceau.
    </p>
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <div class="rangee" role="group" aria-labelledby="titre-plateforme">
      <button
        v-for="p in PLATEFORMES"
        :key="p.id"
        type="button"
        class="bouton"
        :aria-pressed="actuelle === p.id"
        :disabled="enCours"
        @click="choisir(p.id)"
      >
        {{ p.libelle }}
      </button>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'
import { PLATEFORMES } from '@/utils/musique'

const auth = useAuthStore()
const { enCours, erreur, lancer } = useAction()
const actuelle = computed(() => auth.user?.plateforme_musique ?? 'youtube')

const choisir = (plateforme) =>
  lancer(async () => {
    auth.user = await authApi.choisirPlateforme(auth.token, plateforme)
  })
</script>
