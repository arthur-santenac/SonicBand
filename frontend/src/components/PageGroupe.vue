<!--
  Mise en page des pages d'un groupe qui ont leur propre adresse (dispos, équipement,
  évènement) : les autres onglets ramènent à la page du groupe.
-->
<template>
  <AppLayout>
    <template #header-center>
      <NavigationGroupe :id-grp="idGrp" :active-tab="onglet" @select="allerOnglet" />
    </template>
    <slot></slot>
  </AppLayout>
</template>

<script setup>
import { useRouter } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'
import NavigationGroupe from '@/components/NavigationGroupe.vue'
import { useGroupeCourant } from '@/composables/useGroupeCourant'

defineProps({
  // Onglet affiché comme actif (voir TABS dans NavigationGroupe).
  onglet: { type: String, required: true },
})

const router = useRouter()
const { idGrp } = useGroupeCourant()

function allerOnglet(tab) {
  router.push({ name: 'group', params: { id: idGrp.value }, query: { tab } })
}
</script>
