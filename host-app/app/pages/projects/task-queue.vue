<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

useSeoMeta({
  title: 'Distributed Task Queue — Polyglot Lab',
  description:
    'Live multi-container distributed task queue running Node.js/Express, Redis 7, and a concurrent Go goroutine worker pool on Google Cloud Run.',
})

type JobPriority = 'high' | 'normal' | 'low'
type JobStatus = 'queued' | 'processing' | 'completed' | 'failed'
type FeedFilter = 'all' | 'active' | 'completed' | 'failed'

interface TaskJob {
  id: string
  type: string
  priority: JobPriority
  status: JobStatus
  payload: unknown
  delay_ms: number
  duration_ms: number | null
  worker_id: string | null
  result: string | null
  created_at: string
  started_at: string | null
  completed_at: string | null
}

interface QueueStats {
  queued: number
  processing: number
  completed: number
  failed: number
  avgDurationMs: number
  activeWorkers: number
}

interface WorkerHeartbeat {
  id: string
  state: 'idle' | 'processing'
  job_id: string
  job_type: string
  processed: number
  last_seen_ms: number
}

interface HealthResponse {
  status: string
  redis: string
  queueDepth: number
  activeWorkers: number
  workers?: WorkerHeartbeat[]
  uptimeSeconds?: number
}

interface JobsResponse {
  jobs: TaskJob[]
  stats: QueueStats
  workers?: WorkerHeartbeat[]
}

const JOB_TYPE_OPTIONS = [
  { label: 'Matrix Compute — FP64 GEMM & Eigen Trace', value: 'matrix_compute' },
  { label: 'Image Resize — 4K → 720p WebP / AVIF Transcode', value: 'image_resize' },
  { label: 'Webhook Retry — HMAC-SHA256 Signed Delivery', value: 'webhook_retry' },
  { label: 'Email Digest — Regional SMTP Batch Cohort', value: 'email_digest' },
]

const SAMPLE_PAYLOADS: Record<string, string> = {
  matrix_compute: '{"operation":"fp64_gemm_trace","size":112,"seed":42}',
  image_resize: '{"asset":"observatory-render-4k.png","source":"3840x2160","target":"1280x720","format":"webp"}',
  webhook_retry: '{"target":"https://hooks.polyglot.dev/v2/ledger","event":"deployment.promoted","attempt":1}',
  email_digest: '{"campaign":"weekly-systems-digest","recipients":320,"region":"us-central1"}',
}

const jobTypeOptionsJson = JSON.stringify(JOB_TYPE_OPTIONS)

const config = useRuntimeConfig()
const apiBase = computed(() =>
  String(config.public.taskQueueApiUrl || 'http://localhost:8083').replace(/\/+$/, '')
)

// Connection & telemetry state
const apiStatus = ref<'connecting' | 'online' | 'offline'>('connecting')
const redisStatus = ref<'connecting' | 'connected' | 'disconnected'>('connecting')
const apiError = ref<string>('')
const actionFeedback = ref<string>('')

const jobs = ref<TaskJob[]>([])
const stats = ref<QueueStats>({
  queued: 0,
  processing: 0,
  completed: 0,
  failed: 0,
  avgDurationMs: 0,
  activeWorkers: 0,
})
const workers = ref<WorkerHeartbeat[]>([
  { id: 'worker-1', state: 'idle', job_id: '', job_type: '', processed: 0, last_seen_ms: 0 },
  { id: 'worker-2', state: 'idle', job_id: '', job_type: '', processed: 0, last_seen_ms: 0 },
  { id: 'worker-3', state: 'idle', job_id: '', job_type: '', processed: 0, last_seen_ms: 0 },
])

// Dispatcher controls
const selectedType = ref<string>('matrix_compute')
const selectedPriority = ref<JobPriority>('normal')
const payloadInput = ref<string>('')
const isDispatching = ref<boolean>(false)
const isBursting = ref<boolean>(false)
const isClearing = ref<boolean>(false)

// Live polling & filter controls
const autoPollEnabled = ref<boolean>(true)
const feedFilter = ref<FeedFilter>('all')
const lastUpdatedLabel = ref<string>('—')
let pollTimer: ReturnType<typeof setTimeout> | null = null
let feedbackTimer: ReturnType<typeof setTimeout> | null = null
let fastPollUntil = 0
let pollTickCount = 0
let isUnmounted = false

const isQueueActive = computed(
  () => stats.value.queued > 0 || stats.value.processing > 0 || Date.now() < fastPollUntil
)

const currentPollIntervalMs = computed(() =>
  stats.value.queued > 0 || stats.value.processing > 0 || Date.now() < fastPollUntil ? 900 : 4000
)

const totalTrackedWorkload = computed(
  () => stats.value.queued + stats.value.processing + stats.value.completed + stats.value.failed
)

