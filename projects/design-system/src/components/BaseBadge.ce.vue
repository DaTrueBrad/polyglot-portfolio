<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';

/**
 * BaseBadge.ce.vue
 * Compact, non-interactive status, label, or counter badge designed for
 * cross-framework use as the <base-badge> Web Component.
 */

export type BadgeVariant =
  | 'primary'
  | 'secondary'
  | 'success'
  | 'warning'
  | 'error'
  | 'neutral';

export type BadgeSize = 'sm' | 'md' | 'lg';

const VALID_VARIANTS = [
  'primary',
  'secondary',
  'success',
  'warning',
  'error',
  'neutral',
] as const satisfies readonly BadgeVariant[];

const VALID_SIZES = ['sm', 'md', 'lg'] as const satisfies readonly BadgeSize[];

const props = withDefaults(
  defineProps<{
    variant?: BadgeVariant;
    size?: BadgeSize;
    pill?: boolean | string;
    dot?: boolean | string;
    pulse?: boolean | string;
    label?: string;
  }>(),
  {
    variant: 'primary',
    size: 'md',
    pill: true,
    dot: false,
    pulse: false,
  }
);

const toBoolean = (value: boolean | string | undefined, defaultValue: boolean): boolean => {
  if (value === undefined) return defaultValue;
  if (typeof value === 'boolean') return value;
  const normalized = value.trim().toLowerCase();
  if (normalized === 'false' || normalized === '0') return false;
  return true;
};

const resolvedVariant = computed<BadgeVariant>(() =>
  VALID_VARIANTS.includes(props.variant) ? props.variant : 'primary'
);

const resolvedSize = computed<BadgeSize>(() =>
  VALID_SIZES.includes(props.size) ? props.size : 'md'
);

const isPill = computed(() => toBoolean(props.pill, true));
const isDot = computed(() => toBoolean(props.dot, false));
const isPulse = computed(() => isDot.value && toBoolean(props.pulse, false));

const rootRef = ref<HTMLElement | null>(null);
const hasSlottedContent = ref(false);

const syncSlotContent = (slot: HTMLSlotElement | null) => {
  if (!slot) {
    hasSlottedContent.value = false;
    return;
  }
  const nodes = slot.assignedNodes({ flatten: true });
  hasSlottedContent.value = nodes.some((node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      return (node.textContent ?? '').trim().length > 0;
    }
    return node.nodeType === Node.ELEMENT_NODE;
  });
};

const handleSlotChange = (event: Event) => {
  syncSlotContent(event.target instanceof HTMLSlotElement ? event.target : null);
};

onMounted(() => {
  syncSlotContent(rootRef.value?.querySelector<HTMLSlotElement>('slot') ?? null);
});

const hasContent = computed(
  () => hasSlottedContent.value || (props.label !== undefined && props.label.length > 0)
);

const badgeClasses = computed(() => [
  'base-badge',
  `base-badge--${resolvedVariant.value}`,
  `base-badge--${resolvedSize.value}`,
  {
    'base-badge--pill': isPill.value,
    'base-badge--rounded': !isPill.value,
    'base-badge--dot-only': isDot.value && !hasContent.value,
  },
]);
</script>

<template>
  <span ref="rootRef" :class="badgeClasses" part="badge">
    <span
      v-if="isDot"
      class="badge-dot"
      aria-hidden="true"
      part="dot"
    >
      <span v-if="isPulse" class="badge-dot-ring" aria-hidden="true"></span>
    </span>
    <span
      v-show="hasContent"
      class="badge-content"
      part="content"
    >
      <slot @slotchange="handleSlotChange">{{ label }}</slot>
    </span>
  </span>
</template>

<style>
/**
 * Shadow DOM styles for <base-badge>.
 * Uses CSS custom properties inherited from the host document so the badge
 * integrates seamlessly with the portfolio's dark obsidian theme while
 * remaining readable and customizable anywhere via fallbacks.
 */
:host {
  display: inline-flex;
  vertical-align: middle;
}

.base-badge {
  --_badge-accent: var(--brand-primary, #56ccf2);
  --_badge-bg: var(--brand-primary-soft, rgba(86, 204, 242, 0.12));
  --_badge-border: var(--brand-primary-border, rgba(86, 204, 242, 0.35));
  --_badge-color: var(--_badge-accent);
  --_badge-dot: var(--_badge-accent);

  box-sizing: border-box;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--badge-border, var(--_badge-border));
  background-color: var(--badge-bg, var(--_badge-bg));
  color: var(--badge-color, var(--_badge-color));
  font-family: var(--badge-font-family, inherit);
  font-weight: var(--badge-font-weight, 600);
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.015em;
  white-space: nowrap;
  vertical-align: middle;
  transition:
    background-color 0.2s ease,
    border-color 0.2s ease,
    color 0.2s ease;
}

