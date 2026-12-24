<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';

export interface SelectOption {
  label: string;
  value: string;
  disabled?: boolean;
}

export type SelectOptionInput = SelectOption | string;

export interface BaseSelectChangeDetail {
  value: string;
  label: string;
  name?: string;
}

const props = withDefaults(
  defineProps<{
    label?: string;
    placeholder?: string;
    options?: SelectOptionInput[] | string;
    value?: string;
    disabled?: boolean | string;
    error?: string;
    hint?: string;
    name?: string;
  }>(),
  {
    placeholder: 'Select an option...',
    options: () => [],
  },
);

// Generate stable, collision-resistant IDs for ARIA relationships.
const uid = `select-${Math.random().toString(36).slice(2, 9)}`;
const labelId = `${uid}-label`;
const triggerId = `${uid}-trigger`;
const listboxId = `${uid}-listbox`;
const hintId = `${uid}-hint`;
const errorId = `${uid}-error`;

const getOptionId = (index: number): string => `${uid}-option-${index}`;

const rootRef = ref<HTMLElement | null>(null);
const triggerRef = ref<HTMLButtonElement | null>(null);
const listboxRef = ref<HTMLUListElement | null>(null);

const isOpen = ref(false);
const activeIndex = ref(-1);
const selectedValue = ref<string>(props.value ?? '');

const isDisabled = computed<boolean>(() => {
  if (typeof props.disabled === 'string') {
    return props.disabled !== 'false';
  }
  return Boolean(props.disabled);
});

const normalizeOption = (item: SelectOptionInput): SelectOption | null => {
  if (typeof item === 'string') {
    return { label: item, value: item, disabled: false };
  }
  if (item && typeof item === 'object' && 'value' in item) {
    const value = String(item.value);
    const label = item.label !== undefined ? String(item.label) : value;
    return { label, value, disabled: Boolean(item.disabled) };
  }
  return null;
};

const normalizedOptions = computed<SelectOption[]>(() => {
  let raw: unknown = props.options;

  if (typeof raw === 'string') {
    const trimmed = raw.trim();
    if (!trimmed) return [];
    try {
      raw = JSON.parse(trimmed);
    } catch (err) {
      console.warn('[BaseSelect] Invalid JSON passed to `options` prop.', err);
      return [];
    }
  }

  if (!Array.isArray(raw)) {
    return [];
  }

  return raw
    .map((item) => normalizeOption(item as SelectOptionInput))
    .filter((option): option is SelectOption => option !== null);
});

const selectedOption = computed<SelectOption | undefined>(() =>
  normalizedOptions.value.find((opt) => opt.value === selectedValue.value),
);

const describedBy = computed<string | undefined>(() => {
  if (props.error) return errorId;
  if (props.hint) return hintId;
  return undefined;
});

const activeDescendant = computed<string | undefined>(() => {
  if (!isOpen.value || activeIndex.value < 0) return undefined;
  return getOptionId(activeIndex.value);
});

watch(
  () => props.value,
  (nextValue) => {
    selectedValue.value = nextValue ?? '';
  },
);

watch(isDisabled, (disabled) => {
  if (disabled && isOpen.value) {
    closeMenu(false);
  }
});

watch(normalizedOptions, (opts) => {
  if (
    activeIndex.value >= opts.length ||
    (activeIndex.value >= 0 && opts[activeIndex.value]?.disabled)
  ) {
    activeIndex.value = -1;
  }
});

const findFirstEnabledIndex = (): number =>
  normalizedOptions.value.findIndex((opt) => !opt.disabled);

const findLastEnabledIndex = (): number => {
  for (let i = normalizedOptions.value.length - 1; i >= 0; i -= 1) {
    const option = normalizedOptions.value[i];
    if (option && !option.disabled) return i;
  }
  return -1;
};

const findNextEnabledIndex = (start: number, step: 1 | -1): number => {
  const len = normalizedOptions.value.length;
  if (len === 0) return -1;

  for (let offset = 1; offset <= len; offset += 1) {
    const idx = (start + step * offset + len) % len;
    const option = normalizedOptions.value[idx];
    if (option && !option.disabled) {
      return idx;
    }
  }
  return -1;
};

const scrollActiveOptionIntoView = async () => {
  await nextTick();
  if (!listboxRef.value || activeIndex.value < 0) return;
  const activeEl = listboxRef.value.querySelector<HTMLElement>(
    `#${CSS.escape(getOptionId(activeIndex.value))}`,
  );
  activeEl?.scrollIntoView({ block: 'nearest' });
};

const openMenu = (initialDirection: 'first' | 'last' = 'first') => {
  if (isDisabled.value || isOpen.value) return;
  isOpen.value = true;

  const selectedIdx = normalizedOptions.value.findIndex(
    (opt) => opt.value === selectedValue.value && !opt.disabled,
  );

  if (selectedIdx >= 0) {
    activeIndex.value = selectedIdx;
  } else {
    activeIndex.value =
      initialDirection === 'last' ? findLastEnabledIndex() : findFirstEnabledIndex();
  }

  void scrollActiveOptionIntoView();
};

