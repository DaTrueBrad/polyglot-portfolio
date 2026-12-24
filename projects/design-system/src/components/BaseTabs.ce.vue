<script setup lang="ts">
import { ref } from 'vue';

const props = defineProps<{
  tabs: string[] | string; // Handle both array and JSON string
  activeTab?: number;
}>();

const emit = defineEmits(['change']);

const parsedTabs = typeof props.tabs === 'string' ? JSON.parse(props.tabs) : props.tabs;
const currentIndex = ref(props.activeTab || 0);

const selectTab = (index: number) => {
  currentIndex.value = index;
  emit('change', index);
};

const handleKeyDown = (e: KeyboardEvent) => {
  if (e.key === 'ArrowRight') {
    selectTab((currentIndex.value + 1) % parsedTabs.length);
  } else if (e.key === 'ArrowLeft') {
    selectTab((currentIndex.value - 1 + parsedTabs.length) % parsedTabs.length);
  }
};
</script>

<template>
  <div class="base-tabs">
    <div role="tablist" class="tab-list" @keydown="handleKeyDown">
      <button
        v-for="(tab, index) in parsedTabs"
        :key="index"
        role="tab"
        :aria-selected="currentIndex === index"
        :aria-controls="`panel-${index}`"
        :id="`tab-${index}`"
        :tabindex="currentIndex === index ? 0 : -1"
        class="tab-button"
        :class="{ active: currentIndex === index }"
        @click="selectTab(Number(index))"
      >
        {{ tab }}
      </button>
    </div>
    
    <div 
      v-for="(_, index) in parsedTabs" 
      :key="index"
      :id="`panel-${index}`"
      role="tabpanel"
      :aria-labelledby="`tab-${index}`"
      :hidden="currentIndex !== index"
      class="tab-panel"
    >
      <slot :name="`tab-${index}`" />
    </div>
  </div>
</template>

<style>
.base-tabs {
  width: 100%;
}

.tab-list {
  display: flex;
  gap: 1rem;
  border-bottom: 2px solid var(--border-color, #232c3b);
  margin-bottom: 1.5rem;
}

.tab-button {
  background: none;
  border: none;
  padding: 0.75rem 0.5rem;
  font-family: inherit;
  font-size: 1rem;
  font-weight: 500;
  color: var(--text-muted, #8b98ab);
  cursor: pointer;
  position: relative;
  transition: all 0.2s;
  outline: none;
}

.tab-button:hover {
  color: var(--brand-primary, #56ccf2);
}

.tab-button.active {
  color: var(--brand-primary, #56ccf2);
}

.tab-button.active::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  right: 0;
  height: 2px;
  background: var(--brand-primary, #56ccf2);
}

.tab-button:focus-visible {
  box-shadow: 0 0 0 2px var(--brand-primary-soft, rgba(86, 204, 242, 0.12));
  border-radius: 4px;
}

.tab-panel {
  color: var(--text-muted, #8b98ab);
  line-height: 1.6;
}

[hidden] {
  display: none;
}
</style>