/* Shape */
.base-badge--pill {
  border-radius: var(--badge-radius, 9999px);
}

.base-badge--rounded {
  border-radius: var(--badge-radius, 0.375rem);
}

/* Sizes */
.base-badge--sm {
  font-size: 0.6875rem;
  line-height: 1.25;
  padding: 0.125rem 0.5rem;
  gap: 0.3125rem;
}

.base-badge--md {
  font-size: 0.75rem;
  line-height: 1.3;
  padding: 0.1875rem 0.625rem;
  gap: 0.375rem;
}

.base-badge--lg {
  font-size: 0.875rem;
  line-height: 1.35;
  padding: 0.25rem 0.75rem;
  gap: 0.5rem;
}

/* Dot-only spacing */
.base-badge--dot-only {
  gap: 0;
}

.base-badge--dot-only.base-badge--sm {
  padding: 0.25rem;
}

.base-badge--dot-only.base-badge--md {
  padding: 0.3125rem;
}

.base-badge--dot-only.base-badge--lg {
  padding: 0.375rem;
}

/* Variants */
.base-badge--primary {
  --_badge-accent: var(--brand-primary, #56ccf2);
  --_badge-bg: var(--brand-primary-soft, rgba(86, 204, 242, 0.12));
  --_badge-border: var(--brand-primary-border, rgba(86, 204, 242, 0.35));
  --_badge-color: var(--_badge-accent);
  --_badge-dot: var(--_badge-accent);
}

.base-badge--secondary {
  --_badge-accent: var(--brand-secondary, #f97316);
  --_badge-bg: var(--brand-secondary-soft, rgba(249, 115, 22, 0.12));
  --_badge-border: var(--brand-secondary-border, rgba(249, 115, 22, 0.35));
  --_badge-color: var(--_badge-accent);
  --_badge-dot: var(--_badge-accent);
}

.base-badge--success {
  --_badge-accent: var(--status-success, #34d399);
  --_badge-bg: rgba(52, 211, 153, 0.12);
  --_badge-border: rgba(52, 211, 153, 0.35);
  --_badge-color: var(--_badge-accent);
  --_badge-dot: var(--_badge-accent);
}

.base-badge--warning {
  --_badge-accent: var(--status-warning, #fb923c);
  --_badge-bg: rgba(251, 146, 60, 0.12);
  --_badge-border: rgba(251, 146, 60, 0.35);
  --_badge-color: var(--_badge-accent);
  --_badge-dot: var(--_badge-accent);
}

.base-badge--error {
  --_badge-accent: var(--status-error, #f87171);
  --_badge-bg: rgba(248, 113, 113, 0.12);
  --_badge-border: rgba(248, 113, 113, 0.35);
  --_badge-color: var(--_badge-accent);
  --_badge-dot: var(--_badge-accent);
}

.base-badge--neutral {
  --_badge-bg: var(--bg-tertiary, #1a212d);
  --_badge-border: rgba(139, 152, 171, 0.35);
  --_badge-color: var(--text-muted, #8b98ab);
  --_badge-dot: var(--text-muted, #8b98ab);
}

@supports (color: color-mix(in srgb, #000 50%, transparent)) {
  .base-badge--primary,
  .base-badge--secondary,
  .base-badge--success,
  .base-badge--warning,
  .base-badge--error {
    --_badge-bg: color-mix(in srgb, var(--_badge-accent) 12%, transparent);
    --_badge-border: color-mix(in srgb, var(--_badge-accent) 35%, transparent);
  }

  .base-badge--neutral {
    --_badge-border: color-mix(in srgb, var(--text-muted, #8b98ab) 35%, transparent);
  }
}

/* Status indicator dot */
.badge-dot {
  position: relative;
  display: inline-flex;
  flex-shrink: 0;
  border-radius: 9999px;
  background-color: var(--badge-dot-color, var(--_badge-dot));
}

.base-badge--sm .badge-dot {
  width: 0.375rem;
  height: 0.375rem;
}

.base-badge--md .badge-dot {
  width: 0.4375rem;
  height: 0.4375rem;
}

.base-badge--lg .badge-dot {
  width: 0.5rem;
  height: 0.5rem;
}

.badge-dot-ring {
  position: absolute;
  inset: 0;
  border-radius: 9999px;
  background-color: inherit;
  opacity: 0.75;
  animation: badge-pulse 1.6s cubic-bezier(0, 0, 0.2, 1) infinite;
}

.badge-content {
  display: inline-flex;
  align-items: center;
}

@keyframes badge-pulse {
  0% {
    transform: scale(1);
    opacity: 0.75;
  }

  75%,
  100% {
    transform: scale(2.4);
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .badge-dot-ring {
    animation: none;
    opacity: 0;
  }

  .base-badge {
    transition: none;
  }
}
</style>
