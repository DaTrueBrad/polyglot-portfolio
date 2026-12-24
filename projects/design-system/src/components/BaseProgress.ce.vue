<script setup lang="ts">
/**
 * BaseProgress.ce.vue
 * An accessible progress bar.
 */
defineProps<{
  value: number;
  max?: number;
  label?: string;
  showValue?: boolean;
}>();
</script>

<template>
  <div class="base-progress-container">
    <div v-if="label || showValue" class="progress-info">
      <span v-if="label" class="label">{{ label }}</span>
      <span v-if="showValue" class="value">{{ Math.round((value / (max || 100)) * 100) }}%</span>
    </div>
    <div 
      class="progress-track"
      role="progressbar"
      :aria-valuenow="value"
      :aria-valuemin="0"
      :aria-valuemax="max || 100"
    >
      <div 
        class="progress-fill"
        :style="{ width: `${(value / (max || 100)) * 100}%` }"
      />
    </div>
  </div>
</template>

<style>
.base-progress-container {
  width: 100%;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 0.5rem;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-main, #eef2f7);
}

.progress-track {
  width: 100%;
  height: 8px;
  background: var(--bg-tertiary, #1a212d);
  border-radius: 9999px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: var(--brand-primary, #56ccf2);
  border-radius: 9999px;
  transition: width 0.3s ease;
}
</style>
