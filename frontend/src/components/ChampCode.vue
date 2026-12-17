<!-- Saisie d'un code à 6 chiffres reçu par e-mail. Le parent met en forme .field. -->
<template>
  <div class="field">
    <label :for="id">Code reçu par e-mail</label>
    <input
      :id="id"
      v-model.trim="code"
      type="text"
      inputmode="numeric"
      pattern="[0-9]{6}"
      maxlength="6"
      placeholder="123456"
      title="6 chiffres"
      autocomplete="one-time-code"
      required
    />
  </div>
</template>

<script setup>
defineProps({ id: { type: String, default: 'code' } })
const code = defineModel({ type: String, default: '' })
</script>
