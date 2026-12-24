<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';

interface BaseCheckboxProps {
  checked?: boolean | string;
  indeterminate?: boolean | string;
  label?: string;
  description?: string;
  disabled?: boolean | string;
  error?: string;
  name?: string;
  value?: string;
}

interface BaseCheckboxChangeDetail {
  checked: boolean;
  value?: string;
  name?: string;
}

const props = defineProps<BaseCheckboxProps>();

const normalizeBoolean = (val: boolean | string | undefined): boolean => {
  if (typeof val === 'boolean') return val;
  if (typeof val === 'string') return val === '' || val.toLowerCase() === 'true';
  return false;
};

const rootRef = ref<HTMLDivElement | null>(null);
const inputRef = ref<HTMLInputElement | null>(null);

const isChecked = ref<boolean>(normalizeBoolean(props.checked));
const isIndeterminate = ref<boolean>(normalizeBoolean(props.indeterminate));
const hasSlottedContent = ref<boolean>(false);

const isDisabled = computed<boolean>(() => normalizeBoolean(props.disabled));
const hasError = computed<boolean>(() => Boolean(props.error));
const showLabel = computed<boolean>(() => Boolean(props.label) || hasSlottedContent.value);
const showContent = computed<boolean>(() => showLabel.value || Boolean(props.description));

const baseId = `base-checkbox-${Math.random().toString(36).slice(2, 9)}`;
const descriptionId = `${baseId}-description`;
const errorId = `${baseId}-error`;

const ariaChecked = computed<'true' | 'false' | 'mixed'>(() => {
  if (isIndeterminate.value) return 'mixed';
  return isChecked.value ? 'true' : 'false';
});

const ariaDescribedBy = computed<string | undefined>(() => {
  const ids: string[] = [];
  if (props.description) ids.push(descriptionId);
  if (props.error) ids.push(errorId);
  return ids.length > 0 ? ids.join(' ') : undefined;
});

watch(
  () => props.checked,
  (next) => {
    isChecked.value = normalizeBoolean(next);
  }
);

watch(
  () => props.indeterminate,
  (next) => {
    isIndeterminate.value = normalizeBoolean(next);
  }
);

const syncSlotContent = (slot: HTMLSlotElement | null) => {
  if (!slot) {
    hasSlottedContent.value = false;
    return;
  }
  hasSlottedContent.value = slot
    .assignedNodes({ flatten: true })
    .some(
      (node) =>
        node.nodeType === Node.ELEMENT_NODE ||
        (node.nodeType === Node.TEXT_NODE && (node.textContent ?? '').trim().length > 0)
    );
};

const onSlotChange = (event: Event) => {
  syncSlotContent(event.target instanceof HTMLSlotElement ? event.target : null);
};

onMounted(() => {
  syncSlotContent(rootRef.value?.querySelector<HTMLSlotElement>('slot') ?? null);
});

const handleChange = (event: Event) => {
  event.stopPropagation();
  if (isDisabled.value) return;

  const nextChecked = !isChecked.value;
  isIndeterminate.value = false;
  isChecked.value = nextChecked;

  if (inputRef.value) {
    inputRef.value.checked = nextChecked;
    inputRef.value.indeterminate = false;
  }

  const detail: BaseCheckboxChangeDetail = {
    checked: nextChecked,
    value: props.value,
    name: props.name,
  };

  rootRef.value?.dispatchEvent(
    new CustomEvent<BaseCheckboxChangeDetail>('change', {
      bubbles: true,
      composed: true,
      detail,
    })
  );
};
</script>

<template>
  <div
    ref="rootRef"
    class="base-checkbox"
    :class="{
      'is-checked': isChecked,
      'is-indeterminate': isIndeterminate,
      'is-disabled': isDisabled,
      'has-error': hasError,
    }"
  >
    <label class="checkbox-wrapper" :for="baseId">
      <span class="checkbox-control">
        <input
          :id="baseId"
          ref="inputRef"
          type="checkbox"
          class="checkbox-input"
          :name="name"
          :value="value"
          :checked="isChecked"
          :indeterminate.prop="isIndeterminate"
          :disabled="isDisabled"
          :aria-checked="ariaChecked"
          :aria-invalid="hasError ? 'true' : undefined"
          :aria-describedby="ariaDescribedBy"
          @change="handleChange"
        />
        <span class="checkbox-box" aria-hidden="true">
          <svg
            v-if="isIndeterminate"
            class="checkbox-icon icon-indeterminate"
            viewBox="0 0 16 16"
            fill="none"
          >
            <path
              d="M3.5 8H12.5"
              stroke="currentColor"
              stroke-width="2.25"
              stroke-linecap="round"
            />
          </svg>
          <svg
            v-else-if="isChecked"
            class="checkbox-icon icon-check"
            viewBox="0 0 16 16"
            fill="none"
          >
            <path
              d="M3.25 8.5L6.5 11.75L12.75 4.5"
              stroke="currentColor"
              stroke-width="2.25"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </span>
      </span>

      <span v-show="showContent" class="checkbox-content">
        <span v-show="showLabel" class="checkbox-label">
          <slot @slotchange="onSlotChange">{{ label }}</slot>
        </span>
        <span v-if="description" :id="descriptionId" class="checkbox-description">
          {{ description }}
        </span>
      </span>
    </label>

    <p v-if="error" :id="errorId" class="checkbox-error" role="alert">
      {{ error }}
    </p>
  </div>
