<script setup lang="ts">
import { computed } from 'vue';

/**
 * BaseSkeleton.ce.vue
 * A framework-agnostic, accessible loading placeholder Web Component.
 * Supports text, circle, rect, and rounded variants with a GPU-friendly
 * shimmer animation and reduced-motion respect.
 */
type SkeletonVariant = 'text' | 'circle' | 'rect' | 'rounded';

const props = withDefaults(
  defineProps<{
    variant?: SkeletonVariant;
    width?: string;
    height?: string;
    lines?: number | string;
    animated?: boolean | string;
    label?: string;
  }>(),
  {
    variant: 'text',
    lines: 1,
    animated: true,
    label: 'Loading...',
  }
);

const VALID_VARIANTS = new Set<SkeletonVariant>(['text', 'circle', 'rect', 'rounded']);

const resolvedVariant = computed<SkeletonVariant>(() => {
  return props.variant && VALID_VARIANTS.has(props.variant) ? props.variant : 'text';
});

const normalizedLines = computed<number>(() => {
  if (resolvedVariant.value !== 'text') return 1;
  const parsed = typeof props.lines === 'string' ? Number.parseInt(props.lines, 10) : props.lines;
  if (typeof parsed !== 'number' || Number.isNaN(parsed) || parsed < 1) return 1;
  return Math.floor(parsed);
});

const isAnimated = computed<boolean>(() => {
  if (typeof props.animated === 'boolean') return props.animated;
  if (typeof props.animated === 'string') {
    const normalized = props.animated.trim().toLowerCase();
    return normalized !== 'false' && normalized !== '0';
  }
  return true;
});

const resolvedLabel = computed<string>(() => {
  return props.label?.trim() || 'Loading...';
});

const containerStyle = computed(() => {
  const styles: Record<string, string> = {};
  if (props.width && resolvedVariant.value !== 'circle') {
    styles.width = props.width;
  }
  return styles;
});

const itemStyle = computed(() => {
  const styles: Record<string, string> = {};
  if (resolvedVariant.value === 'circle' && props.width) {
    styles.width = props.width;
  }
  if (props.height) {
    styles.height = props.height;
  }
  return styles;
});

const isMultiLine = computed<boolean>(() => {
  return resolvedVariant.value === 'text' && normalizedLines.value > 1;
});
</script>

<template>
  <div
    class="skeleton-group"
    :class="[`is-${resolvedVariant}`, { 'is-multiline': isMultiLine }]"
    :style="containerStyle"
    role="status"
    aria-busy="true"
    :aria-label="resolvedLabel"
  >
    <span
      v-for="line in normalizedLines"
      :key="line"
      class="skeleton-item"
      :class="[
        `variant-${resolvedVariant}`,
        {
          'is-animated': isAnimated,
          'is-last-line': isMultiLine && line === normalizedLines,
        },
      ]"
      :style="itemStyle"
      aria-hidden="true"
    />
  </div>
</template>

<style>
:host {
  display: block;
  width: 100%;
  box-sizing: border-box;
}

:host([variant='circle']) {
  display: inline-block;
  width: auto;
  vertical-align: middle;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

.skeleton-group {
  display: flex;
  flex-direction: column;
  width: 100%;
}

.skeleton-group.is-circle {
  display: inline-flex;
  width: auto;
}

.skeleton-group.is-multiline {
  gap: 0.5rem;
}

.skeleton-item {
  position: relative;
  display: block;
  overflow: hidden;
  background-color: var(--bg-secondary, #11151c);
  border: 1px solid var(--border-color, #232c3b);
}

/* Variant defaults */
.variant-text {
  width: 100%;
  height: 1rem;
  border-radius: 6px;
}

.variant-text.is-last-line {
  width: 75%;
}

.variant-circle {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  flex-shrink: 0;
}

.variant-rect {
  width: 100%;
  height: 120px;
  border-radius: 0;
}

.variant-rounded {
  width: 100%;
  height: 120px;
  border-radius: 12px;
}

/* GPU-friendly shimmer wave using transform */
.skeleton-item.is-animated::after {
  content: '';
  position: absolute;
  inset: 0;
  transform: translateX(-100%);
  background: linear-gradient(
    90deg,
    transparent 0%,
    var(--bg-tertiary, #1a212d) 50%,
    transparent 100%
  );
  opacity: 0.7;
  animation: base-skeleton-shimmer 1.6s ease-in-out infinite;
  will-change: transform;
}

@keyframes base-skeleton-shimmer {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(100%);
  }
}

@media (prefers-reduced-motion: reduce) {
  .skeleton-item.is-animated::after {
    animation: none;
    display: none;
  }
}
</style>