const closeMenu = (restoreFocus: boolean) => {
  if (!isOpen.value) return;
  isOpen.value = false;
  activeIndex.value = -1;
  if (restoreFocus) {
    triggerRef.value?.focus();
  }
};

const toggleMenu = () => {
  if (isDisabled.value) return;
  if (isOpen.value) {
    closeMenu(true);
  } else {
    openMenu('first');
  }
};

const dispatchChange = (option: SelectOption) => {
  const el = rootRef.value;
  if (!el) return;

  const rootNode = el.getRootNode();
  const target: EventTarget = rootNode instanceof ShadowRoot ? rootNode.host : el;

  const detail: BaseSelectChangeDetail = {
    value: option.value,
    label: option.label,
    ...(props.name !== undefined ? { name: props.name } : {}),
  };

  target.dispatchEvent(
    new CustomEvent<BaseSelectChangeDetail>('change', {
      bubbles: true,
      composed: true,
      detail,
    }),
  );
};

const selectOption = (option: SelectOption) => {
  if (option.disabled || isDisabled.value) return;

  const hasChanged = selectedValue.value !== option.value;
  selectedValue.value = option.value;
  closeMenu(true);

  if (hasChanged) {
    dispatchChange(option);
  }
};

const handleOptionHover = (index: number) => {
  if (!normalizedOptions.value[index]?.disabled) {
    activeIndex.value = index;
  }
};

const handleKeydown = (event: KeyboardEvent) => {
  if (isDisabled.value) return;

  switch (event.key) {
    case 'ArrowDown': {
      event.preventDefault();
      if (!isOpen.value) {
        openMenu('first');
      } else {
        const start = activeIndex.value >= 0 ? activeIndex.value : -1;
        activeIndex.value = findNextEnabledIndex(start, 1);
        void scrollActiveOptionIntoView();
      }
      break;
    }
    case 'ArrowUp': {
      event.preventDefault();
      if (!isOpen.value) {
        openMenu('last');
      } else {
        const start =
          activeIndex.value >= 0 ? activeIndex.value : normalizedOptions.value.length;
        activeIndex.value = findNextEnabledIndex(start, -1);
        void scrollActiveOptionIntoView();
      }
      break;
    }
    case 'Home': {
      if (isOpen.value) {
        event.preventDefault();
        activeIndex.value = findFirstEnabledIndex();
        void scrollActiveOptionIntoView();
      }
      break;
    }
    case 'End': {
      if (isOpen.value) {
        event.preventDefault();
        activeIndex.value = findLastEnabledIndex();
        void scrollActiveOptionIntoView();
      }
      break;
    }
    case 'Enter':
    case ' ': {
      event.preventDefault();
      if (!isOpen.value) {
        openMenu('first');
      } else if (activeIndex.value >= 0) {
        const option = normalizedOptions.value[activeIndex.value];
        if (option && !option.disabled) {
          selectOption(option);
        }
      }
      break;
    }
    case 'Escape': {
      if (isOpen.value) {
        event.preventDefault();
        closeMenu(true);
      }
      break;
    }
    case 'Tab': {
      if (isOpen.value) {
        closeMenu(false);
      }
      break;
    }
  }
};

const handleOutsideClick = (event: MouseEvent) => {
  if (!isOpen.value || !rootRef.value) return;
  const path = event.composedPath();
  if (!path.includes(rootRef.value)) {
    closeMenu(false);
  }
};

onMounted(() => {
  document.addEventListener('click', handleOutsideClick);
});

onBeforeUnmount(() => {
  document.removeEventListener('click', handleOutsideClick);
});
</script>

<template>
  <div
    ref="rootRef"
    class="base-select"
    :class="{
      'is-open': isOpen,
      'is-disabled': isDisabled,
      'has-error': Boolean(error),
    }"
  >
    <label v-if="label" :id="labelId" :for="triggerId" class="select-label">
      {{ label }}
    </label>

    <div class="select-control">
      <button
        :id="triggerId"
        ref="triggerRef"
        type="button"
        role="combobox"
        class="select-trigger"
        :aria-expanded="isOpen ? 'true' : 'false'"
        aria-haspopup="listbox"
        :aria-controls="listboxId"
        :aria-labelledby="label ? labelId : undefined"
        :aria-activedescendant="activeDescendant"
        :aria-invalid="error ? 'true' : undefined"
        :aria-describedby="describedBy"
        :disabled="isDisabled"
        @click="toggleMenu"
        @keydown="handleKeydown"
      >
        <span
          class="select-value"
          :class="{ 'is-placeholder': !selectedOption }"
        >
          {{ selectedOption ? selectedOption.label : placeholder }}
        </span>

        <svg
          class="select-chevron"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>

      <ul
        v-show="isOpen"
        :id="listboxId"
        ref="listboxRef"
        role="listbox"
        class="select-listbox"
        :aria-labelledby="label ? labelId : triggerId"
        tabindex="-1"
      >
        <li
          v-if="normalizedOptions.length === 0"
          class="select-empty"
          role="presentation"
        >
          No options available
        </li>

        <li
          v-for="(option, index) in normalizedOptions"
          :id="getOptionId(index)"
          :key="`${index}-${option.value}`"
          role="option"
          class="select-option"
          :class="{
            'is-active': activeIndex === index,
            'is-selected': option.value === selectedValue,
            'is-disabled': option.disabled,
          }"
          :aria-selected="option.value === selectedValue ? 'true' : 'false'"
          :aria-disabled="option.disabled ? 'true' : undefined"
          @mousedown.prevent
          @click="selectOption(option)"
          @mouseenter="handleOptionHover(index)"
        >
          <span class="select-option-label">{{ option.label }}</span>
          <svg
            v-if="option.value === selectedValue"
            class="select-check"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2.5"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M20 6L9 17l-5-5" />
          </svg>
        </li>
      </ul>
    </div>

    <p v-if="error" :id="errorId" class="select-error" role="alert">
      {{ error }}
    </p>
    <p v-else-if="hint" :id="hintId" class="select-hint">
      {{ hint }}
    </p>
  </div>
