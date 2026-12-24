<script setup lang="ts">
/**
 * BaseSlider.ce.vue
 *
 * Accessible, Shadow DOM–encapsulated range slider Web Component (<base-slider>).
 * Matches the obsidian + cyan (#56ccf2) + orange (#f97316) token palette.
 *
 * Features:
 * - Native <input type="range"> semantics with ARIA attributes & keyboard support.
 * - Custom dual-tone filled track and glowing thumb across WebKit & Gecko.
 * - Dispatches composed, bubbling native CustomEvent('input', { detail: { value: number } })
 *   and CustomEvent('change', { detail: { value: number } }).
 */
import { computed, ref, useId, watch } from 'vue';

export type SliderVariant = 'primary' | 'secondary';

export interface BaseSliderEventDetail {
  value: number;
  name?: string;
}

const props = withDefaults(
  defineProps<{
    label?: string;
    value?: number | string;
    min?: number | string;
    max?: number | string;
    step?: number | string;
    unit?: string;
    disabled?: boolean | string;
    showValue?: boolean | string;
    decimals?: number | string;
    variant?: SliderVariant;
    hint?: string;
    name?: string;
    ariaLabel?: string;
  }>(),
  {
    value: 50,
    min: 0,
    max: 100,
    step: 1,
    unit: '',
    disabled: false,
    showValue: true,
    variant: 'primary',
  }
);

const toBoolean = (val: boolean | string | undefined, fallback: boolean): boolean => {
  if (val === undefined) return fallback;
  if (typeof val === 'boolean') return val;
  const normalized = val.trim().toLowerCase();
  if (normalized === 'false' || normalized === '0') return false;
  return true;
};

const toNumber = (val: number | string | undefined, fallback: number): number => {
  if (val === undefined || val === '') return fallback;
  const parsed = Number(val);
  return Number.isFinite(parsed) ? parsed : fallback;
};

const uid = useId();
const sliderId = `base-slider-${uid}`;
const hintId = `${sliderId}-hint`;

const rootRef = ref<HTMLElement | null>(null);

const minNum = computed<number>(() => toNumber(props.min, 0));
const maxNum = computed<number>(() => {
  const m = toNumber(props.max, 100);
  return m >= minNum.value ? m : minNum.value;
});
const stepNum = computed<number>(() => {
  const s = toNumber(props.step, 1);
  return s > 0 ? s : 1;
});

const clampValue = (v: number): number => {
  return Math.min(maxNum.value, Math.max(minNum.value, v));
};

const currentValue = ref<number>(clampValue(toNumber(props.value, minNum.value)));

watch(
  () => [props.value, minNum.value, maxNum.value] as const,
  ([nextVal]) => {
    currentValue.value = clampValue(toNumber(nextVal, minNum.value));
  }
);

const isDisabled = computed<boolean>(() => toBoolean(props.disabled, false));
const isShowValue = computed<boolean>(() => toBoolean(props.showValue, true));
const resolvedVariant = computed<SliderVariant>(() =>
  props.variant === 'secondary' ? 'secondary' : 'primary'
);

const resolvedDecimals = computed<number>(() => {
  if (props.decimals !== undefined && props.decimals !== '') {
    const d = Number(props.decimals);
    if (Number.isFinite(d)) {
      return Math.max(0, Math.min(8, Math.floor(d)));
    }
  }
  const stepStr = String(stepNum.value);
  const dotIdx = stepStr.indexOf('.');
  return dotIdx >= 0 ? Math.min(6, stepStr.length - dotIdx - 1) : 0;
});

const formattedValue = computed<string>(() => {
  const numText = currentValue.value.toFixed(resolvedDecimals.value);
  return props.unit ? `${numText}${props.unit}` : numText;
});

const fillPercent = computed<number>(() => {
  const span = maxNum.value - minNum.value;
  if (span <= 0) return 0;
  const pct = ((currentValue.value - minNum.value) / span) * 100;
  return Math.min(100, Math.max(0, pct));
});

const dispatchSliderEvent = (type: 'input' | 'change', nextValue: number) => {
  const el = rootRef.value;
  if (!el) return;

  const rootNode = el.getRootNode();
  const target: EventTarget = rootNode instanceof ShadowRoot ? rootNode.host : el;

  const detail: BaseSliderEventDetail = {
    value: nextValue,
    ...(props.name !== undefined ? { name: props.name } : {}),
  };

  target.dispatchEvent(
    new CustomEvent<BaseSliderEventDetail>(type, {
      bubbles: true,
      composed: true,
      detail,
    })
  );
};

const handleInput = (event: Event) => {
  event.stopPropagation();
  if (isDisabled.value) return;
  const raw = Number((event.target as HTMLInputElement).value);
  if (!Number.isFinite(raw)) return;
  const next = clampValue(raw);
  currentValue.value = next;
  dispatchSliderEvent('input', next);
};

const handleChange = (event: Event) => {
  event.stopPropagation();
  if (isDisabled.value) return;
  const raw = Number((event.target as HTMLInputElement).value);
  if (!Number.isFinite(raw)) return;
  const next = clampValue(raw);
  currentValue.value = next;
  dispatchSliderEvent('change', next);
};
</script>

