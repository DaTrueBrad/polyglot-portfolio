<script setup lang="ts">
/**
 * BaseButton.ce.vue
 * 
 * Principles:
 * 1. Encapsulation: Styles are scoped to the Shadow DOM.
 * 2. Predictability: Uses a strictly defined set of variants.
 * 3. Accessibility: Defaults to a button type and handles disabled states.
 */

defineProps<{
  variant?: 'primary' | 'outline' | 'ghost';
  size?: 'sm' | 'md';
  disabled?: boolean;
  type?: 'button' | 'submit' | 'reset';
}>();
</script>

<template>
  <button 
    :type="type || 'button'"
    :disabled="disabled"
    :class="['base-button', variant || 'primary', size || 'md']"
  >
    <slot />
  </button>
</template>

<style>
/**
 * NOTE: We use standard CSS variables here. 
 * Because this is a Shadow DOM component, it will look for these 
 * variables in its inheritance chain (the host document).
 */
:host {
  display: inline-block;
}

.base-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  width: 100%;
  padding: 0.75rem 1.5rem;
  font-size: 1rem;
  font-weight: 700;
  font-family: inherit;
  cursor: pointer;
  border-radius: 8px;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  border: 2px solid transparent;
  outline: none;
  user-select: none;
}

.base-button.sm {
  padding: 0.42rem 0.85rem;
  font-size: 0.82rem;
  border-radius: 7px;
  border-width: 1.5px;
}

.base-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  filter: grayscale(1);
}

/* Primary Variant: The "Pro" look */
.primary {
  background-color: var(--brand-primary, #56ccf2);
  color: var(--text-inverse, #090b0f);
}

.primary:hover:not(:disabled) {
  background-color: var(--brand-secondary, #f97316);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.28);
}

.primary:active:not(:disabled) {
  transform: translateY(0);
}

/* Outline Variant: The "Playful" explorer */
.outline {
  background-color: transparent;
  border-color: var(--brand-primary, #56ccf2);
  color: var(--brand-primary, #56ccf2);
}

.outline:hover:not(:disabled) {
  border-color: var(--brand-secondary, #f97316);
  color: var(--brand-secondary, #f97316);
  background-color: var(--brand-secondary-soft, rgba(249, 115, 22, 0.12));
}

/* Ghost Variant: Subtle navigation */
.ghost {
  background-color: transparent;
  color: var(--text-muted, #8b98ab);
}

.ghost:hover:not(:disabled) {
  color: var(--brand-primary, #56ccf2);
  background-color: var(--brand-primary-soft, rgba(86, 204, 242, 0.12));
}
</style>
