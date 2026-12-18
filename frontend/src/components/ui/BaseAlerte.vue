<!-- Message d'erreur ou de succès sur fond coloré. -->
<template>
  <p
    class="alerte"
    :class="[`alerte-${type}`, { 'alerte-compacte': compacte }]"
    :role="type === 'erreur' ? 'alert' : 'status'"
  >
    <slot></slot>
  </p>
</template>

<script setup>
defineProps({
  // 'erreur' ou 'succes'
  type: { type: String, default: 'erreur' },
  // Version plus petite, pour les formulaires étroits et les modales.
  compacte: { type: Boolean, default: false },
})
</script>

<!-- Styles non « scoped » : une page peut ajuster la taille ou la marge avec une règle .alerte. -->
<style>
.alerte {
  padding: 10px 14px;
  border-radius: 12px;
  margin: 0 0 12px;
  font-size: 0.9rem;
}

.alerte-compacte {
  padding: 9px 12px;
  font-size: 0.85rem;
}

.alerte-erreur {
  background: var(--rouge-pale);
  color: var(--rouge);
}

.alerte-succes {
  background: var(--vert-pale);
  color: var(--vert);
}
</style>