<template>
  <div
    ref="rootRef"
    :class="[
      'base-slider',
      `variant-${resolvedVariant}`,
      { 'is-disabled': isDisabled },
    ]"
    :style="{ '--_fill-pct': `${fillPercent}%` }"
    part="container"
  >
    <div v-if="label || isShowValue" class="slider-header" part="header">
      <label v-if="label" :for="sliderId" class="slider-label" part="label">
        {{ label }}
      </label>
      <output
        v-if="isShowValue"
        :for="sliderId"
        class="slider-readout"
        part="value"
      >
        {{ formattedValue }}
      </output>
    </div>

    <div class="slider-track-wrap" part="track-wrap">
      <input
        :id="sliderId"
        type="range"
        class="slider-input"
        part="input"
        :min="minNum"
        :max="maxNum"
        :step="stepNum"
        :value="currentValue"
        :disabled="isDisabled"
        :aria-label="!label ? ariaLabel || 'Range slider' : undefined"
        :aria-valuemin="minNum"
        :aria-valuemax="maxNum"
        :aria-valuenow="currentValue"
        :aria-valuetext="formattedValue"
        :aria-describedby="hint ? hintId : undefined"
        @input="handleInput"
        @change="handleChange"
      />
    </div>

    <p v-if="hint" :id="hintId" class="slider-hint" part="hint">
      {{ hint }}
    </p>
  </div>
</template>

<style>
:host {
  display: block;
  width: 100%;
}

.base-slider,
.base-slider *,
.base-slider *::before,
.base-slider *::after {
  box-sizing: border-box;
}

.base-slider {
  --_accent: var(--slider-accent, var(--brand-primary, #56ccf2));
  --_accent-soft: var(--brand-primary-soft, rgba(86, 204, 242, 0.16));
  --_accent-glow: rgba(86, 204, 242, 0.45);
  --_track-bg: var(--bg-tertiary, #1a212d);
  --_track-border: var(--border-color, #232c3b);
  --_readout-bg: var(--code-bg, #090b0f);

  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  width: 100%;
  font-family: inherit;
  color: var(--text-main, #eef2f7);
}

.base-slider.variant-secondary {
  --_accent: var(--slider-accent, var(--brand-secondary, #f97316));
  --_accent-soft: var(--brand-secondary-soft, rgba(249, 115, 22, 0.16));
  --_accent-glow: rgba(249, 115, 22, 0.45);
}

.slider-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.slider-label {
  font-size: 0.86rem;
  font-weight: 500;
  color: var(--text-main, #eef2f7);
  cursor: pointer;
  line-height: 1.3;
}

.slider-readout {
  margin-left: auto;
  font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, monospace);
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--_accent);
  padding: 0.12rem 0.48rem;
  border-radius: 4px;
  background-color: var(--_readout-bg);
  border: 1px solid var(--_track-border);
  font-variant-numeric: tabular-nums;
  line-height: 1.35;
  white-space: nowrap;
}

.slider-track-wrap {
  position: relative;
  display: flex;
  align-items: center;
  width: 100%;
  height: 22px;
}

.slider-input {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 6px;
  margin: 0;
  border-radius: 9999px;
  border: 1px solid var(--_track-border);
  background: linear-gradient(
    90deg,
    var(--_accent) 0%,
    var(--_accent) var(--_fill-pct, 0%),
    var(--_track-bg) var(--_fill-pct, 0%),
    var(--_track-bg) 100%
  );
  outline: none;
  cursor: pointer;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.slider-input:hover:not(:disabled) {
  border-color: var(--_accent);
}

.slider-input:focus-visible {
  border-color: var(--_accent);
  box-shadow: 0 0 0 3px var(--_accent-soft);
}

/* WebKit Thumb */
.slider-input::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #eef2f7;
  border: 2.5px solid var(--_accent);
  box-shadow:
    0 0 10px var(--_accent-glow),
    0 1px 3px rgba(0, 0, 0, 0.55);
  cursor: grab;
  transition: transform 0.15s ease, box-shadow 0.15s ease, background-color 0.15s ease;
}

.slider-input::-webkit-slider-thumb:hover {
  transform: scale(1.12);
  background: #ffffff;
}

.slider-input:active::-webkit-slider-thumb {
  cursor: grabbing;
  transform: scale(1.16);
}

/* Firefox Track & Thumb */
.slider-input::-moz-range-track {
  height: 6px;
  border-radius: 9999px;
  background: transparent;
  border: none;
}

.slider-input::-moz-range-thumb {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #eef2f7;
  border: 2.5px solid var(--_accent);
  box-shadow:
    0 0 10px var(--_accent-glow),
    0 1px 3px rgba(0, 0, 0, 0.55);
  cursor: grab;
  transition: transform 0.15s ease, box-shadow 0.15s ease, background-color 0.15s ease;
}

.slider-input::-moz-range-thumb:hover {
  transform: scale(1.12);
  background: #ffffff;
}

.slider-input:active::-moz-range-thumb {
  cursor: grabbing;
  transform: scale(1.16);
}

.slider-hint {
  margin: 0;
  font-size: 0.75rem;
  color: var(--text-muted, #8b98ab);
  line-height: 1.35;
}

.base-slider.is-disabled {
  opacity: 0.5;
}

.base-slider.is-disabled .slider-label,
.base-slider.is-disabled .slider-input {
  cursor: not-allowed;
}

.base-slider.is-disabled .slider-input::-webkit-slider-thumb {
  cursor: not-allowed;
  box-shadow: none;
  transform: none;
}

.base-slider.is-disabled .slider-input::-moz-range-thumb {
  cursor: not-allowed;
  box-shadow: none;
  transform: none;
}

@media (prefers-reduced-motion: reduce) {
  .slider-input,
  .slider-input::-webkit-slider-thumb,
  .slider-input::-moz-range-thumb {
    transition: none;
  }
}
</style>
