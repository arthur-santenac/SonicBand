// Aide pour les tests de pages : affiche l'application à une adresse, avec le vrai router
// et les vrais stores. Les appels à l'API sont simulés par chaque test (vi.spyOn).
import { createApp } from 'vue'
import { createPinia, setActivePinia } from 'pinia'
import { RouterView } from 'vue-router'
import { vi } from 'vitest'
import router from '@/router'
import { authApi } from '@/services/auth'
import { groupesApi } from '@/services/groupes'
import { notificationsApi } from '@/services/notifications'
import { tableauApi } from '@/services/tableau'
import { useAuthStore } from '@/stores/auth'

export const PAUL = {
  id_user: 1,
  nom_user: 'Paul',
  email_user: 'paul@example.test',
  double_auth: false,
  google_lie: false,
  a_mot_de_passe: true,
  rappels_email: false,
  calendrier_lie: false,
}

export const QUEEN = {
  id_grp: 1,
  code_grp: 'Qn7Rt2Lp9X',
  nom_grp: 'Queen',
  description_grp: null,
  url_photo: null,
  nb_membres: 2,
  mon_role: 'admin',
  prochain_evenement: null,
}

// Adresse de la page de Queen (nom simplifié, puis code public).
export const ADRESSE_QUEEN = '/groups/queen-Qn7Rt2Lp9X'

// Serveur sans e-mail ni Google.
const SANS_OPTION = { courriel: false, google_client_id: null }

// Laisse se terminer les promesses en attente (réponses simulées, navigation, affichage).
export async function attendre() {
  for (let i = 0; i < 5; i++) await new Promise((resolve) => setTimeout(resolve))
}

/**
 * Monte l'application à `adresse`. `connecte: false` pour les pages d'un visiteur.
 * `demonter()` est à appeler à la fin du test.
 */
export async function monterPage(
  adresse,
  {
    connecte = true,
    groupes = [QUEEN],
    invitations = [],
    notifications = [],
    options = SANS_OPTION,
    tableau = { prochaines: [], a_repondre: [], a_apporter: [] },
  } = {},
) {
  localStorage.clear()
  vi.spyOn(authApi, 'moi').mockResolvedValue(PAUL)
  vi.spyOn(authApi, 'options').mockResolvedValue(options)
  vi.spyOn(groupesApi, 'mesGroupes').mockResolvedValue(structuredClone(groupes))
  vi.spyOn(groupesApi, 'mesInvitations').mockResolvedValue(structuredClone(invitations))

  vi.spyOn(notificationsApi, 'lister').mockResolvedValue(structuredClone(notifications))
  vi.spyOn(tableauApi, 'lire').mockResolvedValue(structuredClone(tableau))

  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  if (connecte) {
    auth.token = 'jeton'
    auth.user = PAUL
  }

  const racine = document.createElement('div')
  document.body.append(racine)
  const app = createApp(RouterView)
  app.use(pinia)
  await router.push(adresse)
  app.use(router)
  app.mount(racine)
  await router.isReady()
  await attendre()

  const bouton = (texte) =>
    [...racine.querySelectorAll('button, a')].find((b) => b.textContent.trim().startsWith(texte))

  return {
    racine,
    router,
    auth,
    texte: () => racine.textContent.replace(/\s+/g, ' '),
    bouton,
    async cliquer(cible) {
      const element = typeof cible === 'string' ? bouton(cible) : cible
      if (!element) throw new Error(`Bouton introuvable : ${cible}`)
      element.click()
      await attendre()
    },
    async saisir(selecteur, valeur) {
      const champ = racine.querySelector(selecteur)
      champ.value = valeur
      champ.dispatchEvent(new Event('input'))
      champ.dispatchEvent(new Event('change'))
      await attendre()
    },
    async envoyer(selecteur = 'form') {
      racine.querySelector(selecteur).dispatchEvent(new Event('submit', { cancelable: true }))
      await attendre()
    },
    demonter() {
      app.unmount()
      racine.remove()
    },
  }
}
