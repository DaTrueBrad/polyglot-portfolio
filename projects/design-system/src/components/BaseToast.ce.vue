<script setup lang="ts">
/**
 * BaseToast.ce.vue
 * A simple toast notification component.
 */
defineProps<{
  message: string;
  type?: 'success' | 'error' | 'info';
  show?: boolean;
}>();

const emit = defineEmits(['close']);
</script>

<template>
  <Transition name="toast-slide">
    <div 
      v-if="show" 
      class="base-toast" 
      :class="type || 'info'"
      role="status"
      aria-live="polite"
    >
      <div class="toast-content">
        {{ message }}
      </div>
      <button class="close-btn" aria-label="Close notification" @click="emit('close')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M18 6L6 18M6 6l12 12" />
        </svg>
      </button>
    </div>
  </Transition>
</template>

<style>
.base-toast {
  position: fixed;
  bottom: 2rem;
  right: 2rem;
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.25rem;
  border-radius: 8px;
  background: var(--bg-elevated, #151a23);
  border: 1px solid var(--border-color, #232c3b);
  box-shadow: var(--shadow, 0 12px 28px rgba(0, 0, 0, 0.45));
  color: var(--text-main, #eef2f7);
  min-width: 300px;
  max-width: 450px;
  z-index: 10000;
  border-left: 4px solid var(--status-info, #56ccf2);
}

.success { border-left-color: var(--status-success, #34d399); }
.error { border-left-color: var(--status-error, #f87171); }
.info { border-left-color: var(--status-info, #56ccf2); }

.toast-content {
  flex-grow: 1;
  font-size: 0.875rem;
  font-weight: 500;
}

.close-btn {
  background: none;
  border: none;
  padding: 4px;
  cursor: pointer;
  color: var(--text-muted, #8b98ab);
  display: flex;
}

.close-btn svg {
  width: 1rem;
  height: 1rem;
}

.toast-slide-enter-active,
.toast-slide-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.toast-slide-enter-from {
  opacity: 0;
  transform: translateX(100%);
}

.toast-slide-leave-to {
  opacity: 0;
  transform: translateY(20px);
}
</style>
