<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue';

/**
 * BaseModal.ce.vue
 * An accessible modal dialog with focus trapping and keyboard support.
 */
const props = defineProps<{
  show: boolean;
  title?: string;
}>();

const emit = defineEmits<{
  (e: 'close'): void
}>();

const modalRef = ref<HTMLElement | null>(null);

const closeModal = () => {
  // Use native dispatch if emit is not bubbling correctly as a CustomEvent
  const event = new CustomEvent('close', {
    bubbles: true,
    composed: true,
    detail: {}
  });
  modalRef.value?.dispatchEvent(event);
  emit('close');
};

const handleEscape = (e: KeyboardEvent) => {
  if (e.key === 'Escape' && props.show) {
    closeModal();
  }
};

const trapFocus = (e: KeyboardEvent) => {
  if (!modalRef.value) return;
  
  const focusableElements = modalRef.value.querySelectorAll(
    'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
  );
  const firstElement = focusableElements[0] as HTMLElement;
  const lastElement = focusableElements[focusableElements.length - 1] as HTMLElement;

  if (e.key === 'Tab') {
    if (e.shiftKey) {
      if (document.activeElement === firstElement) {
        lastElement.focus();
        e.preventDefault();
      }
    } else {
      if (document.activeElement === lastElement) {
        firstElement.focus();
        e.preventDefault();
      }
    }
  }
};

onMounted(() => {
  document.addEventListener('keydown', handleEscape);
});

onUnmounted(() => {
  document.removeEventListener('keydown', handleEscape);
  document.body.style.overflow = '';
});

watch(() => props.show, (isVisible) => {
  if (isVisible) {
    document.body.style.overflow = 'hidden';
    setTimeout(() => {
      const closeButton = modalRef.value?.querySelector('.close-button') as HTMLElement;
      closeButton?.focus();
    }, 0);
  } else {
    document.body.style.overflow = '';
  }
});
</script>

<template>
  <Transition name="modal-fade">
    <div v-if="show" class="modal-backdrop" @click="closeModal" @keydown="trapFocus">
      <div 
        ref="modalRef"
        class="modal-container" 
        role="dialog" 
        aria-modal="true" 
        :aria-labelledby="title ? 'modal-title' : undefined"
        @click.stop
      >
        <header class="modal-header">
          <h2 v-if="title" id="modal-title" class="modal-title">{{ title }}</h2>
          <button class="close-button" aria-label="Close Modal" @click="closeModal">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M18 6L6 18M6 6l12 12" />
            </svg>
          </button>
        </header>

        <main class="modal-body">
          <slot />
        </main>

        <div class="modal-footer" v-if="$slots.footer">
          <slot name="footer" />
        </div>
      </div>
    </div>
  </Transition>
</template>

<style>
:host {
  display: contents;
}

.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
  padding: 1.5rem;
  backdrop-filter: blur(4px);
}

.modal-container {
  background: var(--bg, #fff);
  width: 100%;
  max-width: 500px;
  border-radius: 12px;
  box-shadow: var(--shadow);
  display: flex;
  flex-direction: column;
  max-height: 90vh;
}

.modal-header {
  padding: 1rem 1.5rem;
  border-bottom: 1px solid var(--border, #e5e4e7);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.modal-title {
  margin: 0;
  font-size: 1.25rem;
  color: var(--text-h, #08060d);
}

.close-button {
  background: none;
  border: none;
  padding: 0.5rem;
  cursor: pointer;
  color: var(--text, #6b6375);
  border-radius: 8px;
  transition: all 0.2s;
}

.close-button:hover {
  background: var(--accent-bg, rgba(170, 59, 255, 0.1));
  color: var(--accent, #aa3bff);
}

.close-button svg {
  width: 1.25rem;
  height: 1.25rem;
}

.modal-body {
  padding: 1.5rem;
  overflow-y: auto;
  color: var(--text, #6b6375);
}

.modal-footer {
  padding: 1rem 1.5rem;
  border-top: 1px solid var(--border, #e5e4e7);
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
}

.modal-fade-enter-active,
.modal-fade-leave-active {
  transition: opacity 0.3s ease;
}

.modal-fade-enter-from,
.modal-fade-leave-to {
  opacity: 0;
}
</style>
