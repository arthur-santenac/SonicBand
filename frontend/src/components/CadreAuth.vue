<!-- Cadre des pages d'un visiteur : logo, carte et titre. -->
<template>
  <div class="auth-page">
    <div class="auth-brand">
      <img :src="logo" alt="" class="auth-logo" />
      <span class="auth-brand-name">sonicBand</span>
    </div>

    <div class="auth-card">
      <h1 class="auth-title" :class="{ 'has-subtitle': sousTitre }">{{ titre }}</h1>
      <p v-if="sousTitre" class="auth-subtitle">{{ sousTitre }}</p>
      <slot></slot>
    </div>
  </div>
</template>

<script setup>
import logo from '@/assets/logo.png'
import '@/assets/auth.css'

defineProps({
  titre: { type: String, required: true },
  sousTitre: { type: String, default: '' },
})
</script>
