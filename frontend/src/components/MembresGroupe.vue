<template>
  <div class="membres-card">
    <form v-if="peutGerer" class="invite-form" @submit.prevent="envoyerInvitation">
      <label for="invite-email" class="field-label">Inviter un musicien</label>
      <div class="invite-row">
        <input
          id="invite-email"
          v-model="email"
          type="email"
          placeholder="musicien@exemple.fr"
          autocomplete="off"
          required
        />
        <button type="submit" class="btn-inviter" :disabled="envoi">
          {{ envoi ? 'Envoi…' : 'Inviter' }}
        </button>
      </div>
      <p v-if="message" class="feedback" :class="{ error: messageErreur }" role="status">
        {{ message }}
      </p>
    </form>

    <p class="list-title">Dans le groupe</p>
    <p v-if="chargement" class="muted">Chargement…</p>
    <p v-else-if="erreur" class="feedback error" role="alert">{{ erreur }}</p>

    <p v-if="erreurAction" class="feedback error" role="alert">{{ erreurAction }}</p>
    <ul v-if="!chargement && !erreur" class="member-list">
      <li v-for="m in membres" :key="'m' + m.id_user" class="member-row">
        <div class="member-bubble" :class="couleur(m.id_user)">{{ initiale(m.nom_user) }}</div>
        <div class="member-info">
          <strong>{{ m.nom_user }}<span v-if="m.id_user === monId"> (toi)</span></strong>
          <span>{{ m.email_user }}</span>
          <FonctionsMembre
            :nom="m.nom_user"
            :fonctions="m.fonctions"
            :modifiable="peutGerer || m.id_user === monId"
            :changer="(liste) => changerFonctions(m.id_user, liste)"
          />
        </div>
        <span class="tag" :class="'tag-' + m.role">{{ libelleRole(m) }}</span>
        <button
          v-if="peutChangerRole(m)"
          type="button"
          class="btn-role"
          :disabled="enCours === m.id_user"
          @click="changerRole(m)"
        >
          {{ m.role === 'admin' ? 'Retirer admin' : 'Nommer admin' }}
        </button>
        <button v-if="peutRetirer(m)" type="button" class="btn-remove" @click="retirerMembre(m)">
          Retirer
        </button>
      </li>

      <li v-for="inv in invitations" :key="'i' + inv.id_invit" class="member-row">
        <div class="member-bubble bg-grey">{{ initiale(inv.nom_user || inv.email_invit) }}</div>
        <div class="member-info">
          <strong>{{ inv.nom_user || inv.email_invit.split('@')[0] }}</strong>
          <span>{{ inv.email_invit }}</span>
        </div>
        <span class="tag tag-invite">Invitation envoyée</span>
        <button v-if="peutGerer" type="button" class="btn-remove" @click="annuler(inv)">
          Retirer
        </button>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import FonctionsMembre from '@/components/groupe/FonctionsMembre.vue'
import { useAuthStore } from '@/stores/auth'
import { couleur, initiale, useGroupesStore } from '@/stores/groupes'
import { groupesApi } from '@/services/groupes'
import { useAction } from '@/composables/useAction'
import { confirmer } from '@/composables/useConfirmation'
import { useChargement } from '@/composables/useChargement'
import { useTempsReel } from '@/composables/useTempsReel'

const props = defineProps({
  codeGrp: { type: String, required: true },
  // Rôle de l'utilisateur connecté dans ce groupe : admin ou membre.
  monRole: { type: String, default: 'membre' },
})

// Nombre d'admins, pour savoir si l'utilisateur peut quitter le groupe.
const emit = defineEmits(['admins'])

const auth = useAuthStore()
const store = useGroupesStore()

const membres = ref([])
const invitations = ref([])

const email = ref('')
const envoi = ref(false)
const message = ref('')
const messageErreur = ref(false)

const monId = computed(() => auth.user?.id_user)
const peutGerer = computed(() => props.monRole === 'admin')
const nbAdmins = computed(() => membres.value.filter((m) => m.role === 'admin').length)
const { enCours, erreur: erreurAction, lancer } = useAction()

function libelleRole(m) {
  if (m.role === 'admin') return 'Admin'
  // Sur la maquette, les musiciens qui ont accepté l'invitation sont « A rejoint ».
  return 'A rejoint'
}

// Même règle que le backend : un admin retire n'importe quel autre musicien.
function peutRetirer(m) {
  return peutGerer.value && m.id_user !== monId.value
}

// Un admin nomme ou retire les admins ; le groupe garde toujours au moins un admin.
function peutChangerRole(m) {
  if (!peutGerer.value) return false
  if (m.role === 'admin' && nbAdmins.value <= 1) return false
  return true
}

async function changerRole(m) {
  const role = m.role === 'admin' ? 'membre' : 'admin'
  const moi = m.id_user === monId.value
  if (
    moi &&
    !(await confirmer({
      titre: 'Ne plus être admin ?',
      texte: 'Seul un autre admin pourra te redonner ce rôle.',
      bouton: 'Continuer',
    }))
  )
    return
  lancer(async () => {
    const maj = await groupesApi.changerRole(auth.token, props.codeGrp, m.id_user, role)
    m.role = maj.role
    membres.value.sort((a, b) => (a.role === 'admin' ? 0 : 1) - (b.role === 'admin' ? 0 : 1))
    if (moi) store.rafraichirGroupe(props.codeGrp).catch(() => {})
  }, m.id_user)
}

