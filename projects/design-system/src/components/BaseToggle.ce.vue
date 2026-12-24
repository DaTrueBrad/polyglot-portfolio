<script setup lang="ts">
/**
 * BaseToggle.ce.vue
 *
 * Framework-agnostic accessible switch Web Component (<base-toggle>).
 * Built as a Vue 3 Custom Element with Shadow DOM encapsulation.
 *
 * Features:
 * - Native `<button type="button" role="switch">` semantics and keyboard support (Space/Enter).
 * - Backward-compatible `active` prop alias normalized alongside `checked`.
 * - Dispatches a composed, bubbling native `CustomEvent('change')` with `{ checked, name? }`.
 * - Semantic CSS custom properties with sensible dark-theme fallbacks and `sm`/`md`/`lg` sizes.
 */
import { computed, ref, useId, watch } from 'vue';

const props = withDefaults(
  defineProps<{
    checked?: boolean | string;
    active?: boolean | string;
    label?: string;
    description?: string;
    disabled?: boolean | string;
    size?: 'sm' | 'md' | 'lg';
    name?: string;
  }>(),
  {
    checked: undefined,
    active: undefined,
    disabled: false,
    size: 'md',
  }
);

const normalizeBoolean = (value: boolean | string | undefined): boolean => {
  return value === true || value === '' || value === 'true';
};

const resolveChecked = (
  checkedProp: boolean | string | undefined,
  activeProp: boolean | string | undefined
): boolean => {
  if (checkedProp !== undefined) {
    return normalizeBoolean(checkedProp);
  }
  return normalizeBoolean(activeProp);
};

const rootRef = ref<HTMLElement | null>(null);
const uid = useId();
const switchId = `base-toggle-${uid}`;
const labelId = `${switchId}-label`;
const descriptionId = `${switchId}-description`;

const isChecked = ref<boolean>(resolveChecked(props.checked, props.active));
const isDisabled = computed<boolean>(() => normalizeBoolean(props.disabled));
const resolvedSize = computed<'sm' | 'md' | 'lg'>(() =>
  props.size === 'sm' || props.size === 'lg' ? props.size : 'md'
);

watch(
  () => [props.checked, props.active] as const,
  ([nextChecked, nextActive]) => {
    isChecked.value = resolveChecked(nextChecked, nextActive);
  }
);

const toggle = () => {
  if (isDisabled.value) return;

  isChecked.value = !isChecked.value;

  const detail: { checked: boolean; name?: string } = {
    checked: isChecked.value,
    ...(props.name !== undefined ? { name: props.name } : {}),
  };

  rootRef.value?.dispatchEvent(
    new CustomEvent('change', {
      bubbles: true,
      composed: true,
      detail,
    })
  );
};

const handleKeydown = (event: KeyboardEvent) => {
  if (event.key === ' ' || event.key === 'Enter') {
    event.preventDefault();
    toggle();
  }
};
</script>

<template>
  <div
    ref="rootRef"
    :class="[
      'base-toggle',
      `size-${resolvedSize}`,
      { 'is-checked': isChecked, 'is-disabled': isDisabled },
    ]"
  >
    <button
      :id="switchId"
      type="button"
      role="switch"
      class="toggle-track"
      :aria-checked="isChecked"
      :aria-disabled="isDisabled"
      :aria-labelledby="label ? labelId : undefined"
      :aria-describedby="description ? descriptionId : undefined"
      :disabled="isDisabled"
      @click="toggle"
      @keydown="handleKeydown"
    >
      <span class="toggle-thumb" aria-hidden="true"></span>
    </button>

    <div v-if="label || description" class="toggle-content">
      <label
        v-if="label"
        :id="labelId"
        :for="switchId"
        class="toggle-label"
      >
        {{ label }}
      </label>
      <span
        v-if="description"
        :id="descriptionId"
        class="toggle-description"
      >
        {{ description }}
      </span>
    </div>
  </div>
</template>

<style>
:host {
  display: inline-block;
  vertical-align: middle;
}

.base-toggle {
  --_track-w: 48px;
  --_track-h: 26px;
  --_track-pad: 2px;
  --_thumb-size: calc(var(--_track-h) - 2px - (var(--_track-pad) * 2));
  --_thumb-shift: calc(var(--_track-w) - var(--_track-h));

  display: inline-flex;
  align-items: flex-start;
  gap: 0.75rem;
  font-family: inherit;
  user-select: none;
  box-sizing: border-box;
}

.base-toggle.size-sm {
  --_track-w: 36px;
  --_track-h: 20px;
}

.base-toggle.size-md {
  --_track-w: 48px;
  --_track-h: 26px;
}

.base-toggle.size-lg {
  --_track-w: 60px;
  --_track-h: 32px;
}

.toggle-track {
  position: relative;
  flex-shrink: 0;
  width: var(--_track-w);
  height: var(--_track-h);
  padding: 0;
  margin: 0;
  box-sizing: border-box;
  border-radius: 9999px;
  border: 1px solid var(--border-color, #232c3b);
  background-color: var(--bg-tertiary, #1a212d);
  cursor: pointer;
  outline: none;
  transition:
    background-color var(--transition-fast, 0.2s ease),
    border-color var(--transition-fast, 0.2s ease),
    box-shadow var(--transition-fast, 0.2s ease);
}

.base-toggle.is-checked .toggle-track {
  background-color: var(--brand-primary, #56ccf2);
  border-color: var(--brand-primary, #56ccf2);
  box-shadow: 0 0 12px color-mix(in srgb, var(--brand-primary, #56ccf2) 45%, transparent);
}

.toggle-track:hover:not(:disabled) {
  border-color: var(--brand-primary, #56ccf2);
}

.toggle-track:focus-visible {
  outline: 2px solid var(--brand-primary, #56ccf2);
  outline-offset: 2px;
}

.toggle-thumb {
  position: absolute;
  top: var(--_track-pad);
  left: var(--_track-pad);
  width: var(--_thumb-size);
  height: var(--_thumb-size);
  border-radius: 9999px;
  background-color: var(--text-main, #eef2f7);
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.35);
  transform: translateX(0);
  transition: transform var(--transition-fast, 0.2s ease);
  pointer-events: none;
}

.base-toggle.is-checked .toggle-thumb {
  transform: translateX(var(--_thumb-shift));
}

.toggle-content {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  line-height: 1.3;
  min-height: var(--_track-h);
  justify-content: center;
}

.toggle-label {
  font-size: 0.9375rem;
  font-weight: 500;
  color: var(--text-main, #eef2f7);
  cursor: pointer;
}

.base-toggle.size-sm .toggle-label {
  font-size: 0.8125rem;
}

.base-toggle.size-lg .toggle-label {
  font-size: 1rem;
}

.toggle-description {
  font-size: 0.8125rem;
  color: var(--text-muted, #8b98ab);
}

.base-toggle.size-sm .toggle-description {
  font-size: 0.75rem;
}

.base-toggle.is-disabled {
  opacity: 0.55;
}

.base-toggle.is-disabled .toggle-track,
.base-toggle.is-disabled .toggle-label {
  cursor: not-allowed;
}

@media (prefers-reduced-motion: reduce) {
  .toggle-track,
  .toggle-thumb {
    transition: none;
  }
}
</style>
