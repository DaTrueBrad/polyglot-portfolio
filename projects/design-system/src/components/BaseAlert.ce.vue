<script setup lang="ts">
import { computed, onMounted, ref, watch, type PropType } from 'vue';

/**
 * BaseAlert.ce.vue
 *
 * A framework-agnostic inline alert / callout banner Web Component (<base-alert>).
 * Built as a Vue 3 Custom Element with Shadow DOM encapsulation.
 *
 * Features:
 * - Semantic variants (`info`, `success`, `warning`, `error`) with distinct inline SVG icons and accent colors.
 * - Optional `title`, `message` prop, default slot for rich body content, and named `actions` slot.
 * - Uncontrolled (self-dismissing) or controlled (`open` prop) visibility with smooth fade/collapse transition.
 * - Dispatches a composed, bubbling native `CustomEvent('dismiss', { detail: { variant } })`.
 * - Accessible live-region semantics (`role="alert"` for `error`/`warning`, `role="status"` for `info`/`success`).
 */

type AlertVariant = 'info' | 'success' | 'warning' | 'error';

const VALID_VARIANTS = new Set<AlertVariant>(['info', 'success', 'warning', 'error']);

const props = defineProps({
  variant: {
    type: String as PropType<AlertVariant>,
    default: 'info',
  },
  title: {
    type: String,
    default: undefined,
  },
  message: {
    type: String,
    default: undefined,
  },
  dismissible: {
    type: [String, Boolean] as PropType<boolean | string>,
    default: false,
  },
  open: {
    type: [String, Boolean] as PropType<boolean | string | undefined>,
    default: undefined,
  },
});

const normalizeBoolean = (
  value: boolean | string | undefined,
  defaultValue = false
): boolean => {
  if (value === undefined) return defaultValue;
  if (typeof value === 'boolean') return value;
  const normalized = value.trim().toLowerCase();
  if (normalized === '' || normalized === 'true') return true;
  if (normalized === 'false') return false;
  return defaultValue;
};

const rootRef = ref<HTMLElement | null>(null);
const hasDefaultSlot = ref(false);
const hasActionsSlot = ref(false);
const internalOpen = ref(true);

const normalizedVariant = computed<AlertVariant>(() =>
  VALID_VARIANTS.has(props.variant) ? props.variant : 'info'
);

const isDismissible = computed<boolean>(() =>
  normalizeBoolean(props.dismissible, false)
);

const isControlled = computed<boolean>(() => props.open !== undefined);

const isVisible = computed<boolean>(() =>
  isControlled.value ? normalizeBoolean(props.open, true) : internalOpen.value
);

const alertRole = computed<'alert' | 'status'>(() =>
  normalizedVariant.value === 'error' || normalizedVariant.value === 'warning'
    ? 'alert'
    : 'status'
);

const hasAssignedContent = (slot: HTMLSlotElement | null): boolean => {
  if (!slot) return false;
  return slot
    .assignedNodes({ flatten: true })
    .some(
      (node) =>
        node.nodeType === Node.ELEMENT_NODE ||
        (node.nodeType === Node.TEXT_NODE && (node.textContent?.trim().length ?? 0) > 0)
    );
};

const handleDefaultSlotChange = (event?: Event) => {
  const slot =
    event?.target instanceof HTMLSlotElement
      ? event.target
      : rootRef.value?.querySelector<HTMLSlotElement>('slot:not([name])') ?? null;
  hasDefaultSlot.value = hasAssignedContent(slot);
};

const handleActionsSlotChange = (event?: Event) => {
  const slot =
    event?.target instanceof HTMLSlotElement
      ? event.target
      : rootRef.value?.querySelector<HTMLSlotElement>('slot[name="actions"]') ?? null;
  hasActionsSlot.value = hasAssignedContent(slot);
};

const syncSlotStates = () => {
  handleDefaultSlotChange();
  handleActionsSlotChange();
};

const handleDismiss = () => {
  rootRef.value?.dispatchEvent(
    new CustomEvent('dismiss', {
      bubbles: true,
      composed: true,
      detail: { variant: normalizedVariant.value },
    })
  );

  if (!isControlled.value) {
    internalOpen.value = false;
  }
};

onMounted(() => {
  syncSlotStates();
});

watch(
  isVisible,
  (visible) => {
    if (visible) {
      syncSlotStates();
    }
  },
  { flush: 'post' }
);
</script>

<template>
  <Transition name="alert-collapse">
    <div
      v-if="isVisible"
      ref="rootRef"
      :class="['alert-wrapper', `variant-${normalizedVariant}`]"
    >
      <div class="alert-inner">
        <div class="base-alert" :role="alertRole">
          <span class="alert-icon" aria-hidden="true">
            <!-- Info icon -->
            <svg
              v-if="normalizedVariant === 'info'"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <line x1="12" y1="16" x2="12" y2="12" />
              <line x1="12" y1="8" x2="12.01" y2="8" />
            </svg>

            <!-- Success icon -->
            <svg
              v-else-if="normalizedVariant === 'success'"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <path d="m9 12 2 2 4-4" />
            </svg>

            <!-- Warning icon -->
            <svg
              v-else-if="normalizedVariant === 'warning'"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="m10.29 3.86-8.48 14.14A2 2 0 0 0 3.53 21h16.94a2 2 0 0 0 1.72-3L13.71 3.86a2 2 0 0 0-3.42 0Z" />
              <line x1="12" y1="9" x2="12" y2="13" />
              <line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>

            <!-- Error icon -->
            <svg
              v-else
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <line x1="15" y1="9" x2="9" y2="15" />
              <line x1="9" y1="9" x2="15" y2="15" />
            </svg>
          </span>

          <div class="alert-content">
            <div v-if="title" class="alert-title">{{ title }}</div>
            <p v-if="message" class="alert-message">{{ message }}</p>
            <div :class="['alert-body', { 'is-empty': !hasDefaultSlot }]">
              <slot @slotchange="handleDefaultSlotChange" />
            </div>
            <div :class="['alert-actions', { 'is-empty': !hasActionsSlot }]">
              <slot
                name="actions"
                @slotchange="handleActionsSlotChange"
              />
            </div>
          </div>

          <button
            v-if="isDismissible"
            type="button"
            class="alert-dismiss"
            aria-label="Dismiss alert"
            @click="handleDismiss"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style>
