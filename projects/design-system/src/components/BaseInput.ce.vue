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
  color: var(--text-h, #08060d);
}

.input {
  background: var(--bg, #fff);
  border: 2px solid var(--border, #e5e4e7);
  color: var(--text-h, #08060d);
  padding: 0.75rem;
  border-radius: 8px;
  outline: none;
  transition: all 0.2s;
  font-family: inherit;
  font-size: 1rem;
}

.input:focus {
  border-color: var(--accent, #aa3bff);
  box-shadow: 0 0 0 3px var(--accent-bg, rgba(170, 59, 255, 0.1));
}

.input.has-error {
  border-color: #ef4444;
}

.input.has-error:focus {
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.1);
}

.error-text {
  font-size: 0.75rem;
  color: #ef4444;
  margin: 0;
}

.hint-text {
  font-size: 0.75rem;
  color: var(--text, #6b6375);
  margin: 0;
}
</style>
