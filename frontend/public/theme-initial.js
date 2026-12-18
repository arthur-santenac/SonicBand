// Avant le premier affichage, pour éviter un flash blanc (voir src/composables/useTheme.js).
// Fichier à part et non script dans index.html : la CSP (nginx.conf) interdit les scripts inline.
try {
  const choix = localStorage.getItem('sonicband_theme')
  const systeme = matchMedia('(prefers-color-scheme: dark)').matches
  if (choix === 'sombre' || (choix !== 'clair' && systeme)) {
    document.documentElement.dataset.theme = 'sombre'
  }
} catch {
  // Stockage refusé par le navigateur : le thème clair s'affiche, useTheme prend le relais.
}
