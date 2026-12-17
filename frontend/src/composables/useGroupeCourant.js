// Groupe désigné par l'URL (/groups/:id…), suivi quand on passe d'un groupe à l'autre.
// `groupe` est null tant que mes groupes ne sont pas chargés, ou si je n'en fais pas partie.
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useGroupesStore } from '@/stores/groupes'

export function useGroupeCourant() {
  const route = useRoute()
  const store = useGroupesStore()

  const idGrp = computed(() => Number(route.params.id))
  const groupe = computed(() => store.groupes.find((g) => g.id_grp === idGrp.value) ?? null)
  const estAdmin = computed(() => groupe.value?.mon_role === 'admin')

  return { idGrp, groupe, estAdmin }
}