</template>

<style>
:host {
  display: inline-block;
  font-family: inherit;
  color: var(--text-main, #eef2f7);
}

.base-checkbox {
  display: inline-flex;
  flex-direction: column;
  gap: 0.375rem;
}

.checkbox-wrapper {
  position: relative;
  display: inline-flex;
  align-items: flex-start;
  gap: 0.625rem;
  cursor: pointer;
  user-select: none;
  line-height: 1.4;
}

.is-disabled .checkbox-wrapper {
  cursor: not-allowed;
  opacity: 0.55;
}

.checkbox-control {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 1.25rem;
  height: 1.25rem;
  margin-top: 0.1rem;
}

.checkbox-input {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0 0 0 0);
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}

.checkbox-box {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  width: 100%;
  height: 100%;
  border-radius: 0.375rem;
  border: 2px solid var(--border-color, #232c3b);
  background-color: var(--bg-secondary, #11151c);
  color: var(--text-inverse, #090b0f);
  transition:
    background-color 0.18s ease,
    border-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.12s ease;
}

.base-checkbox:not(.is-disabled) .checkbox-wrapper:hover .checkbox-box {
  border-color: var(--brand-primary, #56ccf2);
}

.base-checkbox:not(.is-disabled) .checkbox-wrapper:active .checkbox-box {
  transform: scale(0.92);
}

.is-checked .checkbox-box,
.is-indeterminate .checkbox-box {
  background-color: var(--brand-primary, #56ccf2);
  border-color: var(--brand-primary, #56ccf2);
}

.checkbox-input:focus-visible + .checkbox-box {
  outline: 2px solid var(--brand-primary, #56ccf2);
  outline-offset: 2px;
  box-shadow: 0 0 0 4px var(--bg-primary, #090b0f);
}

.has-error .checkbox-box {
  border-color: var(--status-error, #f87171);
}

.has-error:not(.is-disabled) .checkbox-wrapper:hover .checkbox-box {
  border-color: var(--status-error, #f87171);
}

.has-error.is-checked .checkbox-box,
.has-error.is-indeterminate .checkbox-box {
  border-color: var(--status-error, #f87171);
}

.has-error .checkbox-input:focus-visible + .checkbox-box {
  outline-color: var(--status-error, #f87171);
}

.checkbox-icon {
  width: 0.875rem;
  height: 0.875rem;
  display: block;
}

.icon-check path {
  stroke-dasharray: 16;
  stroke-dashoffset: 0;
  animation: checkbox-draw 0.2s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.icon-indeterminate path {
  transform-origin: center;
  animation: checkbox-dash 0.18s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

@keyframes checkbox-draw {
  from {
    stroke-dashoffset: 16;
  }
  to {
    stroke-dashoffset: 0;
  }
}

@keyframes checkbox-dash {
  from {
    transform: scaleX(0);
    opacity: 0;
  }
  to {
    transform: scaleX(1);
    opacity: 1;
  }
}

.checkbox-content {
  display: flex;
  flex-direction: column;
  gap: 0.125rem;
}

.checkbox-label {
  font-size: 0.9375rem;
  font-weight: 500;
  color: var(--text-main, #eef2f7);
}

.checkbox-description {
  font-size: 0.8125rem;
  color: var(--text-muted, #8b98ab);
}

.checkbox-error {
  margin: 0;
  padding-left: 1.875rem;
  font-size: 0.75rem;
  color: var(--status-error, #f87171);
}

@media (prefers-reduced-motion: reduce) {
  .checkbox-box,
  .icon-check path,
  .icon-indeterminate path {
    transition: none;
    animation: none;
  }
}
</style>