const drainProgressPercent = computed(() => {
  const total = totalTrackedWorkload.value
  if (total === 0) return 0
  const finished = stats.value.completed + stats.value.failed
  return Math.min(100, Math.max(0, Math.round((finished / total) * 100)))
})

const drainProgressLabel = computed(() => {
  if (totalTrackedWorkload.value === 0) {
    return 'Queue Idle — Dispatch or burst jobs to benchmark Go worker throughput'
  }
  if (stats.value.queued > 0 || stats.value.processing > 0) {
    return `Draining Queue (${stats.value.completed + stats.value.failed} / ${totalTrackedWorkload.value} processed · ${stats.value.processing} active goroutines)`
  }
  return `Queue Drained (${stats.value.completed} completed${stats.value.failed > 0 ? `, ${stats.value.failed} failed` : ''})`
})

const displayWorkers = computed<WorkerHeartbeat[]>(() => {
  if (workers.value.length > 0) return workers.value
  return [
    { id: 'worker-1', state: 'idle', job_id: '', job_type: '', processed: 0, last_seen_ms: 0 },
    { id: 'worker-2', state: 'idle', job_id: '', job_type: '', processed: 0, last_seen_ms: 0 },
    { id: 'worker-3', state: 'idle', job_id: '', job_type: '', processed: 0, last_seen_ms: 0 },
  ]
})

const filteredJobs = computed<TaskJob[]>(() => {
  if (feedFilter.value === 'active') {
    return jobs.value.filter(j => j.status === 'queued' || j.status === 'processing')
  }
  if (feedFilter.value === 'completed') {
    return jobs.value.filter(j => j.status === 'completed')
  }
  if (feedFilter.value === 'failed') {
    return jobs.value.filter(j => j.status === 'failed')
  }
  return jobs.value
})

const payloadPlaceholder = computed(
  () => SAMPLE_PAYLOADS[selectedType.value] || '{"message":"hello from nuxt"}'
)

function showTransientFeedback(msg: string) {
  actionFeedback.value = msg
  if (feedbackTimer) clearTimeout(feedbackTimer)
  feedbackTimer = setTimeout(() => {
    actionFeedback.value = ''
  }, 3500)
}

async function fetchHealth() {
  try {
    const res = await fetch(`${apiBase.value}/health`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    })
    if (!res.ok) {
      throw new Error(`Health check returned HTTP ${res.status}`)
    }
    const data = (await res.json()) as HealthResponse
    apiStatus.value = data.status === 'ok' ? 'online' : 'offline'
    redisStatus.value = data.redis === 'connected' ? 'connected' : 'disconnected'
    if (Array.isArray(data.workers) && data.workers.length > 0) {
      workers.value = data.workers
    }
  } catch (err) {
    apiStatus.value = 'offline'
    redisStatus.value = 'disconnected'
    console.warn('[TaskQueue] Health check error:', err)
  }
}

async function fetchJobs() {
  try {
    const res = await fetch(`${apiBase.value}/jobs?limit=40`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
    })
    if (!res.ok) {
      throw new Error(`GET /jobs failed with HTTP ${res.status}`)
    }
    const data = (await res.json()) as JobsResponse
    jobs.value = Array.isArray(data.jobs) ? data.jobs : []
    if (data.stats) {
      stats.value = data.stats
    }
    if (Array.isArray(data.workers) && data.workers.length > 0) {
      workers.value = data.workers
    }
    apiStatus.value = 'online'
    redisStatus.value = 'connected'
    lastUpdatedLabel.value = new Date().toLocaleTimeString([], {
      hour12: false,
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })
  } catch (err) {
    apiStatus.value = 'offline'
    console.warn('[TaskQueue] Poll error:', err)
  }
}

function scheduleNextPoll() {
  if (pollTimer) {
    clearTimeout(pollTimer)
    pollTimer = null
  }
  if (isUnmounted || !autoPollEnabled.value) return

  pollTimer = setTimeout(async () => {
    pollTickCount += 1
    if (apiStatus.value !== 'online' || pollTickCount % 10 === 0) {
      await Promise.all([fetchHealth(), fetchJobs()])
    } else {
      await fetchJobs()
    }
    scheduleNextPoll()
  }, currentPollIntervalMs.value)
}

function triggerFastPollingWindow(durationMs = 5000) {
  fastPollUntil = Date.now() + durationMs
  if (autoPollEnabled.value) {
    scheduleNextPoll()
  }
}

