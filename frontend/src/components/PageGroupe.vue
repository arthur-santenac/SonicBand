<!--
  Mise en page des pages d'un groupe qui ont leur propre adresse (dispos, équipement,
  évènement) : les autres onglets ramènent à la page du groupe.
-->
<template>
  <AppLayout>
    <template #header-center>
      <NavigationGroupe
        :segment-grp="route.params.groupe"
        :active-tab="onglet"
        @select="allerOnglet"
      />
    </template>
    <template v-if="$slots.aide" #aide>
      <slot name="aide"></slot>
    </template>
    <slot></slot>
  </AppLayout>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'
import NavigationGroupe from '@/components/NavigationGroupe.vue'

defineProps({
  // Onglet affiché comme actif (voir TABS dans NavigationGroupe).
  onglet: { type: String, required: true },
})

const route = useRoute()
const router = useRouter()
function allerOnglet(tab) {
  router.push({ name: 'group', params: { groupe: route.params.groupe }, query: { tab } })
}
</script>
