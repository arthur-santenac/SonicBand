// Appels à l'API des comptes : inscription, connexion et profil (voir backend/auth.py).
import { apiFetch } from '@/services/api'

export const authApi = {
  inscrire: (nom, email, motDePasse) =>
    apiFetch('/api/auth/register', {
      method: 'POST',
      body: { nom, email, mot_de_passe: motDePasse },
    }),
  connecter: (email, motDePasse) =>
    apiFetch('/api/auth/login', { method: 'POST', body: { email, mot_de_passe: motDePasse } }),
  moi: (token) => apiFetch('/api/auth/me', { token }),
}
