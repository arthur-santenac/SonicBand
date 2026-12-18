import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import { useAuthStore } from '@/stores/auth'
import { codeDe } from '@/utils/adresses'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'login',
      component: LoginView,
      meta: { guestOnly: true },
    },
    {
      path: '/home',
      name: 'home',
      component: HomeView,
      meta: { requiresAuth: true },
    },
    {
      path: '/groups/new',
      name: 'create-group',
      component: () => import('../views/CreateGroupView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/groups/:groupe/musiciens',
      name: 'group-musicians',
      component: () => import('../views/CreateGroupView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/groups/:groupe',
      name: 'group',
      component: () => import('../views/GroupView.vue'),
      meta: { requiresAuth: true },
    },
    {
      // Pages d'un évènement : infos pratiques, setlist et matériel.
      path: '/groups/:groupe/evenements/:evenement/:section(infos|setlist|materiel|feuille)',
      name: 'event',
      component: () => import('../views/EvenementView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/groups/:groupe/equipment',
      name: 'group-equipment',
      component: () => import('../views/EquipementView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/groups/:groupe/disponibilites',
      name: 'group-dispos',
      component: () => import('../views/DisponibilitesView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/disponibilites',
      name: 'my-dispos',
      component: () => import('../views/MesDisponibilitesView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/parametres',
      name: 'settings',
      component: () => import('../views/ParametresView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/register',
      name: 'register',
      component: RegisterView,
      meta: { guestOnly: true },
    },
    {
      path: '/mot-de-passe-oublie',
      name: 'forgotten-password',
      component: () => import('../views/MotDePasseOublieView.vue'),
      meta: { guestOnly: true },
    },
    {
      path: '/:chemin(.*)*',
      name: 'introuvable',
      component: () => import('../views/IntrouvableView.vue'),
      meta: { requiresAuth: true },
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  if (auth.isAuthenticated && !auth.user) {
    try {
      await auth.fetchMe()
    } catch {
      // serveur injoignable : on garde le jeton et on laisse la page se charger
    }
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) return { name: 'login' }
  if (to.meta.guestOnly && auth.isAuthenticated) return { name: 'home' }

  // Adresse sans code valide (/groups/abc, ancien lien /groups/1…) : page introuvable,
  // sans changer l'adresse affichée.
  const valide = ['groupe', 'evenement'].every(
    (p) => to.params[p] === undefined || codeDe(to.params[p]),
  )
  if (!valide) {
    const chemin = to.path.split('/').filter(Boolean).map(decodeURIComponent)
    return { name: 'introuvable', params: { chemin }, query: to.query, hash: to.hash }
  }
})

export default router