const { chargement, erreur, charger, ignorerEnCours } = useChargement(
  () => groupesApi.membres(auth.token, props.codeGrp),
  (data) => {
    membres.value = data.membres
    invitations.value = data.invitations
  },
)

async function changerFonctions(idUser, liste) {
  const maj = await groupesApi.changerFonctions(auth.token, props.codeGrp, idUser, liste)
  ignorerEnCours()
  const membre = membres.value.find((m) => m.id_user === idUser)
  if (membre) membre.fonctions = maj.fonctions
}

async function envoyerInvitation() {
  message.value = ''
  envoi.value = true
  try {
    const inv = await groupesApi.inviter(auth.token, props.codeGrp, email.value.trim())
    invitations.value.push(inv)
    message.value = `Invitation envoyée à ${inv.email_invit}.`
    messageErreur.value = false
    email.value = ''
  } catch (err) {
    message.value = err.message
    messageErreur.value = true
  } finally {
    envoi.value = false
  }
}

async function retirerMembre(m) {
  const accord = await confirmer({
    titre: `Retirer ${m.nom_user} du groupe ?`,
    texte: 'Ses réponses aux événements du groupe seront effacées.',
    bouton: 'Retirer',
  })
  if (!accord) return
  lancer(async () => {
    await groupesApi.retirerMembre(auth.token, props.codeGrp, m.id_user)
    membres.value = membres.value.filter((x) => x.id_user !== m.id_user)
    store.rafraichirGroupe(props.codeGrp).catch(() => {})
  })
}

async function annuler(inv) {
  const accord = await confirmer({
    titre: "Retirer l'invitation ?",
    texte: `${inv.email_invit} ne pourra plus rejoindre le groupe.`,
    bouton: 'Retirer',
  })
  if (!accord) return
  lancer(async () => {
    await groupesApi.annulerInvitation(auth.token, props.codeGrp, inv.id_invit)
    invitations.value = invitations.value.filter((x) => x.id_invit !== inv.id_invit)
  })
}

onMounted(() => charger())
watch(
  () => props.codeGrp,
  () => charger(),
)
useTempsReel(() => charger({ silencieux: true }), {
  codeGrp: () => props.codeGrp,
  occupe: () => envoi.value || enCours.value,
})
watch(nbAdmins, (n) => emit('admins', n), { immediate: true })
</script>

<style scoped>
.membres-card {
  background: var(--surface);
  border-radius: 20px;
  padding: 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.field-label,
.list-title {
  display: block;
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--texte);
  margin: 0 0 8px 0;
}

.list-title {
  margin-top: 20px;
  color: var(--texte-doux);
  font-weight: 500;
}

.invite-row {
  display: flex;
  gap: 10px;
}

.invite-row input {
  flex: 1;
  min-width: 0;
  font-family: inherit;
  font-size: 0.95rem;
  padding: 12px 16px;
  border-radius: 12px;
  border: 1px solid var(--bord-fort);
  background: var(--fond);
  color: var(--texte);
}

.invite-row input:focus {
  outline: none;
  border-color: var(--encre);
  background: var(--surface);
}

.btn-inviter {
  font-family: inherit;
  background: var(--encre);
  color: var(--sur-bouton);
  border: none;
  border-radius: 30px;
  padding: 10px 22px;
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-inviter:disabled {
  opacity: 0.6;
  cursor: default;
}

.feedback {
  margin: 8px 0 0 0;
  font-size: 0.85rem;
  color: var(--vert);
}

.feedback.error {
  color: var(--rouge);
}

.muted {
  color: var(--texte-doux);
  font-size: 0.9rem;
}

.member-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.member-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-top: 1px solid var(--bord-pale);
}

.member-bubble {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  color: #000000;
  flex-shrink: 0;
}

.member-info {
  display: flex;
  flex-direction: column;
  margin-right: auto;
  min-width: 0;
}

.member-info strong {
  font-size: 0.95rem;
  color: var(--texte-fort);
}

.member-info > span {
  font-size: 0.85rem;
  color: var(--texte-doux);
  overflow: hidden;
  text-overflow: ellipsis;
}

.tag {
  font-size: 0.8rem;
  font-weight: 600;
  padding: 4px 12px;
  border-radius: 20px;
  white-space: nowrap;
}

.tag-admin {
  background: var(--encre);
  color: var(--sur-bouton);
}

.tag-membre {
  background: var(--bleu-clair);
  color: var(--bleu-texte);
}

.btn-role {
  font-family: inherit;
  background: var(--surface);
  border: 1px solid var(--bord-fort);
  color: var(--texte);
  border-radius: 30px;
  padding: 6px 14px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-role:hover {
  background: var(--fond);
  border-color: var(--encre);
}

.btn-role:disabled {
  opacity: 0.6;
  cursor: default;
}

.tag-invite {
  background: var(--fond-gris);
  color: var(--texte);
}

.btn-remove {
  font-family: inherit;
  background: var(--surface);
  border: 1px solid var(--rouge-bord);
  color: var(--rouge);
  border-radius: 30px;
  padding: 6px 14px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-remove:hover {
  background: var(--rouge-pale);
}

.bg-grey {
  background-color: #e4e6eb;
}

@media (max-width: 600px) {
  .member-row {
    flex-wrap: wrap;
  }
  .member-info {
    flex-basis: calc(100% - 52px);
  }
  .tag {
    margin-left: 52px;
  }
}
</style>
