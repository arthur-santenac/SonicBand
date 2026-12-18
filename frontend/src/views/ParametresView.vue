<template>
  <AppLayout>
    <main class="main-content">
      <h1>Paramètres</h1>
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
  flex: 1;
  min-width: 0;
  max-width: 720px;
}

h1 {
  font-size: 2rem;
  margin: 0;
  font-weight: 700;
  color: var(--texte-fort);
  letter-spacing: -0.5px;
}

.subtitle {
  margin: 4px 0 24px;
  color: var(--texte-doux);
  overflow-wrap: anywhere;
}
</style>
