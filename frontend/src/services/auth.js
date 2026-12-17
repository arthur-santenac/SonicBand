// Appels à l'API des comptes : inscription, connexion, mot de passe oublié et profil
// (voir backend/auth.py et backend/comptes.py).
import { apiFetch } from '@/services/api'

export const authApi = {
  inscrire: (nom, email, motDePasse) =>
    apiFetch('/api/auth/register', {
      method: 'POST',
      body: { nom, email, mot_de_passe: motDePasse },
    }),
  connecter: (email, motDePasse) =>
    apiFetch('/api/auth/login', { method: 'POST', body: { email, mot_de_passe: motDePasse } }),
  oublierMotDePasse: (email) =>
    apiFetch('/api/auth/mot-de-passe/oubli', { method: 'POST', body: { email } }),
  reinitialiser: (email, code, motDePasse) =>
    apiFetch('/api/auth/mot-de-passe/reinitialiser', {
      method: 'POST',
      body: { email, code, mot_de_passe: motDePasse },
    }),
  moi: (token) => apiFetch('/api/auth/me', { token }),
}