async function handleEnqueueSingle() {
  if (isDispatching.value) return
  isDispatching.value = true
  apiError.value = ''

  let parsedPayload: unknown = undefined
  const trimmed = payloadInput.value.trim()
  if (trimmed.length > 0) {
    try {
      parsedPayload = JSON.parse(trimmed)
    } catch {
      parsedPayload = { message: trimmed }
    }
  }

  try {
    const res = await fetch(`${apiBase.value}/jobs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        type: selectedType.value,
        priority: selectedPriority.value,
        ...(parsedPayload !== undefined ? { payload: parsedPayload } : {}),
      }),
    })

    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}))
      throw new Error(errBody.error || `POST /jobs returned HTTP ${res.status}`)
    }

    const created = await res.json()
    showTransientFeedback(`Enqueued ${created.jobId || 'job'} (${selectedType.value} · ${selectedPriority.value})`)
    triggerFastPollingWindow(5000)
    await fetchJobs()
  } catch (err) {
    apiError.value = err instanceof Error ? err.message : 'Failed to enqueue job'
  } finally {
    isDispatching.value = false
  }
}

async function handleEnqueueBurst() {
  if (isBursting.value) return
  isBursting.value = true
  apiError.value = ''

  try {
    const res = await fetch(`${apiBase.value}/jobs/burst`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ count: 8 }),
    })

    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}))
      throw new Error(errBody.error || `POST /jobs/burst returned HTTP ${res.status}`)
    }

    const data = await res.json()
    feedFilter.value = 'all'
    showTransientFeedback(`Dispatched burst of ${data.count || 8} jobs across priority lanes`)
    triggerFastPollingWindow(8000)
    await fetchJobs()
  } catch (err) {
    apiError.value = err instanceof Error ? err.message : 'Failed to enqueue job burst'
  } finally {
    isBursting.value = false
  }
}

async function handleClearHistory() {
  if (isClearing.value) return
  isClearing.value = true
  apiError.value = ''

  try {
    const res = await fetch(`${apiBase.value}/jobs`, {
      method: 'DELETE',
    })
    if (!res.ok) {
      throw new Error(`DELETE /jobs returned HTTP ${res.status}`)
    }
    const data = await res.json()
    showTransientFeedback(`Cleared ${data.deletedCount ?? 0} completed jobs`)
    await fetchJobs()
  } catch (err) {
    apiError.value = err instanceof Error ? err.message : 'Failed to clear job history'
  } finally {
    isClearing.value = false
  }
}

// Design System Web Component event handlers
function onJobTypeChange(e: Event) {
  const detail = (e as CustomEvent<{ value: string }>).detail
  if (detail?.value) {
    selectedType.value = detail.value
  }
}

function onPayloadInput(e: Event) {
  const path0 = e.composedPath?.()?.[0] as HTMLInputElement | undefined
  if (path0 && typeof path0.value === 'string') {
    payloadInput.value = path0.value
    return
  }
  const detail = (e as CustomEvent).detail
  if (Array.isArray(detail) && typeof detail[0] === 'string') {
    payloadInput.value = detail[0]
    return
  }
  const target = e.target as HTMLInputElement | null
  if (target && typeof target.value === 'string') {
    payloadInput.value = target.value
  }
}

function onPriorityChipClick(e: Event, priority: JobPriority) {
  if (e instanceof CustomEvent) return
  selectedPriority.value = priority
}

function onSamplePayloadChipClick(e: Event, mode: 'sample' | 'fail' | 'clear') {
  if (e instanceof CustomEvent) return
  if (mode === 'clear') {
    payloadInput.value = ''
    return
  }
  if (mode === 'fail') {
    payloadInput.value = '{"simulateFail":true,"reason":"chaos_injection_test"}'
    return
  }
  payloadInput.value = SAMPLE_PAYLOADS[selectedType.value] || ''
}

function onFilterChipClick(e: Event, nextFilter: FeedFilter) {
  if (e instanceof CustomEvent) return
  feedFilter.value = nextFilter
}

function onPollingToggle(e: Event) {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (!detail) return
  autoPollEnabled.value = detail.checked
  if (detail.checked) {
    void fetchJobs()
    scheduleNextPoll()
  } else if (pollTimer) {
    clearTimeout(pollTimer)
    pollTimer = null
  }
}

function statusBadgeVariant(status: JobStatus): 'warning' | 'primary' | 'success' | 'error' {
  if (status === 'queued') return 'warning'
  if (status === 'processing') return 'primary'
  if (status === 'completed') return 'success'
  return 'error'
}

function priorityBadgeVariant(priority: JobPriority): 'secondary' | 'neutral' | 'primary' {
  if (priority === 'high') return 'secondary'
  if (priority === 'normal') return 'primary'
  return 'neutral'
}

function formatJobType(type: string): string {
  return type.replace(/_/g, ' ')
}

function formatTimestamp(iso: string): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleTimeString([], {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

function formatPayloadPreview(payload: unknown): string {
  if (payload === null || payload === undefined) return '{}'
  if (typeof payload === 'string') return payload
  try {
    const str = JSON.stringify(payload)
    return str.length > 96 ? `${str.slice(0, 93)}...` : str
  } catch {
    return String(payload)
  }
}

onMounted(async () => {
  await Promise.all([fetchHealth(), fetchJobs()])
  scheduleNextPoll()
})

onBeforeUnmount(() => {
  isUnmounted = true
  if (pollTimer) {
    clearTimeout(pollTimer)
    pollTimer = null
  }
  if (feedbackTimer) {
    clearTimeout(feedbackTimer)
    feedbackTimer = null
  }
})
</script>

<template>
  <div class="task-queue-workbench">
    <!-- Header -->
    <header class="workbench-header">
      <div class="header-top">
        <div class="header-meta">
          <span class="eyebrow">// SYSTEMS ENGINEERING &amp; POLYGLOT CONCURRENCY</span>
          <ClientOnly>
            <base-badge
              v-if="apiStatus === 'online'"
              variant="success"
              size="sm"
              dot="true"
              pulse="true"
              label="Node API Online"
            />
            <base-badge
              v-else-if="apiStatus === 'connecting'"
              variant="warning"
              size="sm"
              dot="true"
              label="Connecting to Cloud Run..."
            />
            <base-badge
              v-else
              variant="error"
              size="sm"
              dot="true"
              label="API Unreachable"
            />

            <base-badge
              :variant="redisStatus === 'connected' ? 'primary' : 'neutral'"
              size="sm"
              dot="true"
              :label="redisStatus === 'connected' ? 'Redis 7 Sidecar · Connected' : 'Redis · Standby'"
            />

            <base-badge
              variant="secondary"
              size="sm"
              :label="`${stats.activeWorkers || displayWorkers.length} Go Goroutines`"
            />
          </ClientOnly>
        </div>

        <div class="poll-control">
          <ClientOnly>
            <base-toggle
              size="sm"
              :checked="autoPollEnabled ? 'true' : 'false'"
              :label="autoPollEnabled ? `Live Telemetry (${isQueueActive ? '0.9s' : '4s'})` : 'Telemetry Paused'"
              @change="onPollingToggle"
            />
          </ClientOnly>
        </div>
      </div>

      <div class="header-body">
        <h1>Distributed Task Queue</h1>
        <p class="subtitle">
          Asynchronous producer-consumer pipeline deployed as a <strong>3-container Google Cloud Run pod</strong> sharing
          <code>127.0.0.1</code> loopback. Enqueue single workloads or trigger a burst spike from the
          <strong>Node.js/Express</strong> producer into <strong>Redis 7</strong> priority lists and watch concurrent
          <strong>Go</strong> goroutines drain them via blocking <code>BRPOP</code>.
        </p>
      </div>
    </header>

    <!-- Error Alert -->
    <ClientOnly>
      <div v-if="apiError" class="alert-row">
        <base-alert
          variant="error"
          title="Task Queue Request Failed"
          :message="apiError"
          dismissible="true"
          @dismiss="apiError = ''"
        />
      </div>
    </ClientOnly>

    <!-- Live Polyglot Architecture Pipeline -->
    <section class="arch-section" aria-label="Live multi-container architecture topology">
      <ClientOnly>
        <base-card variant="default" padding="md">
          <div slot="header" class="card-header-flex">
            <span class="panel-eyebrow">// CLOUD RUN MULTI-CONTAINER POD TOPOLOGY (SHARED LOCALHOST)</span>
            <span class="timestamp-readout">Last sync: {{ lastUpdatedLabel }}</span>
          </div>

          <div class="arch-pipeline">
            <div class="arch-node">
              <div class="node-kicker">CLIENT MFE</div>
              <div class="node-title">Nuxt 4 Host</div>
              <div class="node-detail">REST Dispatcher &amp; Adaptive Poller</div>
            </div>

            <div class="arch-arrow" aria-hidden="true">
              <span class="arrow-protocol">HTTPS</span>
              <span class="arrow-line">→</span>
            </div>

            <div class="arch-node" :class="{ 'is-healthy': apiStatus === 'online' }">
              <div class="node-kicker">INGRESS :8080</div>
              <div class="node-title">Node / Express API</div>
              <div class="node-detail"><code>LPUSH</code> &amp; Pipeline Telemetry</div>
            </div>

            <div class="arch-arrow" aria-hidden="true">
              <span class="arrow-protocol">TCP :6379</span>
              <span class="arrow-line">→</span>
            </div>

            <div class="arch-node" :class="{ 'is-busy': stats.queued > 0 }">
              <div class="node-kicker">BROKER SIDECAR</div>
              <div class="node-title">Redis 7 Lists &amp; Hashes</div>
              <div class="node-detail">
                <code>high → normal → low</code> ({{ stats.queued }} queued)
              </div>
            </div>

            <div class="arch-arrow" aria-hidden="true">
              <span class="arrow-protocol">BRPOP</span>
              <span class="arrow-line">→</span>
            </div>

            <div class="arch-node worker-pool-node" :class="{ 'is-busy': stats.processing > 0 }">
              <div class="node-kicker">CONSUMER SIDECAR</div>
              <div class="node-title">Go Goroutine Workers</div>
              <div class="goroutine-lanes">
                <div
                  v-for="w in displayWorkers"
                  :key="w.id"
                  class="goroutine-pill"
                  :class="{ busy: w.state === 'processing' }"
                >
                  <span class="g-dot" aria-hidden="true"></span>
                  <span class="g-name">{{ w.id }}</span>
                  <span class="g-meta">
                    {{ w.state === 'processing' && w.job_type ? formatJobType(w.job_type) : `${w.processed} done` }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </base-card>
      </ClientOnly>
    </section>

    <!-- Live Queue Telemetry Cards -->
    <section class="telemetry-grid" aria-label="Live queue telemetry">
      <ClientOnly>
        <base-card variant="elevated" padding="md">
          <div class="metric-card">
            <span class="metric-label">QUEUE DEPTH</span>
            <span class="metric-value" :class="{ accent: stats.queued > 0 }">{{ stats.queued }}</span>
            <span class="metric-sub">Awaiting <code>BRPOP</code> in Redis</span>
          </div>
        </base-card>

        <base-card variant="elevated" padding="md">
          <div class="metric-card">
            <span class="metric-label">PROCESSING</span>
            <span class="metric-value" :class="{ active: stats.processing > 0 }">
              {{ stats.processing }}
              <small class="metric-denom">/ {{ stats.activeWorkers || 3 }}</small>
            </span>
            <span class="metric-sub">Active Go worker goroutines</span>
          </div>
        </base-card>

        <base-card variant="elevated" padding="md">
          <div class="metric-card">
            <span class="metric-label">COMPLETED</span>
            <div class="metric-value-row">
              <span class="metric-value success">{{ stats.completed }}</span>
              <base-badge
                v-if="stats.failed > 0"
                variant="error"
                size="sm"
                :label="`${stats.failed} failed`"
              />
            </div>
            <span class="metric-sub">Persisted in Redis job hashes</span>
          </div>
        </base-card>

        <base-card variant="elevated" padding="md">
          <div class="metric-card">
            <span class="metric-label">AVG LATENCY</span>
            <span class="metric-value">
              {{ stats.avgDurationMs > 0 ? `${stats.avgDurationMs}` : '—' }}
              <small v-if="stats.avgDurationMs > 0" class="metric-denom">ms</small>
            </span>
            <span class="metric-sub">Mean Go execution duration</span>
          </div>
        </base-card>
      </ClientOnly>
    </section>

    <!-- Throughput Progress Bar -->
    <section class="progress-section" aria-label="Queue drain throughput progress">
      <ClientOnly>
        <base-card variant="outlined" padding="sm">
          <div class="progress-wrap">
            <base-progress
              :value="drainProgressPercent"
              :max="100"
              :label="drainProgressLabel"
              show-value="true"
            />
          </div>
        </base-card>
      </ClientOnly>
    </section>

    <!-- Main 2-Column Workspace: Job Dispatcher + Live Job Feed -->
    <div class="workspace-grid">
      <!-- Left: Job Dispatcher -->
      <section class="dispatcher-col" aria-label="Job dispatcher controls">
        <ClientOnly>
          <base-card variant="elevated" padding="md">
            <div slot="header" class="card-header-flex">
              <span class="panel-eyebrow">// PRODUCER DISPATCHER</span>
              <base-badge variant="primary" size="sm" label="POST /jobs" />
            </div>

            <div class="dispatcher-form">
              <base-select
                label="Workload Type"
                :options="jobTypeOptionsJson"
                :value="selectedType"
                hint="Select the domain routine executed by the Go worker pool"
                @change="onJobTypeChange"
              />

              <div class="field-group">
                <span class="field-label">Queue Priority Lane</span>
                <div class="chip-row" role="group" aria-label="Select priority lane">
                  <base-chip
                    label="High (BRPOP 1st)"
                    clickable="true"
                    :active="selectedPriority === 'high' || undefined"
                    @click="onPriorityChipClick($event, 'high')"
                  />
                  <base-chip
                    label="Normal"
                    clickable="true"
                    :active="selectedPriority === 'normal' || undefined"
                    @click="onPriorityChipClick($event, 'normal')"
                  />
                  <base-chip
                    label="Low"
                    clickable="true"
                    :active="selectedPriority === 'low' || undefined"
                    @click="onPriorityChipClick($event, 'low')"
                  />
                </div>
              </div>

              <div class="field-group">
                <base-input
                  label="Custom JSON or Message Payload (Optional)"
                  :placeholder="payloadPlaceholder"
                  :model-value="payloadInput"
                  hint="Leave blank for realistic domain defaults, or inject custom JSON"
                  @input="onPayloadInput"
                />
                <div class="preset-chip-row">
                  <base-chip
                    label="Fill Sample JSON"
                    clickable="true"
                    @click="onSamplePayloadChipClick($event, 'sample')"
                  />
                  <base-chip
                    label="Inject Failure Test"
                    clickable="true"
                    @click="onSamplePayloadChipClick($event, 'fail')"
                  />
                  <base-chip
                    v-if="payloadInput.length > 0"
                    label="Reset"
                    clickable="true"
                    @click="onSamplePayloadChipClick($event, 'clear')"
                  />
                </div>
              </div>

              <div class="dispatcher-actions">
                <base-button
                  variant="primary"
                  :disabled="isDispatching || undefined"
                  @click="handleEnqueueSingle"
                >
                  {{ isDispatching ? 'Enqueuing...' : 'Enqueue Job' }}
                </base-button>

                <base-button
                  variant="outline"
                  :disabled="isBursting || undefined"
                  @click="handleEnqueueBurst"
                >
                  {{ isBursting ? 'Spiking Queue...' : '⚡ Burst 8 Jobs' }}
                </base-button>
              </div>

              <div class="secondary-actions">
                <base-button
                  variant="ghost"
                  size="sm"
                  :disabled="isClearing || (stats.completed === 0 && stats.failed === 0) || undefined"
                  @click="handleClearHistory"
                >
                  {{ isClearing ? 'Clearing...' : 'Clear Completed History' }}
                </base-button>

                <span v-if="actionFeedback" class="feedback-note" role="status">
                  {{ actionFeedback }}
                </span>
              </div>
            </div>
          </base-card>
        </ClientOnly>
      </section>

      <!-- Right: Live Job Feed -->
      <section class="feed-col" aria-label="Live job execution feed">
        <ClientOnly>
          <base-card variant="default" padding="none">
            <div slot="header" class="feed-header">
              <div class="feed-title-group">
                <span class="panel-eyebrow">// LIVE JOB EXECUTION FEED</span>
                <base-badge variant="neutral" size="sm" :label="`${filteredJobs.length} shown`" />
              </div>

              <div class="feed-filters" role="group" aria-label="Filter jobs by state">
                <base-chip
                  label="All"
                  clickable="true"
                  :active="feedFilter === 'all' || undefined"
                  @click="onFilterChipClick($event, 'all')"
                />
                <base-chip
                  :label="`Active (${stats.queued + stats.processing})`"
                  clickable="true"
                  :active="feedFilter === 'active' || undefined"
                  @click="onFilterChipClick($event, 'active')"
                />
                <base-chip
                  label="Completed"
                  clickable="true"
                  :active="feedFilter === 'completed' || undefined"
                  @click="onFilterChipClick($event, 'completed')"
                />
                <base-chip
                  v-if="stats.failed > 0 || feedFilter === 'failed'"
                  :label="`Failed (${stats.failed})`"
                  clickable="true"
                  :active="feedFilter === 'failed' || undefined"
                  @click="onFilterChipClick($event, 'failed')"
                />
              </div>
            </div>

            <div v-if="filteredJobs.length === 0" class="empty-feed">
              <p class="empty-title">No jobs matching current view</p>
              <p class="empty-copy">
                Dispatch a single task or trigger an 8-job burst spike to watch <code>worker-1</code>,
                <code>worker-2</code>, and <code>worker-3</code> process workloads concurrently.
              </p>
              <base-button variant="outline" size="sm" @click="handleEnqueueBurst">
                ⚡ Trigger 8-Job Burst Demo
              </base-button>
            </div>

            <div v-else class="job-table-wrap">
              <table class="job-table">
                <thead>
                  <tr>
                    <th>Job / Time</th>
                    <th>Workload</th>
                    <th>Status</th>
                    <th>Go Worker</th>
                    <th>Duration</th>
                    <th>Output / Payload</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="job in filteredJobs"
                    :key="job.id"
                    :class="['job-row', `is-${job.status}`]"
                  >
                    <td class="col-id">
                      <code class="job-id">{{ job.id }}</code>
                      <span class="job-time">{{ formatTimestamp(job.created_at) }}</span>
                    </td>

                    <td class="col-type">
                      <span class="job-type-name">{{ formatJobType(job.type) }}</span>
                      <base-badge
                        :variant="priorityBadgeVariant(job.priority)"
                        size="sm"
                        :label="job.priority.toUpperCase()"
                      />
                    </td>

                    <td class="col-status">
                      <base-badge
                        :variant="statusBadgeVariant(job.status)"
                        size="sm"
                        dot="true"
                        :pulse="job.status === 'processing' ? 'true' : 'false'"
                        :label="job.status"
                      />
                    </td>

                    <td class="col-worker">
                      <base-badge
                        v-if="job.worker_id"
                        variant="secondary"
                        size="sm"
                        :label="job.worker_id"
                      />
                      <span v-else class="muted-cell">queued</span>
                    </td>

                    <td class="col-duration">
                      <span v-if="typeof job.duration_ms === 'number'" class="duration-val">
                        {{ job.duration_ms }} ms
                      </span>
                      <span v-else-if="job.status === 'processing'" class="duration-live">
                        running...
                      </span>
                      <span v-else class="muted-cell">—</span>
                    </td>

                    <td class="col-result">
                      <div v-if="job.result" class="result-text" :class="{ failed: job.status === 'failed' }">
                        {{ job.result }}
                      </div>
                      <div class="payload-preview">
                        <code>{{ formatPayloadPreview(job.payload) }}</code>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </base-card>
        </ClientOnly>
      </section>
    </div>
  </div>
</template>

<style scoped>
.task-queue-workbench {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

/* Header */
.workbench-header {
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--border-color);
}

.header-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin-bottom: var(--space-3);
}

.header-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.55rem;
}

.eyebrow {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 600;
  letter-spacing: 0.07em;
  color: var(--brand-secondary);
  margin-right: 0.25rem;
}

.header-body h1 {
  margin: 0 0 var(--space-2) 0;
  font-size: clamp(1.85rem, 3.4vw, 2.5rem);
  font-weight: 700;
  letter-spacing: -0.025em;
}

.subtitle {
  margin: 0;
  max-width: 78ch;
  color: var(--text-muted);
  font-size: 0.98rem;
  line-height: 1.65;
}

.subtitle strong {
  color: var(--text-main);
  font-weight: 600;
}

.subtitle code {
  font-size: 0.86rem;
  padding: 0.12rem 0.4rem;
  border-radius: 4px;
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  color: var(--brand-primary);
}

.alert-row {
  width: 100%;
}

/* Shared Card Header Helpers */
.card-header-flex {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  flex-wrap: wrap;
  width: 100%;
}

.panel-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  font-weight: 600;
  letter-spacing: 0.07em;
  color: var(--brand-secondary);
}

.timestamp-readout {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--text-subtle);
}

/* Architecture Pipeline */
.arch-pipeline {
  display: grid;
  grid-template-columns: 1fr auto 1fr auto 1.15fr auto 1.45fr;
  align-items: stretch;
  gap: 0.65rem;
}

.arch-node {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.28rem;
  padding: 0.85rem 0.95rem;
  border-radius: var(--radius-md);
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
}

.arch-node.is-healthy {
  border-color: var(--brand-primary-border);
}

.arch-node.is-busy {
  border-color: var(--brand-secondary);
  box-shadow: 0 0 18px rgba(249, 115, 22, 0.14);
}

.node-kicker {
  font-family: var(--font-mono);
  font-size: 0.66rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--text-subtle);
}

.node-title {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--text-main);
}

.node-detail {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.node-detail code {
  color: var(--brand-primary);
  font-size: 0.74rem;
}

.arch-arrow {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.1rem;
  padding: 0 0.15rem;
  color: var(--text-subtle);
}

.arrow-protocol {
  font-family: var(--font-mono);
  font-size: 0.62rem;
  letter-spacing: 0.05em;
  color: var(--brand-primary);
  white-space: nowrap;
}

.arrow-line {
  font-family: var(--font-mono);
  font-size: 1.05rem;
  color: var(--border-strong);
}

.goroutine-lanes {
  display: flex;
  flex-direction: column;
  gap: 0.32rem;
  margin-top: 0.25rem;
}

.goroutine-pill {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.22rem 0.5rem;
  border-radius: 6px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-subtle);
  font-family: var(--font-mono);
  font-size: 0.7rem;
}

.goroutine-pill.busy {
  border-color: var(--brand-primary-border);
  background: var(--brand-primary-soft);
}

.g-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--text-subtle);
  flex-shrink: 0;
}

.goroutine-pill.busy .g-dot {
  background: var(--status-success);
  box-shadow: 0 0 8px var(--status-success);
}

.g-name {
  font-weight: 600;
  color: var(--text-main);
  margin-right: auto;
}

.g-meta {
  color: var(--text-muted);
  font-size: 0.67rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.goroutine-pill.busy .g-meta {
  color: var(--brand-primary);
}

/* Telemetry Cards */
.telemetry-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-3);
}

.metric-card {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.metric-label {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.07em;
  color: var(--text-muted);
}

.metric-value-row {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
}

.metric-value {
  font-family: var(--font-mono);
  font-size: 1.95rem;
  font-weight: 700;
  line-height: 1.15;
  color: var(--text-main);
  font-variant-numeric: tabular-nums;
}

.metric-value.accent {
  color: var(--brand-secondary);
}

.metric-value.active {
  color: var(--brand-primary);
}

.metric-value.success {
  color: var(--status-success);
}

.metric-denom {
  font-size: 0.92rem;
  font-weight: 500;
  color: var(--text-subtle);
}

.metric-sub {
  font-size: 0.78rem;
  color: var(--text-subtle);
}

.metric-sub code {
  font-size: 0.74rem;
  color: var(--text-muted);
}

.progress-wrap {
  padding: 0.2rem 0.35rem;
}

/* Main Workspace Grid */
.workspace-grid {
  display: grid;
  grid-template-columns: minmax(310px, 380px) minmax(0, 1fr);
  gap: var(--space-4);
  align-items: start;
}

.dispatcher-col,
.feed-col {
  min-width: 0;
}

.dispatcher-form {
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
}

.field-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.field-label {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-main);
}

.chip-row,
.preset-chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.dispatcher-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.65rem;
  padding-top: 0.25rem;
}

.secondary-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding-top: 0.5rem;
  border-top: 1px solid var(--border-subtle);
}

.feedback-note {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--status-success);
}

/* Live Job Feed */
.feed-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 0.95rem 1.25rem;
}

.feed-title-group {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.feed-filters {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.empty-feed {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 0.75rem;
  padding: 3.25rem 1.5rem;
}

.empty-title {
  margin: 0;
  font-size: 1.02rem;
  font-weight: 600;
  color: var(--text-main);
}

.empty-copy {
  margin: 0;
  max-width: 48ch;
  font-size: 0.88rem;
  color: var(--text-muted);
}

.empty-copy code {
  color: var(--brand-primary);
}

.job-table-wrap {
  width: 100%;
  overflow-x: auto;
  max-height: 600px;
  overflow-y: auto;
}

.job-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}

.job-table thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  background: var(--code-bg);
  border-bottom: 1px solid var(--border-color);
  padding: 0.68rem 0.9rem;
  text-align: left;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-subtle);
  white-space: nowrap;
}

.job-row {
  border-bottom: 1px solid var(--border-subtle);
  transition: background-color var(--transition-fast);
}

.job-row:last-child {
  border-bottom: none;
}

.job-row:hover {
  background: rgba(255, 255, 255, 0.02);
}

.job-row.is-processing {
  background: rgba(86, 204, 242, 0.055);
}

.job-row.is-queued {
  background: rgba(249, 115, 22, 0.04);
}

.job-table td {
  padding: 0.75rem 0.9rem;
  vertical-align: middle;
}

.col-id {
  white-space: nowrap;
}

.job-id {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--brand-primary);
}

.job-time {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.69rem;
  color: var(--text-subtle);
  margin-top: 0.12rem;
}

.col-type {
  white-space: nowrap;
}

.job-type-name {
  display: block;
  font-weight: 600;
  color: var(--text-main);
  text-transform: capitalize;
  margin-bottom: 0.22rem;
}

.col-status,
.col-worker,
.col-duration {
  white-space: nowrap;
}

.duration-val {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-main);
  font-variant-numeric: tabular-nums;
}

.duration-live {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  color: var(--brand-primary);
}

.muted-cell {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-subtle);
}

.col-result {
  min-width: 240px;
}

.result-text {
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--text-main);
  margin-bottom: 0.2rem;
  line-height: 1.4;
}

.result-text.failed {
  color: var(--status-error);
}

.payload-preview code {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.71rem;
  color: var(--text-muted);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  border-radius: 4px;
  padding: 0.12rem 0.42rem;
  word-break: break-all;
}

/* Responsive Breakpoints */
@media (max-width: 1040px) {
  .arch-pipeline {
    grid-template-columns: 1fr;
    gap: 0.5rem;
  }

  .arch-arrow {
    flex-direction: row;
    justify-content: flex-start;
    gap: 0.5rem;
    padding: 0 0.5rem;
  }

  .workspace-grid {
    /* minmax(0, …), not bare 1fr (= minmax(auto, 1fr)): otherwise the track
       floors at the columns' min-content (the dispatcher select label)
       and the grid overflows narrow viewports instead of wrapping. */
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 760px) {
  .telemetry-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .dispatcher-actions {
    grid-template-columns: 1fr;
  }
}
</style>
