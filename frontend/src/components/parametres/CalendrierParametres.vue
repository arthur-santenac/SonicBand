<template>
  <section class="reglage">
    <h2>Calendrier</h2>
    <p class="aide">
      Retrouve dans ton agenda les événements de tes groupes, sauf ceux que tu as refusés.
    </p>
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
    <div class="rangee">
      <button type="button" class="bouton" :disabled="enCours" @click="telecharger">
        Télécharger (.ics)
      </button>
      <button type="button" class="bouton" :disabled="enCours" @click="creer">
        {{ auth.user?.calendrier_lie ? 'Remplacer le lien' : "Créer un lien d'abonnement" }}
      </button>
      <button
        v-if="auth.user?.calendrier_lie"
        type="button"
        class="bouton"
        :disabled="enCours"
        @click="supprimer"
      >
        Supprimer le lien
      </button>
    </div>

    <div v-if="lien" class="lien">
      <label for="lien-calendrier">Ton lien, affiché une seule fois</label>
      <div class="rangee">
        <input
          id="lien-calendrier"
          class="champ"
          readonly
          :value="lien"
          @focus="$event.target.select()"
        />
        <button type="button" class="bouton-plein" @click="copier">
          {{ copie ? 'Copié' : 'Copier' }}
        </button>
      </div>
      <p class="aide">
        Colle-le dans Google Agenda (« À partir de l'URL ») ou Apple Calendrier (« Nouvel abonnement
        »). Garde-le pour toi : il permet de lire ton calendrier sans mot de passe.
      </p>
    </div>
    <p v-else-if="auth.user?.calendrier_lie" class="aide note">
      Un lien d'abonnement est actif. Le remplacer arrête l'ancien.
    </p>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { calendrierApi } from '@/services/calendrier'
import { useAuthStore } from '@/stores/auth'
import { enregistrerFichier } from '@/utils/fichiers'

const auth = useAuthStore()
const { enCours, erreur, lancer } = useAction()
const lien = ref('')
const copie = ref(false)

const telecharger = () =>
  lancer(async () =>
    enregistrerFichier(await calendrierApi.telecharger(auth.token), 'sonicband.ics'),
  )

const creer = () =>
  lancer(async () => {
    lien.value = await calendrierApi.creerLien(auth.token)
    copie.value = false
    auth.user = { ...auth.user, calendrier_lie: true }
  })

const supprimer = () =>
  lancer(async () => {
    await calendrierApi.supprimerLien(auth.token)
    lien.value = ''
    auth.user = { ...auth.user, calendrier_lie: false }
  })

async function copier() {
  try {
    await navigator.clipboard.writeText(lien.value)
    copie.value = true
  } catch {
    erreur.value = 'Copie impossible : sélectionne le lien puis copie-le à la main.'
  }
}
</script>

<style scoped>
.lien {
  margin-top: 16px;
}

.lien label {
  display: block;
  margin-bottom: 6px;
  font-size: 0.9rem;
}

.lien .aide,
.note {
  margin: 12px 0 0;
}
</style>
