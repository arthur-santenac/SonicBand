<!-- Pastille de l'en-tête et menu de l'utilisateur. -->
<template>
  <div class="profile">
    <button
      type="button"
      class="avatar"
      :aria-expanded="isProfileOpen"
      aria-label="Mon profil"
      :title="userName"
      @click="isProfileOpen = !isProfileOpen"
    >
      {{ userInitial }}
    </button>
    <div class="profile-menu" v-if="isProfileOpen">
      <p class="profile-name">{{ userName }}</p>
      <RouterLink :to="{ name: 'my-dispos' }" class="profile-item" @click="isProfileOpen = false">
        Mes disponibilités
      </RouterLink>
      <RouterLink :to="{ name: 'settings' }" class="profile-item" @click="isProfileOpen = false">
        Paramètres
      </RouterLink>
      <button type="button" class="profile-item" @click="handleLogout">Se déconnecter</button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { initiale } from '@/stores/groupes'

const router = useRouter()
const auth = useAuthStore()

const isProfileOpen = ref(false)
const userName = computed(() => auth.user?.nom_user ?? '')
const userInitial = computed(() => initiale(userName.value))

const handleLogout = () => {
  auth.logout()
  router.push('/')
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

.avatar {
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

.avatar {
  background-color: #aecbfa;
  color: #000000;
  font-size: 1rem;
  font-weight: 700;
}

.profile {
  position: relative;
}

.profile-menu {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  background: var(--surface);
  border-radius: 16px;
  padding: 8px;
  min-width: 180px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.12);
  z-index: 100;
}

.profile-name {
  margin: 0;
  padding: 8px 12px;
  font-weight: 700;
  color: var(--texte-fort);
}

.profile-item {
  display: block;
  box-sizing: border-box;
  text-decoration: none;
  font-family: inherit;
  width: 100%;
  text-align: left;
  background: none;
  border: none;
  border-radius: 10px;
  padding: 10px 12px;
  font-size: 0.95rem;
  color: var(--texte);
  cursor: pointer;
}

.profile-item:hover {
  background-color: var(--fond);
}

/* --- Layout principal & Sidebar --- */

/* --- Modale Boîte de réception --- */
/* Centrée sur toute la fenêtre, barre de défilement comprise. */

/* --- Responsivité --- */
</style>
