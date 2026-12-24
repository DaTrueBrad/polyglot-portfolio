<script setup lang="ts">
/**
 * BaseChip.ce.vue
 * A versatile chip component for tags, filters, or selections.
 */
defineProps<{
  label: string;
  removable?: boolean;
  active?: boolean;
  clickable?: boolean;
}>();

const emit = defineEmits(['click', 'remove']);
</script>

<template>
  <div 
    :class="['base-chip', { active, clickable }]"
    :role="clickable ? 'button' : undefined"
    :tabindex="clickable ? 0 : undefined"
    :aria-pressed="clickable ? active : undefined"
    @click="clickable && emit('click')"
    @keydown.enter="clickable && emit('click')"
  >
    <span class="label">{{ label }}</span>
    
    <button 
      v-if="removable" 
      class="remove-button"
      :aria-label="`Remove ${label}`"
      @click.stop="emit('remove')"
    >
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M18 6L6 18M6 6l12 12" />
      </svg>
    </button>
  </div>
</template>

<style>
.base-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  background: var(--bg-tertiary, #1a212d);
  border: 1px solid var(--border-color, #232c3b);
  color: var(--text-muted, #8b98ab);
  font-size: 0.875rem;
  font-weight: 500;
  transition: all 0.2s;
  user-select: none;
}

.base-chip.clickable {
  cursor: pointer;
}

.base-chip.clickable:hover {
  border-color: var(--brand-primary, #56ccf2);
  color: var(--text-main, #eef2f7);
}

.base-chip.active {
  background: var(--brand-primary-soft, rgba(86, 204, 242, 0.12));
  border-color: var(--brand-primary, #56ccf2);
  color: var(--brand-primary, #56ccf2);
}

.remove-button {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  background: none;
  border: none;
  color: inherit;
  cursor: pointer;
  width: 1rem;
  height: 1rem;
  border-radius: 50%;
  transition: background-color 0.2s;
}

.remove-button:hover {
  background-color: rgba(255, 255, 255, 0.12);
}

.remove-button svg {
  width: 0.75rem;
  height: 0.75rem;
}
</style>
