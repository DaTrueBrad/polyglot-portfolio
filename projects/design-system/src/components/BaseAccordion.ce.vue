<script setup lang="ts">
import { ref } from 'vue';

/**
 * BaseAccordion.ce.vue
 * An accessible accordion component.
 */
const props = defineProps<{
  title: string;
  isOpen?: boolean;
}>();

const emit = defineEmits(['toggle']);

const internalIsOpen = ref(props.isOpen || false);
const toggle = () => {
  internalIsOpen.value = !internalIsOpen.value;
  emit('toggle', internalIsOpen.value);
};

const id = Math.random().toString(36).slice(2, 9);
const buttonId = `accordion-button-${id}`;
const panelId = `accordion-panel-${id}`;
</script>

<template>
  <div class="base-accordion" :class="{ 'is-open': internalIsOpen }">
    <button
      :id="buttonId"
      class="accordion-trigger"
      :aria-expanded="internalIsOpen"
      :aria-controls="panelId"
      @click="toggle"
    >
      <span class="accordion-title">{{ title }}</span>
      <svg 
        class="chevron" 
        viewBox="0 0 24 24" 
        fill="none" 
        stroke="currentColor" 
        stroke-width="2"
      >
        <path d="M6 9l6 6 6-6" />
      </svg>
    </button>
    
    <div
      :id="panelId"
      class="accordion-panel"
      role="region"
      :aria-labelledby="buttonId"
      :hidden="!internalIsOpen"
    >
      <div class="panel-content">
        <slot />
      </div>
    </div>
  </div>
</template>

<style>
.base-accordion {
  border-bottom: 1px solid var(--border, #e5e4e7);
  width: 100%;
}

.accordion-trigger {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.25rem 0;
  background: none;
  border: none;
  cursor: pointer;
  text-align: left;
  color: var(--text-h, #08060d);
  font-family: inherit;
  font-size: 1.125rem;
  font-weight: 500;
  transition: color 0.2s;
}

.accordion-trigger:hover {
  color: var(--accent, #aa3bff);
}

.accordion-trigger:focus-visible {
  outline: 2px solid var(--accent, #aa3bff);
  outline-offset: 2px;
  border-radius: 4px;
}

.chevron {
  width: 1.25rem;
  height: 1.25rem;
  transition: transform 0.3s ease;
  color: var(--text, #6b6375);
}

.is-open .chevron {
  transform: rotate(180deg);
  color: var(--accent, #aa3bff);
}

.accordion-panel {
  overflow: hidden;
  transition: all 0.3s ease;
}

.panel-content {
  padding-bottom: 1.5rem;
  color: var(--text, #6b6375);
  line-height: 1.6;
}

[hidden] {
  display: none;
}
</style>
