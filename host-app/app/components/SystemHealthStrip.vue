<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

type ServiceStatus = 'checking' | 'waking' | 'online' | 'offline'

interface ServiceTelemetry {
  slug: string
  name: string
  stack: string
  healthUrl: string
  endpointLabel: string
  status: ServiceStatus
  latencyMs: number | null
  elapsedSec: number
  wasColdStart: boolean
}

const HEALTH_TIMEOUT_MS = 10_000
const COLD_START_THRESHOLD_MS = 650

const config = useRuntimeConfig()

function resolveHealthUrl(rawUrl: unknown, fallbackOrigin: string): string {
  const candidate = String(rawUrl || '').trim() || fallbackOrigin
  try {
    return new URL('/health', candidate).toString()
  } catch {
    return `${fallbackOrigin.replace(/\/+$/, '')}/health`
  }
}

function formatEndpointLabel(healthUrl: string): string {
  try {
    const parsed = new URL(healthUrl)
    if (parsed.hostname.endsWith('.run.app')) {
      const shortHost = parsed.hostname.split('.')[0] ?? parsed.hostname
      const trimmed = shortHost.length > 20 ? `${shortHost.slice(0, 18)}…` : shortHost
      return `${trimmed}.run.app/health`
    }
    return `${parsed.host}${parsed.pathname}`
  } catch {
    return '/health'
  }
}

function createInitialServices(): ServiceTelemetry[] {
  const definitions = [
    {
      slug: 'design-system',
      name: 'Design System MFE',
      stack: 'Vue 3 / Nginx',
      rawUrl: config.public.designSystemUrl,
      fallback: 'http://localhost:8081/design-system.js',
    },
    {
      slug: 'ml-pipeline',
      name: 'ML Pipeline API',
      stack: 'Python / FastAPI',
      rawUrl: config.public.mlApiUrl,
      fallback: 'http://localhost:8082',
    },
    {
      slug: 'task-queue',
      name: 'Distributed Task Queue',
      stack: 'Node + Go + Redis',
      rawUrl: config.public.taskQueueApiUrl,
      fallback: 'http://localhost:8083',
    },
    {
      slug: 'wasm-lab',
      name: 'Rust/Wasm Physics Lab',
      stack: 'Rust / Wasm / Nginx',
      rawUrl: config.public.wasmLabUrl,
      fallback: 'http://localhost:8084',
    },
    {
      slug: 'code2audio',
      name: 'Code2Audio Studio',
      stack: 'Python / Gemini / L4 GPU',
      rawUrl: config.public.code2audioApiUrl,
      fallback: 'http://localhost:8085',
    },
    {
      slug: 'hello-world',
      name: 'Hello, World! Orbital',
      stack: 'Sculta / Three.js / Node',
      rawUrl: config.public.helloWorldUrl,
      fallback: 'http://localhost:8086',
    },
  ]

  return definitions.map((def) => {
    const healthUrl = resolveHealthUrl(def.rawUrl, def.fallback)
    return {
      slug: def.slug,
      name: def.name,
      stack: def.stack,
      healthUrl,
      endpointLabel: formatEndpointLabel(healthUrl),
      status: 'checking',
      latencyMs: null,
      elapsedSec: 0,
      wasColdStart: false,
    }
  })
}

const services = ref<ServiceTelemetry[]>(createInitialServices())
const isProbing = ref<boolean>(false)
const lastCheckedText = ref<string>('')

let activeRunId = 0
let activeControllers: AbortController[] = []
let activeTimers: Array<ReturnType<typeof setTimeout> | ReturnType<typeof setInterval>> = []

function clearActiveOperations() {
  for (const controller of activeControllers) {
    controller.abort()
  }
  activeControllers = []

  for (const timer of activeTimers) {
    clearTimeout(timer as ReturnType<typeof setTimeout>)
    clearInterval(timer as ReturnType<typeof setInterval>)
  }
  activeTimers = []
}

const onlineCount = computed(
  () => services.value.filter(s => s.status === 'online').length
)

const wakingCount = computed(
  () => services.value.filter(s => s.status === 'waking' || s.status === 'checking').length
)

const averageLatencyMs = computed<number | null>(() => {
  const latencies = services.value
    .filter(s => s.status === 'online' && s.latencyMs !== null)
    .map(s => s.latencyMs as number)
  if (latencies.length === 0) return null
  const sum = latencies.reduce((acc, v) => acc + v, 0)
  return Math.round(sum / latencies.length)
})

