<!-- Cloche de l'en-tête et boîte de réception : rappels et invitations reçues. -->
<template>
  <button
    type="button"
    class="icon-btn"
    aria-label="Boîte de réception"
    title="Boîte de réception"
    @click="ouvrir"
  >
    <svg
      viewBox="0 0 24 24"
      width="20"
      height="20"
      stroke="currentColor"
      stroke-width="2"
      fill="none"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
    >
      <path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" />
      <path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
    </svg>
    <span class="badge" v-if="nbNouveautes > 0">{{ nbNouveautes }}</span>
  </button>

  <BaseModal
    v-if="isInboxOpen"
    class="invitations"
    id-titre="titre-invitations"
    @fermer="isInboxOpen = false"
  >
    <div class="modal-header">
      <h2 id="titre-invitations">Boîte de réception</h2>
      <button class="close-btn" @click="isInboxOpen = false">×</button>
    </div>
    <div class="modal-body">
      <BaseAlerte v-if="inboxError">{{ inboxError }}</BaseAlerte>
      <p v-if="!invitations.length && !notifications.length" class="empty-inbox">
        Aucun rappel ni invitation.
      </p>
      <ListeNotifications
        v-if="notifications.length"
        :notifications="notifications"
        @ouvrir="isInboxOpen = false"
      />
      <h3 v-if="invitations.length" class="titre-section">Invitations à rejoindre un groupe</h3>
      <div class="invitation-card" v-for="invit in invitations" :key="invit.id_invit">
        <div class="invit-info">
          <div class="card-bubble" :class="couleur(invit.code_grp)">
            <PhotoGroupe :nom="invit.nom_grp" :url="invit.url_photo" />
          </div>
          <div>
            <h3>{{ invit.nom_grp }}</h3>
            <p>Invité par {{ invit.invite_par || 'un ancien membre' }}</p>
          </div>
        </div>
        <div class="invit-actions">
          <button class="btn-accept" :disabled="busyId === invit.id_invit" @click="accepter(invit)">
            Accepter
          </button>
          <button class="btn-decline" :disabled="busyId === invit.id_invit" @click="refuser(invit)">
            Supprimer
          </button>
        </div>
      </div>
    </div>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import ListeNotifications from '@/components/ListeNotifications.vue'
import { useAction } from '@/composables/useAction'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'
import { notificationsApi } from '@/services/notifications'
import { useAuthStore } from '@/stores/auth'
import { couleur, useGroupesStore } from '@/stores/groupes'
import { lienGroupe } from '@/utils/adresses'

const router = useRouter()
const auth = useAuthStore()
const store = useGroupesStore()

const isInboxOpen = ref(false)
// busyId : invitation en cours de réponse.
const { enCours: busyId, erreur: inboxError, lancer } = useAction()
const invitations = computed(() => store.invitations)

const notifications = ref([])
const { charger, ignorerEnCours } = useChargement(
  () => notificationsApi.lister(auth.token),
  (data) => (notifications.value = data),
)
charger()
useTempsReel(() => charger({ silencieux: true }), { occupe: isInboxOpen })

const nbNouveautes = computed(
  () => invitations.value.length + notifications.value.filter((n) => !n.lue).length,
)

// Les nouveaux rappels restent mis en avant jusqu'à la prochaine ouverture.
async function ouvrir() {
  isInboxOpen.value = true
  if (notifications.value.every((n) => n.lue)) return
  try {
    await notificationsApi.marquerLues(auth.token)
    ignorerEnCours()
    aMarquer = true
  } catch {
    // ils resteront signalés comme nouveaux
  }
}

let aMarquer = false
watch(isInboxOpen, (ouverte) => {
  if (ouverte || !aMarquer) return
  aMarquer = false
  notifications.value = notifications.value.map((n) => ({ ...n, lue: true }))
})

function accepter(invit) {
  lancer(async () => {
    const groupe = await store.accepter(invit)
    isInboxOpen.value = false
    router.push(lienGroupe(groupe))
  }, invit.id_invit)
}

function refuser(invit) {
  lancer(() => store.refuser(invit), invit.id_invit)
}
</script>

<style scoped>
button {
  font-family: inherit;
}

/* --- En-tête global --- */
/*
 * L'en-tête et la barre latérale doivent rester au pixel près à la même place sur
 * toutes les pages : avec ou sans onglets de groupe, et que la page défile ou non.
 * La ligne de l'en-tête a donc une hauteur fixe, égale à celle des onglets.
 */

.icon-btn {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  position: relative;
}

.icon-btn {
  background-color: var(--fond-gris);
  color: var(--texte);
  transition: background-color 0.2s;
}

.icon-btn:hover {
  background-color: var(--fond-gris-survol);
}

.badge {
  background-color: #e63946;
  color: #ffffff;
  border-radius: 50%;
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
  font-weight: 700;
  position: absolute;
  top: -4px;
  right: -4px;
}

/* --- Layout principal & Sidebar --- */

/* --- Modale Boîte de réception --- */
/* Centrée sur toute la fenêtre, barre de défilement comprise. */
.invitations {
  width: 100vw;
  height: 100vh;
  padding: 0;
}

.invitations :deep(.modale) {
  border-radius: 20px;
  width: 90%;
  max-width: 550px;
  padding: 32px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.modal-header h2 {
  margin: 0;
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--texte-fort);
}

.close-btn {
  background: none;
  border: none;
  font-size: 2rem;
  cursor: pointer;
  color: var(--texte-doux);
  line-height: 1;
}

.titre-section {
  margin: 20px 0 0;
  font-size: 1rem;
  color: var(--texte-fort);
}

.empty-inbox {
  text-align: center;
  color: var(--texte-doux);
  padding: 20px 0;
  font-size: 0.95rem;
}

.invitation-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
  border-bottom: 1px solid var(--bord-pale);
}

.invitation-card:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.invit-info {
  display: flex;
  align-items: center;
  gap: 16px;
}

.invit-info h3 {
  margin: 0 0 4px 0;
  font-weight: 700;
  font-size: 1.1rem;
  color: var(--texte-fort);
}

.invit-info p {
  margin: 0;
  color: var(--texte-doux);
  font-size: 0.9rem;
}

.card-bubble {
  width: 56px;
  height: 56px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  font-weight: 700;
  color: #000000;
}

.invit-actions {
  display: flex;
  gap: 10px;
}

.btn-accept,
.btn-decline {
  font-family: inherit;
  font-size: 0.95rem;
  font-weight: 600;
  border-radius: 30px;
  padding: 10px 20px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.btn-accept {
  background-color: var(--encre);
  color: var(--sur-bouton);
  border: none;
}

.btn-accept:hover {
  background-color: var(--bouton-survol);
}

.btn-decline {
  background-color: transparent;
  color: var(--texte);
  border: 1px solid var(--bord-fort);
}

.btn-decline:hover {
  background-color: var(--fond);
  border-color: var(--encre);
}

.btn-accept:disabled,
.btn-decline:disabled {
  opacity: 0.6;
  cursor: default;
}

.alerte {
  margin-bottom: 16px;
}

/* --- Responsivité --- */

@media (max-width: 768px) {
  .invitation-card {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  .invit-actions {
    width: 100%;
    justify-content: flex-start;
  }
  .invitations :deep(.modale) {
    padding: 24px;
  }
}
</style>
