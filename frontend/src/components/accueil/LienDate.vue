<!-- Lien vers un évènement du tableau de bord : titre, groupe, date et horaire. -->
<template>
  <RouterLink class="lien-date" :to="lienEvenement(date, date)">
    <strong>{{ titreEvenement(date) }}</strong>
    <span>{{ date.nom_grp }} · {{ libelleJours(date) }} · {{ libelleHoraire(date) }}</span>
  </RouterLink>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import { lienEvenement } from '@/utils/adresses'
import { libelleHoraire, libelleJours, titreEvenement } from '@/utils/evenements'

defineProps({ date: { type: Object, required: true } })
</script>

<style scoped>
.lien-date {
  display: grid;
  min-width: 0;
  color: var(--texte);
  font-size: 0.9rem;
  text-decoration: none;
}

.lien-date span {
  color: var(--texte-doux);
  font-size: 0.82rem;
}

.lien-date:hover strong {
  text-decoration: underline;
}
</style>