const meshSummaryBadge = computed<{
  variant: 'success' | 'warning' | 'error' | 'neutral'
  label: string
  pulse: 'true' | 'false'
}>(() => {
  const total = services.value.length
  if (services.value.some(s => s.status === 'waking')) {
    return {
      variant: 'warning',
      label: 'Waking Cold Container...',
      pulse: 'true',
    }
  }
  if (wakingCount.value > 0) {
    return {
      variant: 'neutral',
      label: 'Probing Mesh...',
      pulse: 'false',
    }
  }
  if (onlineCount.value === total) {
    return {
      variant: 'success',
      label: `${total} / ${total} Containers Online`,
      pulse: 'true',
    }
  }
  if (onlineCount.value > 0) {
    return {
      variant: 'warning',
      label: `${onlineCount.value} / ${total} Online`,
      pulse: 'false',
    }
  }
  return {
    variant: 'error',
    label: 'Mesh Offline',
    pulse: 'false',
  }
})

function badgeVariantFor(status: ServiceStatus): 'success' | 'warning' | 'error' | 'neutral' {
  if (status === 'online') return 'success'
  if (status === 'waking') return 'warning'
  if (status === 'offline') return 'error'
  return 'neutral'
}

function badgeLabelFor(status: ServiceStatus): string {
  if (status === 'online') return 'Online'
  if (status === 'waking') return 'Waking...'
  if (status === 'offline') return 'Offline'
  return 'Pinging...'
}

function badgePulseFor(status: ServiceStatus): 'true' | 'false' {
  return status === 'online' || status === 'waking' ? 'true' : 'false'
}

function latencyTierClass(svc: ServiceTelemetry): string {
  if (svc.status === 'waking') return 'latency-waking'
  if (svc.status === 'offline') return 'latency-offline'
  if (svc.status !== 'online' || svc.latencyMs === null) return 'latency-muted'
  if (svc.latencyMs < 200) return 'latency-fast'
  if (svc.latencyMs < 800) return 'latency-moderate'
  return 'latency-waking'
}

function formatLatencyText(svc: ServiceTelemetry): string {
  if (svc.status === 'online' && svc.latencyMs !== null) {
    return `${svc.latencyMs} ms`
  }
  if (svc.status === 'waking') {
    return `${svc.elapsedSec.toFixed(1)}s`
  }
  if (svc.status === 'checking') {
    return '···'
  }
  return '—'
}

async function probeSingleService(svc: ServiceTelemetry, runId: number): Promise<void> {
  svc.status = 'checking'
  svc.elapsedSec = 0
  svc.wasColdStart = false

  const controller = new AbortController()
  activeControllers.push(controller)

  const startedAt = performance.now()

  const coldStartTimer = setTimeout(() => {
    if (runId !== activeRunId) return
    if (svc.status === 'checking') {
      svc.status = 'waking'
      svc.wasColdStart = true
      svc.elapsedSec = Number(((performance.now() - startedAt) / 1000).toFixed(1))
    }
  }, COLD_START_THRESHOLD_MS)

  const elapsedTicker = setInterval(() => {
    if (runId !== activeRunId) return
    if (svc.status === 'waking') {
      svc.elapsedSec = Number(((performance.now() - startedAt) / 1000).toFixed(1))
    }
  }, 200)

  const timeoutTimer = setTimeout(() => {
    controller.abort()
  }, HEALTH_TIMEOUT_MS)

  activeTimers.push(coldStartTimer, elapsedTicker, timeoutTimer)

  try {
    const pingStart = performance.now()
    const response = await fetch(svc.healthUrl, {
      method: 'GET',
      cache: 'no-store',
      signal: controller.signal,
    })

    if (runId !== activeRunId) return

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    svc.latencyMs = Math.max(1, Math.round(performance.now() - pingStart))
    svc.status = 'online'
  } catch (err) {
    if (runId !== activeRunId) return

    const isAborted =
      controller.signal.aborted ||
      (err instanceof DOMException && err.name === 'AbortError')

    if (isAborted) {
      svc.status = 'offline'
      svc.latencyMs = null
      return
    }

    // Fallback for static Nginx endpoints (e.g. exact-match `location = /health`
    // blocks that omit Access-Control-Allow-Origin while returning HTTP 200):
    // `mode: 'no-cors'` still rejects on genuine network/connection failure,
    // and resolves with an opaque response only when the HTTP server answers.
    try {
      const fallbackStart = performance.now()
      const opaqueRes = await fetch(svc.healthUrl, {
        method: 'GET',
        mode: 'no-cors',
        cache: 'no-store',
        signal: controller.signal,
      })

      if (runId !== activeRunId) return

      if (opaqueRes.type === 'opaque' || opaqueRes.ok) {
        svc.latencyMs = Math.max(1, Math.round(performance.now() - fallbackStart))
        svc.status = 'online'
      } else {
        svc.status = 'offline'
        svc.latencyMs = null
      }
    } catch {
      if (runId !== activeRunId) return
      svc.status = 'offline'
      svc.latencyMs = null
    }
  } finally {
    clearTimeout(coldStartTimer)
    clearInterval(elapsedTicker)
    clearTimeout(timeoutTimer)
  }
}

