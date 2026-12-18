// Thème de l'application : clair, sombre, ou celui de l'appareil (auto).
//
//   const { choix, sombre } = useTheme()
//   choix.value = 'sombre'   // appliqué tout de suite et retenu dans ce navigateur
//
// Les couleurs sont dans assets/main.css. public/theme-initial.js applique le même choix avant le
// premier affichage.
import { computed, ref, watch } from 'vue'

const CLE = 'sonicband_theme'
export const THEMES = [
  { id: 'auto', libelle: "Comme l'appareil" },
  { id: 'clair', libelle: 'Clair' },
  { id: 'sombre', libelle: 'Sombre' },
]

function lire() {
  try {
    const valeur = localStorage.getItem(CLE)
    return THEMES.some((t) => t.id === valeur) ? valeur : 'auto'
  } catch {
    return 'auto'
  }
}

const choix = ref(lire())
const media = globalThis.matchMedia?.('(prefers-color-scheme: dark)')
const systemeSombre = ref(media?.matches ?? false)
media?.addEventListener('change', (e) => (systemeSombre.value = e.matches))

const sombre = computed(
  () => choix.value === 'sombre' || (choix.value === 'auto' && systemeSombre.value),
)

watch(
  sombre,
  (estSombre) => (document.documentElement.dataset.theme = estSombre ? 'sombre' : 'clair'),
  { immediate: true, flush: 'sync' },
)
watch(
  choix,
  (valeur) => {
    try {
      localStorage.setItem(CLE, valeur)
    } catch {
      // stockage indisponible : le choix vaut pour cette visite
    }
  },
  { flush: 'sync' },
)

export function useTheme() {
  return { choix, sombre }
}