:host {
  display: block;
  width: 100%;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

.alert-wrapper {
  --_alert-accent: var(--status-info, #56ccf2);
  --_alert-tint: rgba(86, 204, 242, 0.12);
  --_alert-border-tint: rgba(86, 204, 242, 0.32);

  display: grid;
  grid-template-rows: 1fr;
  opacity: 1;
  width: 100%;
}

.alert-inner {
  overflow: hidden;
  min-height: 0;
}

/* Variant palettes */
.variant-info {
  --_alert-accent: var(--status-info, #56ccf2);
  --_alert-tint: rgba(86, 204, 242, 0.12);
  --_alert-border-tint: rgba(86, 204, 242, 0.32);
}

.variant-success {
  --_alert-accent: var(--status-success, #34d399);
  --_alert-tint: rgba(52, 211, 153, 0.12);
  --_alert-border-tint: rgba(52, 211, 153, 0.32);
}

.variant-warning {
  --_alert-accent: var(--status-warning, #fb923c);
  --_alert-tint: rgba(251, 146, 60, 0.12);
  --_alert-border-tint: rgba(251, 146, 60, 0.35);
}

.variant-error {
  --_alert-accent: var(--status-error, #f87171);
  --_alert-tint: rgba(248, 113, 113, 0.12);
  --_alert-border-tint: rgba(248, 113, 113, 0.35);
}

.base-alert {
  display: flex;
  align-items: flex-start;
  gap: 0.875rem;
  width: 100%;
  padding: 0.875rem 1rem;
  border-radius: 10px;
  font-family: inherit;
  color: var(--text-main, #eef2f7);
  background-color: var(--bg-secondary, #11151c);
  background-image: linear-gradient(var(--_alert-tint), var(--_alert-tint));
  background: color-mix(
    in srgb,
    var(--_alert-accent) 12%,
    var(--bg-secondary, #11151c)
  );
  border: 1px solid var(--border-color, #232c3b);
  border-color: var(--_alert-border-tint);
  border-color: color-mix(
    in srgb,
    var(--_alert-accent) 32%,
    var(--border-color, #232c3b)
  );
  border-left: 4px solid var(--_alert-accent);
  line-height: 1.5;
}

.alert-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 1.25rem;
  height: 1.25rem;
  margin-top: 0.125rem;
  color: var(--_alert-accent);
}

.alert-icon svg {
  width: 100%;
  height: 100%;
  display: block;
}

.alert-content {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  flex: 1 1 auto;
  min-width: 0;
}

.alert-title {
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.35;
  color: var(--text-main, #eef2f7);
}

.alert-message,
.alert-body {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted, #8b98ab);
  word-wrap: break-word;
}

.alert-body ::slotted(*:first-child) {
  margin-top: 0;
}

.alert-body ::slotted(*:last-child) {
  margin-bottom: 0;
}

.alert-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.alert-body.is-empty,
.alert-actions.is-empty {
  display: none;
}

.alert-dismiss {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 1.75rem;
  height: 1.75rem;
  margin: -0.125rem -0.25rem -0.125rem 0;
  padding: 0;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  color: var(--text-muted, #8b98ab);
  cursor: pointer;
  transition:
    color 0.15s ease,
    background-color 0.15s ease,
    border-color 0.15s ease;
}

.alert-dismiss svg {
  width: 1rem;
  height: 1rem;
  display: block;
}

.alert-dismiss:hover {
  color: var(--text-main, #eef2f7);
  background-color: rgba(255, 255, 255, 0.08);
  background-color: color-mix(in srgb, var(--_alert-accent) 18%, transparent);
}

.alert-dismiss:focus-visible {
  outline: 2px solid var(--_alert-accent);
  outline-offset: 2px;
  color: var(--text-main, #eef2f7);
}

/* Smooth fade & collapse transition */
.alert-collapse-enter-active,
.alert-collapse-leave-active {
  transition:
    grid-template-rows 0.25s cubic-bezier(0.4, 0, 0.2, 1),
    opacity 0.2s cubic-bezier(0.4, 0, 0.2, 1),
    transform 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.alert-collapse-enter-from,
.alert-collapse-leave-to {
  grid-template-rows: 0fr;
  opacity: 0;
  transform: translateY(-4px);
}

@media (prefers-reduced-motion: reduce) {
  .alert-collapse-enter-active,
  .alert-collapse-leave-active,
  .alert-dismiss {
    transition: none;
  }
}
</style>
