<template>
  <AppLayout>
    <template #header-center>
      <NavigationGroupe
        :segment-grp="route.params.groupe"
        :active-tab="activeTab"
        @select="activeTab = $event"
      />
    </template>

    <template v-if="groupe" #aide>
      <template v-if="activeTab === 'apercu'">
        <li>
          <strong>Répondre</strong> : « Je viens » ou « Je ne peux pas », avec un commentaire.
        </li>
        <li>
          <strong>Préparer</strong> : ouvre une date pour ses infos, sa setlist et le matériel.
        </li>
        <li><strong>Admins</strong> : eux seuls créent, modifient et suppriment les évènements.</li>
      </template>
      <template v-else-if="activeTab === 'repertoires'">
        <li>
          <strong>Un répertoire par style</strong>, avec ses morceaux, liens et pièces jointes.
        </li>
        <li>
          <strong>Tous les membres</strong> ajoutent, modifient et retirent des morceaux (« ⋯ »).
        </li>
        <li>
          <strong>Réutiliser</strong> : en tapant un titre, ceux des autres répertoires sont
          proposés.
        </li>
      </template>
      <template v-else-if="activeTab === 'membres'">
        <li>
          <strong>Admins</strong> : ils invitent par e-mail, retirent des membres, gèrent le groupe.
        </li>
        <li>
          <strong>Rôles de musicien</strong> (chant, batterie…) : des étiquettes, sans droits.
        </li>
        <li><strong>Quitter</strong> : ouvert à tous ; à un admin s'il reste un autre admin.</li>
      </template>
      <template v-else>
        <li><strong>Qui a fait quoi</strong> dans le groupe ces 90 derniers jours.</li>
        <li><strong>Sans les réponses ni les disponibilités</strong>, qui n'y figurent pas.</li>
      </template>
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
      <p v-if="store.erreur" class="empty-state">{{ store.erreur }}</p>
      <SqueletteChargement v-else :lignes="3" :hauteur="84" />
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
import SqueletteChargement from '@/components/ui/SqueletteChargement.vue'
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
.members-section {
  max-width: 720px;
}

.empty-state {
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
