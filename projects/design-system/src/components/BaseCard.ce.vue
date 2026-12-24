<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';

/**
 * BaseCard.ce.vue
 *
 * A framework-agnostic container Web Component (<base-card>) supporting
 * glassmorphism, elevation, and outlined surface variants, optional header
 * and footer slots, configurable padding, and interactive keyboard/pointer
 * selection via a composed `select` CustomEvent.
 */

type CardVariant = 'default' | 'glass' | 'outlined' | 'elevated';
type CardPadding = 'none' | 'sm' | 'md' | 'lg';

const VALID_VARIANTS = new Set<CardVariant>(['default', 'glass', 'outlined', 'elevated']);
const VALID_PADDINGS = new Set<CardPadding>(['none', 'sm', 'md', 'lg']);

const props = withDefaults(
  defineProps<{
    variant?: CardVariant;
    interactive?: boolean | string;
    padding?: CardPadding;
  }>(),
  {
    variant: 'default',
    interactive: false,
    padding: 'md',
  }
);

const cardRef = ref<HTMLElement | null>(null);
const hasHeader = ref(false);
const hasFooter = ref(false);

const normalizedVariant = computed<CardVariant>(() =>
  VALID_VARIANTS.has(props.variant) ? props.variant : 'default'
);

const normalizedPadding = computed<CardPadding>(() =>
  VALID_PADDINGS.has(props.padding) ? props.padding : 'md'
);

const isInteractive = computed<boolean>(() => {
  if (typeof props.interactive === 'boolean') return props.interactive;
  const normalized = props.interactive.trim().toLowerCase();
  if (normalized === '' || normalized === 'true' || normalized === 'interactive') return true;
  if (normalized === 'false') return false;
  return Boolean(normalized);
});

const cardClasses = computed(() => [
  'base-card',
  `variant-${normalizedVariant.value}`,
  `padding-${normalizedPadding.value}`,
  { 'is-interactive': isInteractive.value },
]);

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

const handleHeaderSlotChange = (event: Event) => {
  hasHeader.value = hasAssignedContent(
    event.target instanceof HTMLSlotElement ? event.target : null
  );
};

const handleFooterSlotChange = (event: Event) => {
  hasFooter.value = hasAssignedContent(
    event.target instanceof HTMLSlotElement ? event.target : null
  );
};

const dispatchSelect = () => {
  if (!isInteractive.value || !cardRef.value) return;
  cardRef.value.dispatchEvent(
    new CustomEvent('select', {
      bubbles: true,
      composed: true,
      detail: {},
    })
  );
};

const handleClick = () => {
  dispatchSelect();
};

const handleKeydown = (event: KeyboardEvent) => {
  if (!isInteractive.value) return;
  if (event.target !== cardRef.value) return;
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    dispatchSelect();
  }
};

onMounted(() => {
  hasHeader.value = hasAssignedContent(
    cardRef.value?.querySelector<HTMLSlotElement>('slot[name="header"]') ?? null
  );
  hasFooter.value = hasAssignedContent(
    cardRef.value?.querySelector<HTMLSlotElement>('slot[name="footer"]') ?? null
  );
});
</script>

<template>
  <div
    ref="cardRef"
    :class="cardClasses"
    :role="isInteractive ? 'button' : undefined"
    :tabindex="isInteractive ? 0 : undefined"
    @click="handleClick"
    @keydown="handleKeydown"
  >
    <div :class="['card-header', { 'is-empty': !hasHeader }]">
      <slot name="header" @slotchange="handleHeaderSlotChange" />
    </div>
    <div class="card-body">
      <slot />
    </div>
    <div :class="['card-footer', { 'is-empty': !hasFooter }]">
      <slot name="footer" @slotchange="handleFooterSlotChange" />
    </div>
  </div>
</template>

