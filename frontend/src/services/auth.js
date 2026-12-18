// Appels à l'API des comptes : inscription, connexion, mot de passe oublié et profil
// (voir backend/auth.py et backend/comptes.py).
import { apiFetch } from '@/services/api'

export const authApi = {
  // Aucun compte n'est encore créé : renvoie { email, jeton_demande }. Le code envoyé à
  // l'adresse ne sert qu'avec ce jeton, que seul le demandeur connaît : un tiers qui refait
  // une demande pour la même adresse ne peut pas imposer son mot de passe.
  inscrire: (nom, email, motDePasse) =>
    apiFetch('/api/auth/register', {
      method: 'POST',
      body: { nom, email, mot_de_passe: motDePasse },
    }),
  validerInscription: ({ email, jeton_demande }, code) =>
    apiFetch('/api/auth/register/code', {
      method: 'POST',
      body: { email, code, jeton_demande },
    }),
  renvoyerCodeInscription: ({ email, jeton_demande }) =>
    apiFetch('/api/auth/register/renvoyer', { method: 'POST', body: { email, jeton_demande } }),
  connecter: (email, motDePasse) =>
    apiFetch('/api/auth/login', { method: 'POST', body: { email, mot_de_passe: motDePasse } }),
  options: () => apiFetch('/api/auth/options'),
  connecterGoogle: (credential) =>
    apiFetch('/api/auth/google', { method: 'POST', body: { credential } }),
  lierGoogle: (token, credential, motDePasse) =>
    apiFetch('/api/auth/google/lier', {
      method: 'POST',
      token,
      body: { credential, mot_de_passe: motDePasse },
    }),
  delierGoogle: (token) => apiFetch('/api/auth/google', { method: 'DELETE', token }),
  connecterAvecCode: (jetonCode, code) =>
    apiFetch('/api/auth/login/code', {
      method: 'POST',
      body: { jeton_code: jetonCode, code },
    }),
  renvoyerCode: (jetonCode) =>
    apiFetch('/api/auth/login/code/renvoyer', {
      method: 'POST',
      body: { jeton_code: jetonCode },
    }),
  demanderCodeDoubleAuth: (token) =>
    apiFetch('/api/auth/double-auth/code', { method: 'POST', token }),
  reglerDoubleAuth: (token, active, code) =>
    apiFetch('/api/auth/double-auth', { method: 'PUT', token, body: { active, code } }),
  changerMotDePasse: (token, actuel, nouveau) =>
    apiFetch('/api/auth/mot-de-passe', { method: 'PUT', token, body: { actuel, nouveau } }),
  // `preuve` : { mot_de_passe } ou, pour un compte sans mot de passe, { credential } (Google).
  supprimerCompte: (token, preuve) =>
    apiFetch('/api/auth/compte/supprimer', { method: 'POST', token, body: preuve }),
  // `plateforme` : youtube, spotify, apple, ou null (YouTube).
  choisirPlateforme: (token, plateforme) =>
    apiFetch('/api/auth/plateforme', { method: 'PUT', token, body: { plateforme } }),
  changerNom: (token, nom) => apiFetch('/api/auth/nom', { method: 'PUT', token, body: { nom } }),
  demanderCodeVerification: (token) =>
    apiFetch('/api/auth/verification/code', { method: 'POST', token }),
  verifierAdresse: (token, code) =>
    apiFetch('/api/auth/verification', { method: 'PUT', token, body: { code } }),
  demanderCodeRappels: (token) => apiFetch('/api/auth/rappels/code', { method: 'POST', token }),
  // `code` : demandé seulement pour activer.
  reglerRappels: (token, rappelsEmail, code = null) =>
    apiFetch('/api/auth/rappels', {
      method: 'PUT',
      token,
      body: { rappels_email: rappelsEmail, code },
    }),
  oublierMotDePasse: (email) =>
    apiFetch('/api/auth/mot-de-passe/oubli', { method: 'POST', body: { email } }),
  reinitialiser: (email, code, motDePasse) =>
    apiFetch('/api/auth/mot-de-passe/reinitialiser', {
      method: 'POST',
      body: { email, code, mot_de_passe: motDePasse },
    }),
  moi: (token) => apiFetch('/api/auth/me', { token }),
}
