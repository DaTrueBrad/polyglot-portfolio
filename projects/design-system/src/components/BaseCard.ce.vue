<script setup lang="ts">
/**
 * BaseCard.ce.vue
 * Challenge: Implement "Glassmorphism" and hover-depth effects.
 */
</script>

<template>
  <div class="base-card">
    <div class="card-header"><slot name="header" /></div>
    <div class="card-body"><slot /></div>
    <div class="card-footer"><slot name="footer" /></div>
  </div>
</template>

<style>
.base-card {
  background: var(--card-bg, #1e293b);
  border: 1px solid var(--border-color, #334155);
  border-radius: 16px;
  padding: var(--space-6, 1.5rem);
  transition: all 0.3s ease;
}
/* TODO: Implement hover lift and glow */
</style>
