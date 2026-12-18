<template>
  <AppLayout>
    <template #aide>
      <li>Nom affiché : c'est le nom que voient les membres de tes groupes.</li>
      <li>Mot de passe : le changer déconnecte tes autres appareils.</li>
      <li>Apparence : le thème choisi est retenu sur cet appareil seulement.</li>
      <li>
        Écoute : le lien de cette plateforme s'affiche en premier dans les répertoires. Sans lien, «
        Chercher » y lance la recherche du morceau.
      </li>
      <li>
        Rappels : trois jours avant un évènement si tu n'as pas répondu, et la veille si tu viens,
        dans ta boîte de réception et, si tu le demandes, par e-mail.
      </li>
      <li>
        Calendrier : les évènements de tous tes groupes, sauf ceux que tu as refusés. Le fichier
        .ics est une copie figée ; le lien d'abonnement se met à jour tout seul dans ton agenda.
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
