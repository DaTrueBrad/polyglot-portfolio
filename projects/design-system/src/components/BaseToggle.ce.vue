<script setup lang="ts">
/**
 * BaseToggle.ce.vue
 * Challenge: Implement the "Switch" animation and ARIA switch role.
 */
defineProps<{
  active?: boolean;
}>();
</script>

<template>
  <div role="switch" :aria-checked="active" class="base-toggle">
     <div class="track">
       <div class="thumb"></div>
     </div>
  </div>
</template>

<style>
.base-toggle {
  cursor: pointer;
  user-select: none;
}
/* TODO: Implement the sliding animation logic */
</style>
