<script setup lang="ts">
withDefaults(
  defineProps<{
    compact?: boolean
  }>(),
  {
    compact: false,
  },
)
</script>

<template>
  <span class="brand-logo" :class="{ compact }">
    <svg
      class="brand-mark"
      viewBox="0 0 32 32"
      fill="none"
      aria-hidden="true"
    >
      <!-- Top facet: Frontend / Web Components -->
      <path
        class="facet facet-top"
        d="M16 3.5 L26.2 9.4 L16 15.3 L5.8 9.4 Z"
        fill="rgba(86, 204, 242, 0.18)"
        stroke="var(--brand-primary, #56ccf2)"
        stroke-width="1.65"
        stroke-linejoin="round"
      />
      <!-- Bottom-left facet: Data & Python -->
      <path
        class="facet facet-left"
        d="M5.2 11.1 L14.7 16.6 L14.7 27.6 L5.2 22.1 Z"
        fill="rgba(56, 189, 248, 0.08)"
        stroke="var(--brand-primary, #56ccf2)"
        stroke-opacity="0.6"
        stroke-width="1.65"
        stroke-linejoin="round"
      />
      <!-- Bottom-right facet: Systems / Rust & Go -->
      <path
        class="facet facet-right"
        d="M26.8 11.1 L17.3 16.6 L17.3 27.6 L26.8 22.1 Z"
        fill="rgba(249, 115, 22, 0.2)"
        stroke="var(--brand-secondary, #f97316)"
        stroke-width="1.65"
        stroke-linejoin="round"
      />
      <!-- Central runtime nexus -->
      <circle cx="16" cy="16" r="2.9" fill="var(--bg-primary, #090b0f)" />
      <circle class="nexus-dot" cx="16" cy="16" r="1.85" fill="var(--status-success, #34d399)" />
    </svg>

    <span v-if="!compact" class="brand-wordmark">
      <span class="word-primary">polyglot</span><span class="word-sep">/</span><span class="word-lab">lab</span>
    </span>
  </span>
</template>

<style scoped>
.brand-logo {
  display: inline-flex;
  align-items: center;
  gap: 0.65rem;
  user-select: none;
}

.brand-mark {
  width: 28px;
  height: 28px;
  flex-shrink: 0;
  overflow: visible;
  transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}

.facet {
  transition:
    transform 0.25s cubic-bezier(0.22, 1, 0.36, 1),
    fill-opacity 0.2s ease,
    stroke-opacity 0.2s ease;
}

.nexus-dot {
  transition:
    filter 0.25s ease,
    transform 0.25s ease;
  transform-origin: 16px 16px;
}

:global(.logo:hover) .facet-top {
  transform: translateY(-0.8px);
}

:global(.logo:hover) .facet-left {
  transform: translate(-0.7px, 0.5px);
}

:global(.logo:hover) .facet-right {
  transform: translate(0.7px, 0.5px);
}

:global(.logo:hover) .nexus-dot {
  transform: scale(1.18);
  filter: drop-shadow(0 0 5px var(--status-success, #34d399));
}

.brand-wordmark {
  display: inline-flex;
  align-items: baseline;
  font-family: var(--font-mono);
  font-size: 1.02rem;
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1;
}

.word-primary {
  color: var(--text-main);
}

.word-sep {
  color: var(--brand-secondary);
  margin: 0 2px;
  font-weight: 600;
  transition: color var(--transition-fast);
}

.word-lab {
  color: var(--brand-primary);
  font-weight: 600;
  transition: color var(--transition-fast);
}

:global(.logo:hover) .word-sep {
  color: var(--brand-primary);
}

:global(.logo:hover) .word-lab {
  color: var(--text-main);
}
</style>