async function probeAllServices(): Promise<void> {
  if (isProbing.value) return

  clearActiveOperations()
  activeRunId += 1
  const currentRunId = activeRunId
  isProbing.value = true

  try {
    await Promise.allSettled(
      services.value.map(svc => probeSingleService(svc, currentRunId))
    )

    if (currentRunId === activeRunId) {
      const now = new Date()
      lastCheckedText.value = now.toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      })
    }
  } finally {
    if (currentRunId === activeRunId) {
      isProbing.value = false
    }
  }
}

onMounted(() => {
  probeAllServices()
})

onBeforeUnmount(() => {
  activeRunId += 1
  clearActiveOperations()
})
</script>

<template>
  <section class="telemetry-section" aria-label="Live Cloud Run Microservice Telemetry">
    <ClientOnly>
      <div class="telemetry-header">
        <div class="telemetry-title-group">
          <span class="telemetry-eyebrow">// LIVE POLYGLOT MESH</span>
          <span class="telemetry-sep" aria-hidden="true">&middot;</span>
          <span class="telemetry-heading">Cloud Run Microservice Telemetry</span>
          <base-badge
            :variant="meshSummaryBadge.variant"
            size="sm"
            dot="true"
            :pulse="meshSummaryBadge.pulse"
            :label="meshSummaryBadge.label"
          ></base-badge>
        </div>

        <div class="telemetry-controls">
          <span v-if="averageLatencyMs !== null" class="telemetry-stat">
            avg <strong>{{ averageLatencyMs }} ms</strong>
          </span>
          <span v-if="lastCheckedText" class="telemetry-timestamp">
            {{ lastCheckedText }}
          </span>
          <base-tooltip
            text="Ping /health across all 6 Cloud Run containers (10s cold-start window)"
            position="top"
          >
            <base-button
              size="sm"
              variant="ghost"
              :disabled="isProbing"
              @click="probeAllServices"
            >
              <svg
                :class="['refresh-icon', { spinning: isProbing }]"
                viewBox="0 0 16 16"
                fill="none"
                aria-hidden="true"
              >
                <path
                  d="M13.5 8a5.5 5.5 0 1 1-1.38-3.65M13.5 2.75v2.5h-2.5"
                  stroke="currentColor"
                  stroke-width="1.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                />
              </svg>
              <span>{{ isProbing ? 'Pinging...' : 'Refresh' }}</span>
            </base-button>
          </base-tooltip>
        </div>
      </div>

      <div class="telemetry-grid">
        <NuxtLink
          v-for="svc in services"
          :key="svc.slug"
          :to="`/projects/${svc.slug}`"
          class="service-tile-link"
          :title="`Inspect ${svc.name} (${svc.healthUrl})`"
        >
          <base-card variant="default" padding="sm">
            <div class="tile-inner">
              <div class="tile-top">
                <base-badge
                  :variant="badgeVariantFor(svc.status)"
                  size="sm"
                  dot="true"
                  :pulse="badgePulseFor(svc.status)"
                  :label="badgeLabelFor(svc.status)"
                ></base-badge>

                <span :class="['tile-latency', latencyTierClass(svc)]">
                  {{ formatLatencyText(svc) }}
                </span>
              </div>

              <div class="tile-body">
                <h3 class="tile-name">{{ svc.name }}</h3>
                <span class="tile-stack">{{ svc.stack }}</span>
              </div>

              <div class="tile-footer">
                <span class="tile-endpoint">{{ svc.endpointLabel }}</span>
                <span class="tile-route" aria-hidden="true">&rarr;</span>
              </div>
            </div>
          </base-card>
        </NuxtLink>
      </div>

      <template #fallback>
        <div class="telemetry-header">
          <div class="telemetry-title-group">
            <span class="telemetry-eyebrow">// LIVE POLYGLOT MESH</span>
            <span class="telemetry-sep" aria-hidden="true">&middot;</span>
            <span class="telemetry-heading">Cloud Run Microservice Telemetry</span>
          </div>
        </div>
        <div class="telemetry-grid">
          <div
            v-for="svc in services"
            :key="svc.slug"
            class="fallback-tile"
          >
            <div class="tile-top">
              <span class="fallback-pill">Initializing...</span>
              <span class="tile-latency latency-muted">&middot;&middot;&middot;</span>
            </div>
            <div class="tile-body">
              <h3 class="tile-name">{{ svc.name }}</h3>
              <span class="tile-stack">{{ svc.stack }}</span>
            </div>
            <div class="tile-footer">
              <span class="tile-endpoint">{{ svc.endpointLabel }}</span>
              <span class="tile-route" aria-hidden="true">&rarr;</span>
            </div>
          </div>
        </div>
      </template>
    </ClientOnly>
  </section>
