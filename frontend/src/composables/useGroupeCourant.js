// Groupe désigné par l'URL (/groups/<nom>-<code>…), suivi quand on passe d'un groupe à l'autre.
// `groupe` est null tant que mes groupes ne sont pas chargés, ou si je n'en fais pas partie.
// Si le nom de l'adresse n'est plus le bon (groupe renommé), l'adresse est corrigée.
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useGroupesStore } from '@/stores/groupes'
import { codeDe, segmentGroupe } from '@/utils/adresses'

export function useGroupeCourant() {
  const route = useRoute()
  const router = useRouter()
  const store = useGroupesStore()

  const codeGrp = computed(() => codeDe(route.params.groupe))
  const groupe = computed(
    () => (codeGrp.value && store.groupes.find((g) => g.code_grp === codeGrp.value)) ?? null,
  )
  const estAdmin = computed(() => groupe.value?.mon_role === 'admin')

  watch(
    () => [groupe.value && segmentGroupe(groupe.value), route.params.groupe],
    ([attendu, actuel]) => {
      if (!attendu || actuel === undefined || attendu === actuel) return
      router.replace({
        name: route.name,
        params: { ...route.params, groupe: attendu },
        query: route.query,
        hash: route.hash,
      })
    },
    { immediate: true },
  )

  return { codeGrp, groupe, estAdmin }
}
