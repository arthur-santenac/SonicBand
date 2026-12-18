<template>
  <AppLayout>
    <template #aide>
      <li>Tes prochaines dates, tous groupes confondus.</li>
      <li>Les dates où tu dois encore répondre, avec une réponse directe.</li>
      <li>Le matériel que tu dois apporter.</li>
      <li>Les invitations reçues arrivent dans la boîte de réception (la cloche).</li>
      <li>Le « + » de la barre de gauche crée un nouveau groupe, dont tu seras l'admin.</li>
    </template>
    <main class="main-content">
      <header class="content-header">
        <h1>Salut {{ userName }}</h1>
      </header>

      <BaseAlerte v-if="store.erreur">{{ store.erreur }}</BaseAlerte>

      <TableauDeBord v-if="store.groupes.length" />

      <!-- Grille des groupes -->
      <section class="groups-section">
        <div class="groups-grid">
          <RouterLink class="group-card" v-for="group in groups" :key="group.id" :to="group.lien">
            <div class="group-card-header">
              <div class="card-bubble" :class="group.colorClass">
                <PhotoGroupe :nom="group.name" :url="group.photo" />
              </div>
            </div>
            <div class="group-details">
              <h3>{{ group.name }}</h3>
              <p>
                {{ group.membersCount }} musiciens · {{ resumeProchainEvenement(group.prochain) }}
              </p>
            </div>
          </RouterLink>

          <RouterLink :to="{ name: 'create-group' }" class="group-card create-card">
            <div class="create-icon">+</div>
            <h3>Créer un groupe</h3>
            <p class="create-hint">Tu en seras l'administrateur.</p>
          </RouterLink>
        </div>
      </section>
    </main>
  </AppLayout>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import AppLayout from '@/components/AppLayout.vue'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import TableauDeBord from '@/components/accueil/TableauDeBord.vue'
import { useAuthStore } from '@/stores/auth'
import { couleur, useGroupesStore } from '@/stores/groupes'
import { lienGroupe } from '@/utils/adresses'
import { resumeProchainEvenement } from '@/utils/evenements'

const auth = useAuthStore()
const store = useGroupesStore()

const userName = computed(() => auth.user?.nom_user ?? '')

const groups = computed(() =>
  store.groupes.map((g) => ({
    id: g.code_grp,
    lien: lienGroupe(g),
    name: g.nom_grp,
    photo: g.url_photo,
    colorClass: couleur(g.code_grp),
    membersCount: g.nb_membres,
    prochain: g.prochain_evenement,
  })),
)
</script>

<style scoped>
.content-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 40px;
}

.content-header h1 {
  font-size: 2.5rem;
  margin: 0;
  font-weight: 700;
  color: var(--texte-fort);
  letter-spacing: -0.5px;
}

.groups-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 24px;
}

.group-card {
  background: var(--surface);
  border-radius: 20px;
  padding: 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
  cursor: pointer;
  transition:
    transform 0.2s,
    box-shadow 0.2s;
  display: flex;
  flex-direction: column;
  gap: 20px;
  text-decoration: none;
  color: inherit;
}

.group-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.08);
}

.create-card {
  align-items: center;
  justify-content: center;
  text-align: center;
  border: 2px dashed var(--bord-fort);
  background: transparent;
  box-shadow: none;
  min-height: 160px;
}

.create-card:hover {
  border-color: var(--encre);
  background-color: rgba(0, 0, 0, 0.01);
}

.create-icon {
  font-size: 2rem;
  color: var(--texte-doux);
  margin-bottom: 8px;
  font-weight: 300;
}

.create-card h3 {
  color: var(--texte);
  font-weight: 600;
  margin: 0;
}

.create-hint {
  margin: 0;
  font-size: 0.85rem;
  color: var(--texte-doux);
}

.alerte {
  margin-bottom: 16px;
}

.card-bubble {
  width: 56px;
  height: 56px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  font-weight: 700;
  color: #000000;
}

.group-details h3 {
  margin: 0 0 6px 0;
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--texte-fort);
  letter-spacing: -0.3px;
}

.group-details p {
  margin: 0;
  font-size: 0.9rem;
  color: var(--texte-doux);
  font-weight: 400;
}

@media (max-width: 768px) {
  .content-header {
    flex-direction: column;
    gap: 16px;
    margin-bottom: 24px;
  }
  .content-header h1 {
    font-size: 2rem;
  }
}
</style>
