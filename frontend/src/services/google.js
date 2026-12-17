// Script de Google Identity Services, chargé seulement quand le bouton est affiché.
const ADRESSE = 'https://accounts.google.com/gsi/client'
let chargement = null

export function chargerGoogle() {
  chargement ??= new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = ADRESSE
    script.async = true
    script.onload = () => resolve(window.google.accounts.id)
    script.onerror = () => {
      chargement = null // permet un nouvel essai à la prochaine page
      script.remove()
      reject(new Error('Google est injoignable.'))
    }
    document.head.append(script)
  })
  return chargement
}
