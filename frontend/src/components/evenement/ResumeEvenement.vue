<!-- Colonne de droite des infos pratiques : résumé de l'évènement et liens vers les autres pages. -->
<template>
  <aside class="ev-col">
    <section class="card resume">
      <h2 class="card-title">{{ libelleType(evenement.type, evenement.titre) }}</h2>
      <dl class="infos">
        <dt>Date</dt>
        <dd>{{ libelleDateLongue(evenement) }}</dd>
        <dt>Horaires</dt>
        <dd>{{ libelleHoraire(evenement) }}</dd>
        <template v-if="evenement.heure_arrivee">
          <dt>Arrivée</dt>
          <dd>{{ libelleHeure(evenement.heure_arrivee) }}</dd>
        </template>
        <dt>Lieu</dt>
        <dd>{{ evenement.lieu || 'À préciser' }}</dd>
        <dt>Présents</dt>
        <dd>
          {{ evenement.presents.length }}/{{ nbMusiciens(evenement) }}
          <span v-if="evenement.presents.length" class="muted">
            ({{ listeNoms(evenement.presents) }})
          </span>
        </dd>
      </dl>
    </section>
    <section class="card liens">
      <RouterLink :to="{ name: 'event', params: { ...route.params, section: 'setlist' } }">
        <strong>Setlist</strong>
        <span>{{ nbMorceauxTexte(evenement.nb_morceaux) }} ›</span>
      </RouterLink>
      <RouterLink :to="{ name: 'event', params: { ...route.params, section: 'materiel' } }">
        <strong>Matériel</strong>
        <span
          >{{ evenement.nb_equipements }} prévu{{ evenement.nb_equipements > 1 ? 's' : '' }} ›</span
        >
      </RouterLink>
    </section>
  </aside>
</template>

<script setup>
import { RouterLink, useRoute } from 'vue-router'
import {
  libelleDateLongue,
  libelleHeure,
  libelleHoraire,
  libelleType,
  listeNoms,
  nbMorceauxTexte,
  nbMusiciens,
} from '@/utils/evenements'

defineProps({
  evenement: { type: Object, required: true },
})

const route = useRoute()
</script>

<style scoped>
.liens {
  display: flex;
  flex-direction: column;
  padding: 8px 22px;
}

.liens a {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  color: var(--texte);
  text-decoration: none;
  font-size: 0.92rem;
}

.liens a + a {
  border-top: 1px solid var(--bord-pale);
}

.liens span {
  color: var(--texte-doux);
}

.liens a:hover strong {
  text-decoration: underline;
}
</style>
