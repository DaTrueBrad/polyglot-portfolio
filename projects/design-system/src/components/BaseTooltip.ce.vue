<script setup lang="ts">
import { ref } from 'vue';

/**
 * BaseTooltip.ce.vue
 * A simple tooltip component.
 */
defineProps<{
  text: string;
  position?: 'top' | 'bottom';
}>();

const isVisible = ref(false);
const id = `tooltip-${Math.random().toString(36).slice(2, 9)}`;
</script>

<template>
  <div 
    class="tooltip-wrapper"
    @mouseenter="isVisible = true"
    @mouseleave="isVisible = false"
    @focusin="isVisible = true"
    @focusout="isVisible = false"
    :aria-describedby="id"
  >
    <slot />
    
    <div 
      v-show="isVisible"
      :id="id"
      role="tooltip"
      class="tooltip-content"
      :class="position || 'top'"
    >
      {{ text }}
    </div>
  </div>
</template>

<style>
.tooltip-wrapper {
  position: relative;
  display: inline-block;
}

.tooltip-content {
  position: absolute;
  background: var(--bg-elevated, #151a23);
  color: var(--text-main, #eef2f7);
  border: 1px solid var(--border-color, #232c3b);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45);
  padding: 0.5rem 0.75rem;
  border-radius: 4px;
  font-size: 0.75rem;
  white-space: nowrap;
  z-index: 1000;
  pointer-events: none;
  opacity: 1;
  transition: opacity 0.2s;
}

.tooltip-content::after {
  content: '';
  position: absolute;
  border: 6px solid transparent;
}

/* Position: Top */
.top {
  bottom: 100%;
  left: 50%;
  transform: translate(-50%, -8px);
}
.top::after {
  top: 100%;
  left: 50%;
  transform: translateX(-50%);
  border-top-color: var(--bg-elevated, #151a23);
}

/* Position: Bottom */
.bottom {
  top: 100%;
  left: 50%;
  transform: translate(-50%, 8px);
}
.bottom::after {
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  border-bottom-color: var(--bg-elevated, #151a23);
}
</style>
