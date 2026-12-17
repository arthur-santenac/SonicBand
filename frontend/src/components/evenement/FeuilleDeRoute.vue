<!-- Feuille de route d'un évènement, faite pour être imprimée ou enregistrée en PDF :
     horaires, lieu, présents, infos pratiques, setlist et matériel. -->
<template>
  <div class="feuille">
    <BaseAlerte v-if="erreur" class="no-print">{{ erreur }}</BaseAlerte>

    <section class="card">
      <h2 class="card-title">Horaires</h2>
      <dl>
        <dt>Date</dt>
        <dd>{{ libelleDateLongue(evenement) }}</dd>
        <dt>Horaire</dt>
        <dd>{{ libelleHoraire(evenement) }}</dd>
        <template v-if="evenement.heure_arrivee">
          <dt>Arrivée</dt>
          <dd>{{ libelleHeure(evenement.heure_arrivee) }}</dd>
        </template>
        <template v-if="evenement.lieu">
          <dt>Lieu</dt>
          <dd>{{ evenement.lieu }}</dd>
        </template>
        <dt>Présents</dt>
        <dd>{{ noms(evenement.presents) }}</dd>
        <template v-if="evenement.peut_etre.length">
          <dt>Peut-être</dt>
          <dd>{{ noms(evenement.peut_etre) }}</dd>
        </template>
      </dl>
    </section>

    <section v-if="evenement.infos.length" class="card">
      <h2 class="card-title">Infos pratiques</h2>
      <dl>
        <template v-for="info in evenement.infos" :key="info.id_info">
          <dt>{{ info.titre }}</dt>
          <dd class="texte-libre">{{ info.description || '—' }}</dd>
        </template>
      </dl>
    </section>

    <section class="card">
      <h2 class="card-title">
        Setlist
        <span v-if="setlist.length" class="muted">
          · {{ nbMorceauxTexte(setlist.length) }}{{ total ? ` · ${formatDuree(total)}` : '' }}
        </span>
      </h2>
      <p v-if="chargement" class="muted">Chargement…</p>
      <p v-else-if="setlist.length === 0" class="muted">Aucun morceau.</p>
      <ol v-else class="setlist">
        <li v-for="m in setlist" :key="m.id_song">
          <span>
            <strong>{{ m.titre_song }}</strong>
            <template v-if="m.compositeur"> · {{ m.compositeur }}</template>
          </span>
          <span class="muted">{{ m.duree ? formatDuree(m.duree) : '' }}</span>
        </li>
      </ol>
    </section>

    <section class="card">
      <h2 class="card-title">Matériel</h2>
      <p v-if="chargement" class="muted">Chargement…</p>
      <p v-else-if="materiel.length === 0" class="muted">Aucun matériel prévu.</p>
      <table v-else>
        <thead>
          <tr>
            <th scope="col">Matériel</th>
            <th scope="col">Propriétaire</th>
            <th scope="col">Qui l'apporte</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="m in materiel" :key="m.id_equipement">
            <td>{{ m.nom_equipement }}</td>
            <td>{{ m.proprietaire || '—' }}</td>
            <td>{{ m.apporte_par?.nom_user || 'Personne' }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { evenementsApi } from '@/services/evenements'
import { useAuthStore } from '@/stores/auth'
import { formatDuree } from '@/utils/duree'
import {
  libelleDateLongue,
  libelleHeure,
  libelleHoraire,
  nbMorceauxTexte,
} from '@/utils/evenements'

const props = defineProps({
  idGrp: { type: Number, required: true },
  evenement: { type: Object, required: true },
})

const auth = useAuthStore()
const setlist = ref([])
const materiel = ref([])
const total = computed(() => setlist.value.reduce((s, m) => s + (m.duree ?? 0), 0))
const noms = (musiciens) => musiciens.map((m) => m.nom_user).join(', ') || 'Personne pour le moment'

const { chargement, erreur, charger } = useChargement(
  () => {
    const { id_event } = props.evenement
    return Promise.all([
      evenementsApi.setlist(auth.token, props.idGrp, id_event),
      evenementsApi.materiel(auth.token, props.idGrp, id_event),
    ])
  },
  ([s, m]) => {
    setlist.value = s
    materiel.value = m
  },
)

watch(
  () => props.evenement.id_event,
  () => charger(),
  { immediate: true },
)
useTempsReel(() => charger({ silencieux: true }), { idGrp: () => props.idGrp })
</script>

<style scoped>
.feuille {
  display: grid;
  gap: 20px;
  max-width: 820px;
}

dl {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 8px 20px;
  margin: 0;
}

dt {
  color: var(--texte-doux);
  font-weight: 600;
}

dd {
  margin: 0;
  color: var(--texte);
}

.texte-libre {
  white-space: pre-line;
  overflow-wrap: anywhere;
}

.setlist {
  display: grid;
  gap: 6px;
  margin: 0;
  padding-left: 24px;
}

.setlist li span:first-child {
  margin-right: 12px;
}

.setlist li {
  color: var(--texte);
}

.setlist li > .muted {
  float: right;
  font-variant-numeric: tabular-nums;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.92rem;
}

th,
td {
  padding: 8px 6px;
  border-bottom: 1px solid var(--bord-doux);
  color: var(--texte);
  text-align: left;
}

th {
  color: var(--texte-doux);
  font-weight: 600;
}

@media print {
  .feuille {
    gap: 12px;
    max-width: none;
  }

  .card {
    break-inside: avoid;
  }
}
</style>