</template>

<style scoped>
.telemetry-section {
  width: 100%;
  padding-top: var(--space-6);
  border-top: 1px solid var(--border-subtle);
}

.telemetry-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  flex-wrap: wrap;
  margin-bottom: var(--space-3);
}

.telemetry-title-group {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.telemetry-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
}

.telemetry-sep {
  color: var(--border-strong);
  font-family: var(--font-mono);
}

.telemetry-heading {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-main);
  letter-spacing: -0.01em;
}

.telemetry-controls {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.telemetry-stat {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.telemetry-stat strong {
  color: var(--status-success);
  font-weight: 600;
}

.telemetry-timestamp {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-subtle);
  font-variant-numeric: tabular-nums;
}

.refresh-icon {
  width: 0.85rem;
  height: 0.85rem;
  flex-shrink: 0;
}

.refresh-icon.spinning {
  animation: telemetry-spin 0.85s linear infinite;
}

@keyframes telemetry-spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.telemetry-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
}

.service-tile-link {
  display: block;
  color: inherit;
  text-decoration: none;
  border-radius: 16px;
  min-width: 0;
}

.service-tile-link base-card {
  height: 100%;
  transition: transform var(--transition-smooth);
}

.service-tile-link:hover base-card,
.service-tile-link:focus-visible base-card {
  --border-color: var(--brand-primary-border);
  --card-bg: var(--bg-elevated);
  transform: translateY(-2px);
}

.tile-inner {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  min-width: 0;
}

.tile-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.tile-latency {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  padding: 0.1rem 0.42rem;
  border-radius: var(--radius-sm);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  white-space: nowrap;
}

.latency-fast {
  color: var(--status-success);
  border-color: rgba(52, 211, 153, 0.25);
}

.latency-moderate {
  color: var(--brand-primary);
  border-color: var(--brand-primary-border);
}

.latency-waking {
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
}

.latency-offline {
  color: var(--status-error);
  border-color: rgba(248, 113, 113, 0.25);
}

.latency-muted {
  color: var(--text-subtle);
}

.tile-body {
  display: flex;
  flex-direction: column;
  gap: 0.18rem;
  min-width: 0;
}

.tile-name {
  margin: 0;
  font-size: 0.94rem;
  font-weight: 700;
  color: var(--text-main);
  letter-spacing: -0.015em;
  line-height: 1.3;
  transition: color var(--transition-fast);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.service-tile-link:hover .tile-name {
  color: var(--brand-primary);
}

.tile-stack {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tile-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding-top: 0.5rem;
  border-top: 1px solid var(--border-subtle);
}

.tile-endpoint {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--text-subtle);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 0;
}

.tile-route {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--text-subtle);
  flex-shrink: 0;
  transition: color var(--transition-fast), transform var(--transition-fast);
}

.service-tile-link:hover .tile-route {
  color: var(--brand-primary);
  transform: translateX(3px);
}

/* SSR Fallback Skeleton (matches card height to eliminate layout shift) */
.fallback-tile {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  padding: 0.75rem;
  border-radius: 16px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
}

.fallback-pill {
  display: inline-flex;
  align-items: center;
  font-family: var(--font-mono);
  font-size: 0.6875rem;
  padding: 0.125rem 0.5rem;
  border-radius: 999px;
  background: var(--bg-tertiary);
  color: var(--text-muted);
  border: 1px solid var(--border-color);
}

@media (max-width: 1180px) {
  .telemetry-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 780px) {
  .telemetry-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .telemetry-grid {
    grid-template-columns: 1fr;
  }

  .telemetry-timestamp {
    display: none;
  }
}
</style>
