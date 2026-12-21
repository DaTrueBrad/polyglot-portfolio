<script setup lang="ts">
import { ref, computed } from 'vue';

/**
 * BaseAvatar.ce.vue
 * A consistent avatar component with fallback support.
 */
const props = defineProps<{
  src?: string;
  name: string;
  size?: 'sm' | 'md' | 'lg';
}>();

const hasError = ref(false);

const initials = computed(() => {
  return props.name
    .split(' ')
    .map(n => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
});
</script>

<template>
  <div :class="['base-avatar', size || 'md']" :title="name">
    <img 
      v-if="src && !hasError" 
      :src="src" 
      :alt="name"
      class="avatar-img"
      @error="hasError = true"
    />
    <div v-else class="avatar-fallback" aria-hidden="true">
      {{ initials }}
    </div>
  </div>
</template>

<style>
.base-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  overflow: hidden;
  background: var(--social-bg, rgba(244, 243, 236, 0.5));
  color: var(--accent, #aa3bff);
  font-weight: 700;
  user-select: none;
  flex-shrink: 0;
  border: 2px solid var(--border, #e5e4e7);
}

.avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.avatar-fallback {
  font-family: inherit;
}

/* Sizes */
.sm { width: 32px; height: 32px; font-size: 0.75rem; }
.md { width: 48px; height: 48px; font-size: 1rem; }
.lg { width: 80px; height: 80px; font-size: 1.5rem; }
</style>
