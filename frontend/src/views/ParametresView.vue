<template>
  <AppLayout>
    <template #aide>
      <li>
        <strong>Compte</strong> : ton nom est celui que voient tes groupes ; changer de mot de passe
        déconnecte tes autres appareils.
      </li>
      <li>
        <strong>Préférences</strong> : le thème vaut pour cet appareil ; la plateforme d'écoute
        s'affiche en premier dans les répertoires.
      </li>
      <li>
        <strong>Rappels et calendrier</strong> : rappel trois jours avant si tu n'as pas répondu, la
        veille si tu viens ; l'abonnement se met à jour seul, le fichier .ics est une copie figée.
      </li>
    </template>
    <main class="main-content">
      <h1 class="titre-page">Paramètres</h1>
      <p class="subtitle">{{ auth.user?.nom_user }} · {{ auth.user?.email_user }}</p>
      <NomParametres />
      <VerificationParametres v-if="options.courriel" />
      <MotDePasseParametres />
      <ApparenceParametres />
      <PlateformeParametres />
      <RappelsParametres />
      <CalendrierParametres />
      <DoubleAuthParametres v-if="auth.user?.a_mot_de_passe" />
      <GoogleParametres />
      <SupprimerCompteParametres />
    </main>
  </AppLayout>
</template>

<script setup>
import AppLayout from '@/components/AppLayout.vue'
import ApparenceParametres from '@/components/parametres/ApparenceParametres.vue'
import CalendrierParametres from '@/components/parametres/CalendrierParametres.vue'
import DoubleAuthParametres from '@/components/parametres/DoubleAuthParametres.vue'
import GoogleParametres from '@/components/parametres/GoogleParametres.vue'
import MotDePasseParametres from '@/components/parametres/MotDePasseParametres.vue'
import NomParametres from '@/components/parametres/NomParametres.vue'
import PlateformeParametres from '@/components/parametres/PlateformeParametres.vue'
import RappelsParametres from '@/components/parametres/RappelsParametres.vue'
import SupprimerCompteParametres from '@/components/parametres/SupprimerCompteParametres.vue'
import VerificationParametres from '@/components/parametres/VerificationParametres.vue'
import { useOptionsServeur } from '@/composables/useOptionsServeur'
import { useAuthStore } from '@/stores/auth'
import '@/assets/parametres.css'

const auth = useAuthStore()
const options = useOptionsServeur()
</script>

<style scoped>
.main-content {
  max-width: 720px;
}

.subtitle {
  margin: 4px 0 24px;
  color: var(--texte-doux);
  overflow-wrap: anywhere;
}
</style>
