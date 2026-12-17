<!-- Rappels d'évènements : un clic ouvre l'aperçu pour répondre, ou les infos pratiques. -->
<template>
  <ul class="notifications">
    <li v-for="n in notifications" :key="n.id_notif">
      <RouterLink :to="destination(n)" :class="{ nouvelle: !n.lue }" @click="emit('ouvrir')">
        <strong>{{ TITRES[n.type] }}</strong>
        <span>{{ n.titre }} · {{ libelleDateLongue(n) }} · {{ n.nom_grp }}</span>
      </RouterLink>
    </li>
  </ul>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import { libelleDateLongue } from '@/utils/evenements'

const TITRES = {
  sans_reponse: "C'est bientôt : dis si tu viens",
  relance: 'On attend ta réponse',
  veille: "C'est demain",
}

defineProps({ notifications: { type: Array, required: true } })
const emit = defineEmits(['ouvrir'])

function destination(n) {
  if (n.type !== 'veille') return { name: 'group', params: { id: n.id_grp } }
  const params = { id: n.id_grp, idEvent: n.id_event, section: 'infos' }
  return { name: 'event', params }
}
</script>

<style scoped>
.notifications {
  display: grid;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

a {
  display: grid;
  gap: 2px;
  padding: 12px 16px;
  border: 1px solid var(--bord-pale);
  border-radius: 14px;
  color: var(--texte);
  text-decoration: none;
}

a:hover {
  border-color: var(--bord-fort);
}

.nouvelle {
  background: var(--bleu-pale);
  border-color: var(--bleu-bord);
}

strong {
  color: var(--texte-fort);
}

span {
  font-size: 0.88rem;
}
</style>
