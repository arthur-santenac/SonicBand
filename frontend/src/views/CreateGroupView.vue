<template>
  <AppLayout>
    <template #aide>
      <template v-if="etape === 1">
        <li>Tu seras l'admin du groupe que tu crées.</li>
        <li>Tu inviteras les musiciens à l'étape suivante.</li>
      </template>
      <template v-else>
        <li>Invite un musicien par son e-mail : l'invitation arrive dans sa boîte de réception.</li>
        <li>Tu peux retirer quelqu'un à tout moment, depuis l'onglet Membres du groupe.</li>
      </template>
    </template>
    <main class="wizard">
      <!-- Étapes -->
      <ol class="stepper">
        <li class="step" :class="{ current: etape === 1, done: etape > 1 }">
          <span class="step-dot">{{ etape > 1 ? '✓' : '1' }}</span> Ton groupe
        </li>
        <li class="step-line" aria-hidden="true"></li>
        <li class="step" :class="{ current: etape === 2 }">
          <span class="step-dot">2</span> Tes musiciens
        </li>
      </ol>

      <!-- Étape 1 : nom du groupe -->
      <template v-if="etape === 1">
        <h1>Crée ton groupe</h1>

        <form id="create-form" class="card" @submit.prevent="creerGroupe">
          <BaseAlerte v-if="erreur">{{ erreur }}</BaseAlerte>
          <label for="nom-groupe" class="field-label">Nom du groupe</label>
          <input
            id="nom-groupe"
            v-model="nom"
            type="text"
            maxlength="255"
            placeholder="Nirvana"
            autocomplete="off"
            required
          />
          <div class="photo-row">
            <div class="photo-preview" :class="couleur(store.groupes.length + 1)">
              <PhotoGroupe :nom="nom" :apercu="apercuPhoto" />
            </div>
            <div class="photo-text">
              <p class="field-label">Photo du groupe <span class="optional">(facultatif)</span></p>
              <p class="hint">Sans photo, la pastille affiche l'initiale du groupe.</p>
            </div>
            <div class="photo-actions">
              <button v-if="photo" type="button" class="btn-small" @click="choisirPhoto(null)">
                Retirer
              </button>
              <button type="button" class="btn-small" @click="inputPhoto?.click()">
                {{ photo ? 'Changer' : 'Choisir une photo' }}
              </button>
              <input
                ref="inputPhoto"
                type="file"
                accept="image/jpeg,image/png,image/webp,image/gif"
                hidden
                @change="photoChoisie"
              />
            </div>
          </div>
        </form>

        <div class="actions">
          <button type="submit" form="create-form" class="btn-primary" :disabled="envoi">
            {{ envoi ? 'Création…' : 'Créer le groupe' }}
          </button>
          <RouterLink to="/home" class="btn-secondary">Annuler</RouterLink>
        </div>
      </template>

      <!-- Étape 2 : inviter les musiciens -->
      <template v-else>
        <h1>Gère les musiciens</h1>

        <MembresGroupe :code-grp="codeGrp" :mon-role="groupe?.mon_role ?? 'membre'" />

        <div class="actions">
          <RouterLink
            :to="{ name: 'group', params: { groupe: route.params.groupe } }"
            class="btn-primary"
          >
            Terminer
          </RouterLink>
        </div>
      </template>
    </main>
  </AppLayout>
</template>

<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import BaseAlerte from '@/components/ui/BaseAlerte.vue'
import AppLayout from '@/components/AppLayout.vue'
import MembresGroupe from '@/components/MembresGroupe.vue'
import PhotoGroupe from '@/components/PhotoGroupe.vue'
import { useAction } from '@/composables/useAction'
import { useGroupeCourant } from '@/composables/useGroupeCourant'
import { couleur, useGroupesStore } from '@/stores/groupes'
import { lienGroupe } from '@/utils/adresses'
import { reduirePhoto, verifierPhoto } from '@/utils/photo'

const route = useRoute()
const router = useRouter()
const store = useGroupesStore()

const etape = computed(() => (route.name === 'group-musicians' ? 2 : 1))
const { codeGrp, groupe } = useGroupeCourant()

const nom = ref('')
const { enCours: envoi, erreur, lancer } = useAction()

// Photo choisie avant la création : envoyée juste après la création du groupe.
const inputPhoto = ref(null)
const photo = ref(null)
const apercuPhoto = ref(null)

