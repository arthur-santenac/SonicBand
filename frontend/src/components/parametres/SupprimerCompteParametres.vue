<template>
  <section class="reglage danger">
    <h2>Supprimer mon compte</h2>
    <p class="aide">
      Tes disponibilités, tes réponses et ton matériel seront effacés, ainsi que les groupes dont tu
      es le seul membre. C'est définitif.
    </p>
    <button type="button" class="bouton supprimer" @click="ouvrir">Supprimer mon compte</button>

    <BaseModal
      v-if="ouvert"
      class="supprimer-compte"
      id-titre="titre-suppression-compte"
      @fermer="fermer"
    >
      <h2 id="titre-suppression-compte">Supprimer ton compte ?</h2>
      <form v-if="avecMotDePasse" @submit.prevent="supprimer({ mot_de_passe: motDePasse })">
        <label class="field">
          <span>Confirme avec ton mot de passe</span>
          <input
            id="mdp-suppression"
            v-model="motDePasse"
            class="champ"
            type="password"
            autocomplete="current-password"
            required
          />
        </label>
        <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
        <div class="choix">
          <button type="button" class="bouton" @click="fermer">Annuler</button>
          <button type="submit" class="bouton supprimer-plein" :disabled="enCours || !motDePasse">
            Supprimer définitivement
          </button>
        </div>
      </form>
      <template v-else>
        <p class="aide">Confirme avec ton compte Google.</p>
        <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
        <BoutonGoogle
          v-if="options.google_client_id"
          :client-id="options.google_client_id"
          texte="continue_with"
          @jeton="supprimer({ credential: $event })"
        />
        <div class="choix">
          <button type="button" class="bouton" @click="fermer">Annuler</button>
        </div>
      </template>
    </BaseModal>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import BoutonGoogle from '@/components/BoutonGoogle.vue'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useAction } from '@/composables/useAction'
import { useOptionsServeur } from '@/composables/useOptionsServeur'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const options = useOptionsServeur()
const { enCours, erreur, lancer } = useAction()
const ouvert = ref(false)
const motDePasse = ref('')
const avecMotDePasse = computed(() => Boolean(auth.user?.a_mot_de_passe))

function ouvrir() {
  motDePasse.value = ''
  erreur.value = ''
  ouvert.value = true
}

function fermer() {
  if (!enCours.value) ouvert.value = false
}

const supprimer = (preuve) =>
  lancer(async () => {
    await auth.supprimerCompte(preuve)
    router.push({ name: 'login' })
  })
</script>

<style scoped>
.danger {
  border: 1px solid var(--rouge-bord);
}

.reglage .supprimer {
  border-color: var(--rouge-bord);
  color: var(--rouge);
}

.reglage .supprimer-plein {
  border-color: #c0322b;
  background: #c0322b;
  color: #ffffff;
}

.supprimer-compte :deep(.modale) {
  max-width: 440px;
}

.supprimer-compte h2 {
  margin: 0 0 14px;
  font-size: 1.15rem;
  color: var(--texte-fort);
}

.field {
  display: grid;
  gap: 6px;
  margin-bottom: 14px;
  font-size: 0.88rem;
  color: var(--texte-doux);
}

.choix {
  display: flex;
  gap: 12px;
  margin-top: 14px;
}

.choix button {
  flex: 1;
}
</style>
