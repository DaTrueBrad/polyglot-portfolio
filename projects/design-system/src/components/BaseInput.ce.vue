<script setup lang="ts">
/**
 * BaseInput.ce.vue
 * Challenge: Implement the "Focus" state and floating labels.
 */
defineProps<{
  label?: string;
  placeholder?: string;
  modelValue?: string;
  type?: string;
}>();
</script>

<template>
  <div class="base-input-group">
    <label v-if="label" class="label">{{ label }}</label>
    <input 
      :type="type || 'text'" 
      :placeholder="placeholder"
      class="input"
    />
  </div>
</template>

<style>
.base-input-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-2, 0.5rem);
}
.input {
  background: var(--bg-secondary, #1e293b);
  border: 2px solid var(--bg-tertiary, #334155);
  color: var(--text-main, #f8fafc);
  padding: 0.75rem;
  border-radius: 8px;
  outline: none;
  transition: border-color 0.2s;
}
/* TODO: Implement focus and error states */
</style>
