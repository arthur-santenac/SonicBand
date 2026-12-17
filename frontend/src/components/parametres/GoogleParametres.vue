<template>
  <section v-if="options.google_client_id || lie" class="reglage">
    <h2>Compte Google</h2>
    <p class="aide">
      {{
        lie
          ? 'Relié : tu peux te connecter avec le bouton Google, sans code supplémentaire.'
          : 'Relie ton compte Google pour te connecter sans mot de passe.'
      }}
    </p>
    <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>

    <template v-if="lie">
      <button v-if="aMotDePasse" type="button" class="bouton" :disabled="enCours" @click="delier">
        Ne plus utiliser Google
      </button>
      <p v-else class="aide">
        Ton compte n'a pas de mot de passe. Pour en choisir un, déconnecte-toi puis utilise « Mot de
        passe oublié ».
      </p>
    </template>
    <div v-else class="rangee">
      <div class="field">
        <label for="mdp-google">Confirme d'abord ton mot de passe SonicBand</label>
        <input
          id="mdp-google"
          v-model="motDePasse"
          type="password"
          autocomplete="current-password"
        />
      </div>
      <BoutonGoogle
        v-if="motDePasse"
        :client-id="options.google_client_id"
        texte="continue_with"
        @jeton="lier"
      />
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import BoutonGoogle from '@/components/BoutonGoogle.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useOptionsServeur } from '@/composables/useOptionsServeur'
import { authApi } from '@/services/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const options = useOptionsServeur()
const lie = computed(() => Boolean(auth.user?.google_lie))
const aMotDePasse = computed(() => Boolean(auth.user?.a_mot_de_passe))
const { enCours, erreur, lancer } = useAction()
const motDePasse = ref('')

const lier = (jeton) =>
  lancer(async () => {
    auth.user = await authApi.lierGoogle(auth.token, jeton, motDePasse.value)
    motDePasse.value = ''
  })

const delier = () =>
  lancer(async () => {
    await authApi.delierGoogle(auth.token)
    auth.user = { ...auth.user, google_lie: false }
  })
</script>
