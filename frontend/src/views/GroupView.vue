<template>
  <AppLayout>
    <template #header-center>
      <NavigationGroupe
        :segment-grp="route.params.groupe"
        :active-tab="activeTab"
        @select="activeTab = $event"
      />
    </template>

    <!-- Contenu principal -->
    <main class="main-content" v-if="groupe">
      <EnTeteGroupe :groupe="groupe" :est-admin="estAdmin" />

      <!-- Onglet Membres : inviter et retirer des musiciens, quitter ou supprimer le groupe -->
      <section v-if="activeTab === 'membres'" class="members-section">
        <h2 class="section-title">Membres</h2>
        <MembresGroupe
          :code-grp="groupe.code_grp"
          :mon-role="groupe.mon_role"
          @admins="nbAdmins = $event"
        />
        <h2 class="section-title section-gap">Le groupe</h2>
        <ActionsGroupe
          :id-grp="groupe.id_grp"
          :code-grp="groupe.code_grp"
          :nom-groupe="groupe.nom_grp"
          :description="groupe.description_grp"
          :url-photo="groupe.url_photo"
          :mon-role="groupe.mon_role"
          :nb-admins="nbAdmins"
        />
      </section>

      <RepertoireGroupe v-else-if="activeTab === 'repertoires'" :code-grp="groupe.code_grp" />

      <ActiviteGroupe v-else-if="activeTab === 'activite'" :code-grp="groupe.code_grp" />

      <KeepAlive>
        <ApercuGroupe v-if="activeTab === 'apercu'" :groupe="groupe" :est-admin="estAdmin" />
      </KeepAlive>
    </main>

    <main class="main-content" v-else-if="!store.charge">
      <p class="empty-state">{{ store.erreur || 'Chargement…' }}</p>
    </main>

    <!-- Groupe introuvable -->
    <main class="main-content" v-else>
      <h1 class="not-found-title">Groupe introuvable</h1>
      <p class="empty-state">
        Ce groupe n'existe pas ou tu n'en fais pas partie.
        <RouterLink to="/home">Retour à l'accueil</RouterLink>
      </p>
    </main>
  </AppLayout>
</template>

<script setup>
import { ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'
import NavigationGroupe from '@/components/NavigationGroupe.vue'
import ActionsGroupe from '@/components/ActionsGroupe.vue'
import ActiviteGroupe from '@/components/groupe/ActiviteGroupe.vue'
import ApercuGroupe from '@/components/groupe/ApercuGroupe.vue'
import EnTeteGroupe from '@/components/groupe/EnTeteGroupe.vue'
import MembresGroupe from '@/components/MembresGroupe.vue'
import RepertoireGroupe from '@/components/RepertoireGroupe.vue'
import { useGroupeCourant } from '@/composables/useGroupeCourant'
import { useGroupesStore } from '@/stores/groupes'

const route = useRoute()
const store = useGroupesStore()
const { codeGrp, groupe, estAdmin } = useGroupeCourant()

const nbAdmins = ref(null)

const activeTab = ref('apercu')
watch(
  () => [codeGrp.value, route.query.tab],
  () => {
    const tab = route.query.tab
    activeTab.value = ['apercu', 'repertoires', 'membres', 'activite'].includes(tab)
      ? tab
      : 'apercu'
  },
  { immediate: true },
)
</script>

<style scoped>
.main-content {
  flex: 1;
  min-width: 0;
}

.members-section {
  max-width: 720px;
}

.section-title {
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--texte-fort);
  margin: 0 0 16px 0;
}

.empty-state {
  color: var(--texte-doux);
  font-size: 0.95rem;
}

.empty-state a {
  color: var(--texte);
  font-weight: 600;
}

.not-found-title {
  font-size: 2rem;
  margin: 0 0 8px 0;
  color: var(--texte-fort);
}

.section-gap {
  margin-top: 32px;
}
</style>
