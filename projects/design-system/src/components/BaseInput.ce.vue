<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  label?: string;
  placeholder?: string;
  modelValue?: string;
  type?: string;
  error?: string;
  hint?: string;
  id?: string;
}>();

const emit = defineEmits(['update:modelValue']);

const inputId = computed(() => props.id || `input-${Math.random().toString(36).slice(2, 9)}`);
const hintId = computed(() => `${inputId.value}-hint`);
const errorId = computed(() => `${inputId.value}-error`);

const onInput = (event: Event) => {
  emit('update:modelValue', (event.target as HTMLInputElement).value);
};
</script>

<template>
  <div class="base-input-group">
    <label v-if="label" :for="inputId" class="label">
      {{ label }}
    </label>
    
    <input 
      :id="inputId"
      :type="type || 'text'" 
      :placeholder="placeholder"
      :value="modelValue"
      :aria-invalid="!!error"
      :aria-describedby="[hint ? hintId : '', error ? errorId : ''].join(' ').trim() || undefined"
      class="input"
      :class="{ 'has-error': !!error }"
      @input="onInput"
    />

    <p v-if="error" :id="errorId" class="error-text" role="alert">
      {{ error }}
    </p>
    <p v-else-if="hint" :id="hintId" class="hint-text">
      {{ hint }}
    </p>
  </div>
</template>

<style>
.base-input-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  width: 100%;
}

.label {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-main, #eef2f7);
}

.input {
  background: var(--bg-primary, #090b0f);
  border: 2px solid var(--border-color, #232c3b);
  color: var(--text-main, #eef2f7);
  padding: 0.75rem;
  border-radius: 8px;
  outline: none;
  transition: all 0.2s;
  font-family: inherit;
  font-size: 1rem;
}

.input:focus {
  border-color: var(--brand-primary, #56ccf2);
  box-shadow: 0 0 0 3px var(--brand-primary-soft, rgba(86, 204, 242, 0.12));
}

.input.has-error {
  border-color: var(--status-error, #f87171);
}

.input.has-error:focus {
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.15);
}

.error-text {
  font-size: 0.75rem;
  color: var(--status-error, #f87171);
  margin: 0;
}

.hint-text {
  font-size: 0.75rem;
  color: var(--text-muted, #8b98ab);
  margin: 0;
}
</style>
