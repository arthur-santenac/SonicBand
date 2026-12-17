<!-- Fenêtre de confirmation : affiche la question posée par confirmer() (useConfirmation). -->
<template>
  <BaseModal
    v-if="demande"
    class="confirmation-modale"
    id-titre="titre-confirmation"
    @fermer="demande.repondre(false)"
  >
    <div ref="contenu">
      <h2 id="titre-confirmation">{{ demande.titre }}</h2>
      <p v-if="demande.texte">{{ demande.texte }}</p>
      <div class="choix">
        <button type="button" @click="demande.repondre(false)">Annuler</button>
        <button type="button" class="danger" @click="demande.repondre(true)">
          {{ demande.bouton }}
        </button>
      </div>
    </div>
  </BaseModal>
</template>

<script setup>
import { nextTick, onUnmounted, useTemplateRef, watch } from 'vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import { demande } from '@/composables/useConfirmation'

const contenu = useTemplateRef('contenu')
let focusPrecedent = null

// Échap annule ; Tab reste dans la fenêtre.
function clavier(event) {
  if (event.key === 'Escape') demande.value?.repondre(false)
  if (event.key !== 'Tab') return
  const boutons = [...contenu.value.querySelectorAll('button')]
  const suivant = boutons.indexOf(document.activeElement) + (event.shiftKey ? -1 : 1)
  event.preventDefault()
  boutons.at(suivant % boutons.length).focus()
}

watch(demande, async (actuelle, precedente) => {
  if (actuelle && !precedente) {
    focusPrecedent = document.activeElement
    document.addEventListener('keydown', clavier)
    await nextTick()
    contenu.value?.querySelector('button').focus()
  } else if (!actuelle) {
    document.removeEventListener('keydown', clavier)
    focusPrecedent?.focus?.()
  }
})

onUnmounted(() => {
  document.removeEventListener('keydown', clavier)
  demande.value?.repondre(false)
})
</script>

<style scoped>
.confirmation-modale :deep(.modale) {
  max-width: 420px;
}

h2 {
  margin: 0 0 8px;
  font-size: 1.15rem;
  color: var(--texte-fort);
  overflow-wrap: anywhere;
}

p {
  margin: 0;
  color: var(--texte-doux);
  line-height: 1.4;
}

.choix {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

button {
  flex: 1;
  padding: 11px 18px;
  border: 1px solid var(--bord-fort);
  border-radius: 30px;
  background: transparent;
  color: var(--texte);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

.danger {
  border-color: #c0322b;
  background: #c0322b;
  color: #ffffff;
}

.danger:hover {
  background: #a5281f;
}
</style>
