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
  disabled?: boolean;
  type?: 'button' | 'submit' | 'reset';
}>();
</script>

<template>
  <button 
    :type="type || 'button'"
    :disabled="disabled"
    :class="['base-button', variant || 'primary']"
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
.base-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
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

.base-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  filter: grayscale(1);
}

/* Primary Variant: The "Pro" look */
.primary {
  background-color: var(--brand-primary, #00dc82);
  color: var(--text-inverse, #0f172a);
}

.primary:hover:not(:disabled) {
  background-color: var(--brand-secondary, #d946ef);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(217, 70, 239, 0.3);
}

.primary:active:not(:disabled) {
  transform: translateY(0);
}

/* Outline Variant: The "Playful" explorer */
.outline {
  background-color: transparent;
  border-color: var(--brand-primary, #00dc82);
  color: var(--brand-primary, #00dc82);
}

.outline:hover:not(:disabled) {
  border-color: var(--brand-secondary, #d946ef);
  color: var(--brand-secondary, #d946ef);
  background-color: rgba(217, 70, 239, 0.05);
}

/* Ghost Variant: Subtle navigation */
.ghost {
  background-color: transparent;
  color: var(--text-muted, #94a3b8);
}

.ghost:hover:not(:disabled) {
  color: var(--brand-primary, #00dc82);
  background-color: rgba(0, 220, 130, 0.1);
}
</style>
