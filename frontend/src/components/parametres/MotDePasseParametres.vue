<template>
  <section class="reglage">
    <h2>Mot de passe</h2>
    <template v-if="auth.user?.a_mot_de_passe">
      <p class="aide">Tes autres appareils seront déconnectés.</p>
      <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
      <BaseAlerte v-else-if="change" type="succes">Mot de passe changé.</BaseAlerte>
      <form class="mot-de-passe" @submit.prevent="enregistrer">
        <label class="field">
          <span>Mot de passe actuel</span>
          <input
            id="mdp-actuel"
            v-model="actuel"
            class="champ"
            type="password"
            autocomplete="current-password"
            required
          />
        </label>
        <label class="field">
          <span>Nouveau mot de passe (8 caractères au moins)</span>
          <input
            id="mdp-nouveau"
            v-model="nouveau"
            class="champ"
            type="password"
            autocomplete="new-password"
            minlength="8"
            required
          />
        </label>
        <label class="field">
          <span>Confirme le nouveau mot de passe</span>
          <input
            id="mdp-confirmation"
            v-model="confirmation"
            class="champ"
            type="password"
            autocomplete="new-password"
            required
          />
        </label>
        <button type="submit" class="bouton-plein" :disabled="enCours">
          {{ enCours ? 'Enregistrement…' : 'Changer le mot de passe' }}
        </button>
      </form>
    </template>
    <p v-else class="aide">
      Ton compte n'a pas de mot de passe : tu te connectes avec Google. Pour en choisir un,
      déconnecte-toi puis utilise « Mot de passe oublié ».
    </p>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import { useAction } from '@/composables/useAction'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const { enCours, erreur, lancer } = useAction()
const actuel = ref('')
const nouveau = ref('')
const confirmation = ref('')
const change = ref(false)

function enregistrer() {
  change.value = false
  if (nouveau.value !== confirmation.value) {
    erreur.value = 'Les deux nouveaux mots de passe sont différents.'
    return
  }
  lancer(async () => {
    await auth.changerMotDePasse(actuel.value, nouveau.value)
    actuel.value = nouveau.value = confirmation.value = ''
    change.value = true
  })
}
</script>

<style scoped>
.mot-de-passe {
  display: grid;
  gap: 12px;
  max-width: 420px;
}

.field {
  display: grid;
  gap: 6px;
  font-size: 0.88rem;
  color: var(--texte-doux);
}

.mot-de-passe button {
  justify-self: start;
}

.alerte {
  margin-bottom: 12px;
}
</style>
