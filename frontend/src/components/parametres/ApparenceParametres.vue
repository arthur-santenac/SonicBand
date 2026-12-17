<template>
  <section class="reglage">
    <h2 id="titre-apparence">Apparence</h2>
    <p class="aide">Ce choix est retenu sur cet appareil.</p>
    <div class="rangee" role="group" aria-labelledby="titre-apparence">
      <button
        v-for="t in THEMES"
        :key="t.id"
        type="button"
        class="bouton"
        :aria-pressed="choix === t.id"
        @click="choix = t.id"
      >
        {{ t.libelle }}
      </button>
    </div>
  </section>
</template>

<script setup>
import { THEMES, useTheme } from '@/composables/useTheme'

const { choix } = useTheme()
</script>