function choisirPhoto(fichier) {
  if (apercuPhoto.value) URL.revokeObjectURL(apercuPhoto.value)
  photo.value = fichier
  apercuPhoto.value = fichier ? URL.createObjectURL(fichier) : null
}

function photoChoisie(event) {
  const fichier = event.target.files?.[0]
  event.target.value = ''
  if (!fichier) return
  const probleme = verifierPhoto(fichier)
  erreur.value = probleme
  if (!probleme) choisirPhoto(fichier)
}

onBeforeUnmount(() => choisirPhoto(null))

function creerGroupe() {
  if (!nom.value.trim()) {
    erreur.value = 'Le nom du groupe est obligatoire.'
    return
  }
  lancer(async () => {
    const g = await store.creer(nom.value.trim())
    if (photo.value) {
      // Le groupe existe déjà : si la photo ne passe pas, on continue quand même.
      // Un admin pourra la remettre depuis la page du groupe (onglet Membres).
      try {
        await store.changerPhoto(g.code_grp, await reduirePhoto(photo.value))
      } catch {
        // rien
      }
    }
    router.push(lienGroupe(g, { name: 'group-musicians' }))
  })
}
</script>

<style scoped>
.wizard {
  flex: 1;
  max-width: 620px;
  margin: 0 auto;
  min-width: 0;
}

.stepper {
  list-style: none;
  padding: 0;
  margin: 0 0 24px 0;
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 0.9rem;
  color: var(--texte-doux);
}

.step {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step.current {
  color: var(--texte);
  font-weight: 600;
}

.step-dot {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 1px solid var(--bord-fort);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.8rem;
  background: var(--surface);
}

.step.current .step-dot {
  background: var(--encre);
  border-color: var(--encre);
  color: var(--sur-bouton);
}

.step.done .step-dot {
  background: #aecbfa;
  border-color: #aecbfa;
  color: #1c3d7a;
}

.step-line {
  width: 40px;
  height: 1px;
  background: var(--bord-fort);
}

h1 {
  font-size: 2.2rem;
  margin: 0 0 24px 0;
  font-weight: 700;
  color: var(--texte-fort);
  letter-spacing: -0.5px;
}

.card {
  background: var(--surface);
  border-radius: 20px;
  padding: 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.field-label {
  display: block;
  font-size: 0.9rem;
  font-weight: 600;
  margin: 0 0 8px 0;
}

.card input {
  width: 100%;
  box-sizing: border-box;
  font-family: inherit;
  font-size: 1rem;
  padding: 12px 16px;
  border-radius: 12px;
  border: 1px solid var(--encre);
  color: var(--texte);
}

.photo-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 20px;
}

.photo-text {
  flex: 1;
  min-width: 0;
}

.optional {
  font-weight: 400;
  color: var(--texte-doux);
}

.photo-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.btn-small {
  font-family: inherit;
  background: var(--surface);
  border: 1px solid var(--bord);
  color: var(--texte);
  border-radius: 30px;
  padding: 7px 14px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-small:hover {
  background: var(--fond-appuye);
}

.photo-preview {
  width: 64px;
  height: 64px;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.6rem;
  font-weight: 700;
  color: #000000;
  flex-shrink: 0;
}

.hint {
  margin: 0;
  font-size: 0.85rem;
  color: var(--texte-doux);
}

.alerte {
  margin-bottom: 16px;
}

.actions {
  display: flex;
  gap: 16px;
  margin-top: 24px;
}

.btn-primary,
.btn-secondary {
  flex: 1;
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 52px;
  line-height: 1.2;
  font-family: inherit;
  font-size: 1rem;
  font-weight: 600;
  border-radius: 30px;
  padding: 14px 24px;
  cursor: pointer;
  text-align: center;
  text-decoration: none;
}

.btn-primary {
  margin-top: 4px;
  background: var(--encre);
  color: var(--sur-bouton);
  border: none;
}

.btn-primary:disabled {
  opacity: 0.6;
}

.btn-secondary {
  background: var(--surface);
  color: var(--texte);
  border: 1px solid var(--bord-fort);
}

@media (max-width: 768px) {
  h1 {
    font-size: 1.8rem;
  }
  .actions {
    flex-direction: column;
  }
  .photo-row {
    flex-wrap: wrap;
  }
}
</style>