<style>
:host {
  display: block;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

.base-card {
  --_card-pad: 1.5rem;
  --_card-divider: var(--border-color, #232c3b);

  display: flex;
  flex-direction: column;
  width: 100%;
  border-radius: 16px;
  overflow: hidden;
  color: var(--text-main, #eef2f7);
  background: var(--card-bg, var(--bg-secondary, #11151c));
  border: 1px solid var(--border-color, #232c3b);
  transition:
    transform var(--transition-smooth, 0.3s cubic-bezier(0.4, 0, 0.2, 1)),
    border-color var(--transition-smooth, 0.3s cubic-bezier(0.4, 0, 0.2, 1)),
    box-shadow var(--transition-smooth, 0.3s cubic-bezier(0.4, 0, 0.2, 1)),
    background-color var(--transition-smooth, 0.3s cubic-bezier(0.4, 0, 0.2, 1));
}

/* Padding scales */
.padding-none {
  --_card-pad: 0;
}

.padding-sm {
  --_card-pad: 0.75rem;
}

.padding-md {
  --_card-pad: 1.5rem;
}

.padding-lg {
  --_card-pad: 2rem;
}

/* Variants */
.variant-default {
  background: var(--card-bg, var(--bg-secondary, #11151c));
  border: 1px solid var(--border-color, #232c3b);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.24);
}

.variant-default:hover {
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.32);
}

.variant-glass {
  --_card-divider: rgba(255, 255, 255, 0.1);

  background: rgba(17, 21, 28, 0.55);
  background: color-mix(in srgb, var(--card-bg, var(--bg-secondary, #11151c)) 55%, transparent);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.12);
  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.32),
    inset 0 1px 0 rgba(255, 255, 255, 0.1);
}

.variant-glass:hover {
  box-shadow:
    0 12px 36px rgba(0, 0, 0, 0.38),
    inset 0 1px 0 rgba(255, 255, 255, 0.14);
}

.variant-outlined {
  background: transparent;
  border: 1.5px solid var(--border-color, #232c3b);
  box-shadow: none;
}

.variant-elevated {
  background: var(--bg-elevated, #151a23);
  border: 1px solid var(--border-color, #232c3b);
  border-color: color-mix(in srgb, var(--border-color, #232c3b) 65%, transparent);
  box-shadow:
    0 10px 25px -5px rgba(0, 0, 0, 0.45),
    0 8px 10px -6px rgba(0, 0, 0, 0.3);
}

.variant-elevated:hover {
  box-shadow:
    0 16px 32px -6px rgba(0, 0, 0, 0.5),
    0 10px 14px -6px rgba(0, 0, 0, 0.35);
}

/* Interactive state */
.base-card.is-interactive {
  cursor: pointer;
}

.base-card.is-interactive:hover {
  transform: translateY(-4px);
  border-color: var(--brand-primary, #56ccf2);
  box-shadow:
    0 16px 32px -8px rgba(0, 0, 0, 0.48),
    0 0 0 1px rgba(86, 204, 242, 0.22),
    0 0 24px -4px rgba(86, 204, 242, 0.28),
    0 0 36px -12px rgba(249, 115, 22, 0.22);
  box-shadow:
    0 16px 32px -8px rgba(0, 0, 0, 0.48),
    0 0 0 1px color-mix(in srgb, var(--brand-primary, #56ccf2) 25%, transparent),
    0 0 24px -4px color-mix(in srgb, var(--brand-primary, #56ccf2) 30%, transparent),
    0 0 36px -12px color-mix(in srgb, var(--brand-secondary, #f97316) 24%, transparent);
}

.base-card.is-interactive:active {
  transform: translateY(-1px);
}

.base-card.is-interactive:focus-visible {
  outline: 2px solid var(--brand-primary, #56ccf2);
  outline-offset: 3px;
}

/* Slots */
.card-header {
  padding: calc(var(--_card-pad) * 0.75) var(--_card-pad);
  border-bottom: 1px solid var(--_card-divider);
  color: var(--text-main, #eef2f7);
  font-weight: 600;
}

.card-body {
  flex: 1 1 auto;
  padding: var(--_card-pad);
  color: var(--text-main, #eef2f7);
  line-height: 1.6;
}

.card-footer {
  padding: calc(var(--_card-pad) * 0.75) var(--_card-pad);
  border-top: 1px solid var(--_card-divider);
  color: var(--text-muted, #8b98ab);
  font-size: 0.875rem;
}

.card-header.is-empty,
.card-footer.is-empty {
  display: none;
}

/* Normalize default margins of slotted children so card spacing stays balanced */
.card-header ::slotted(*),
.card-footer ::slotted(*) {
  margin: 0;
}

.card-body ::slotted(*:first-child) {
  margin-top: 0;
}

.card-body ::slotted(*:last-child) {
  margin-bottom: 0;
}

@media (prefers-reduced-motion: reduce) {
  .base-card {
    transition: none;
  }

  .base-card.is-interactive:hover,
  .base-card.is-interactive:active {
    transform: none;
  }
}
</style>