</template>

<style>
:host {
  display: block;
  width: 100%;
}

.base-select,
.base-select *,
.base-select *::before,
.base-select *::after {
  box-sizing: border-box;
}

.base-select {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  width: 100%;
  font-family: inherit;
  color: var(--text-main, #eef2f7);
}

.select-label {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-main, #eef2f7);
  cursor: pointer;
}

.base-select.is-disabled .select-label {
  cursor: not-allowed;
  opacity: 0.6;
}

.select-control {
  position: relative;
  width: 100%;
}

.select-trigger {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  width: 100%;
  padding: 0.75rem 0.875rem;
  background-color: var(--bg-primary, #090b0f);
  border: 1.5px solid var(--border-color, #232c3b);
  border-radius: 8px;
  color: var(--text-main, #eef2f7);
  font-family: inherit;
  font-size: 0.9375rem;
  line-height: 1.4;
  text-align: left;
  cursor: pointer;
  outline: none;
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    background-color 0.2s ease;
}

.select-trigger:hover:not(:disabled) {
  border-color: var(--brand-primary, #56ccf2);
  background-color: var(--bg-secondary, #11151c);
}

.select-trigger:focus-visible,
.base-select.is-open .select-trigger {
  border-color: var(--brand-primary, #56ccf2);
  box-shadow: 0 0 0 3px rgba(86, 204, 242, 0.2);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--brand-primary, #56ccf2) 25%, transparent);
}

.select-trigger:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background-color: var(--bg-secondary, #11151c);
}

.base-select.has-error .select-trigger {
  border-color: var(--status-error, #f87171);
}

.base-select.has-error .select-trigger:focus-visible,
.base-select.has-error.is-open .select-trigger {
  border-color: var(--status-error, #f87171);
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.25);
}

.select-value {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.select-value.is-placeholder {
  color: var(--text-muted, #8b98ab);
}

.select-chevron {
  flex: 0 0 auto;
  width: 1.125rem;
  height: 1.125rem;
  color: var(--text-muted, #8b98ab);
  transition: transform 0.2s ease, color 0.2s ease;
}

.base-select.is-open .select-chevron {
  transform: rotate(180deg);
  color: var(--brand-primary, #56ccf2);
}

.select-listbox {
  position: absolute;
  top: calc(100% + 0.375rem);
  left: 0;
  right: 0;
  z-index: 50;
  margin: 0;
  padding: 0.375rem;
  list-style: none;
  max-height: 15rem;
  overflow-y: auto;
  background-color: var(--bg-secondary, #11151c);
  border: 1px solid var(--border-color, #232c3b);
  border-radius: 8px;
  box-shadow:
    0 10px 25px -5px rgba(0, 0, 0, 0.5),
    0 4px 10px -2px rgba(0, 0, 0, 0.35);
}

.select-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.625rem 0.75rem;
  border-radius: 6px;
  color: var(--text-main, #eef2f7);
  font-size: 0.9375rem;
  line-height: 1.4;
  cursor: pointer;
  user-select: none;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.select-option.is-active:not(.is-disabled) {
  background-color: var(--bg-tertiary, #1a212d);
}

.select-option.is-selected {
  color: var(--brand-primary, #56ccf2);
  font-weight: 500;
}

.select-option.is-disabled {
  color: var(--text-muted, #8b98ab);
  opacity: 0.5;
  cursor: not-allowed;
}

.select-option-label {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.select-check {
  flex: 0 0 auto;
  width: 1rem;
  height: 1rem;
  color: var(--brand-primary, #56ccf2);
}

.select-empty {
  padding: 0.75rem;
  font-size: 0.875rem;
  color: var(--text-muted, #8b98ab);
  text-align: center;
}

.select-error,
.select-hint {
  margin: 0;
  font-size: 0.75rem;
  line-height: 1.4;
}

.select-error {
  color: var(--status-error, #f87171);
}

.select-hint {
  color: var(--text-muted, #8b98ab);
}
</style>
