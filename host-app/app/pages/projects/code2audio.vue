<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

useSeoMeta({
  title: 'Code2Audio — Cloud Run GPU Audiobook Studio · Polyglot Lab',
  description:
    'Convert technical software engineering PDFs into chaptered .m4b audiobooks using Docling, Gemini API narration, Kokoro-82M neural TTS, and scale-to-zero Cloud Run NVIDIA L4 GPU Jobs.',
})

type ActiveTab = 'sample' | 'studio'
type JobMode = 'preview' | 'full'
type SignpostMode = 'both' | 'voice' | 'chimes' | 'none'

interface SampleChunk {
  chunk_id: string
  kind: 'heading' | 'prose' | 'code' | 'table' | 'figure'
  voice: string
  chimes: boolean
  language: string | null
  source_label: string
  raw_text: string
  spoken_text: string
  content_hash: string
  start_ms: number
  end_ms: number
  duration_ms: number
}

interface SampleExcerpt {
  title: string
  chapter: string
  gemini_model: string
  voices: { prose: string; code: string }
  signpost_mode: string
  sample_rate: number
  total_duration_ms: number
  raw_markdown: string
  audio_url?: string
  chunks: SampleChunk[]
}

interface StageSnapshot {
  status: 'pending' | 'running' | 'completed' | 'failed'
  completed_items: number
  total_items: number
  detail: string
  started_at?: string | null
  completed_at?: string | null
}

interface ChapterMarker {
  chapter_index: number
  title: string
  start_ms: number
  end_ms: number
}

interface JobRecord {
  job_id: string
  filename?: string
  book_label?: string
  book_slug?: string
  file_size_bytes?: number
  state: string
  progress_percent: number
  current_detail: string
  mode?: JobMode
  gemini_model?: string
  options?: {
    mode: JobMode
    gemini_model: string
    voice: string
    code_voice: string
    signpost_mode: SignpostMode
    extract_figures: boolean
    do_ocr: boolean
  }
  stages?: Record<string, StageSnapshot>
  execution_name?: string | null
  gpu_accelerator: string
  chunk_counts?: Record<string, number>
  chapters?: ChapterMarker[]
  chapter_count?: number
  total_duration_ms: number
  output_filename?: string | null
  output_size_bytes?: number
  error?: string | null
  created_at: string
  updated_at: string
  completed_at?: string | null
}

interface HealthResponse {
  status: string
  service: string
  storage: string
  dispatcher: string
  gpu_job_configured: boolean
  studio_auth_configured: boolean
  default_gemini_model: string
  active_jobs: number
  max_active_jobs: number
}

const FALLBACK_SAMPLE: SampleExcerpt = {
  title: 'Systems Engineering in Practice (Pre-Converted Excerpt)',
  chapter: 'Chapter 4: Bounded Concurrency & Backpressure',
  gemini_model: 'gemini-2.5-flash',
  voices: { prose: 'af_heart', code: 'am_adam' },
  signpost_mode: 'both',
  sample_rate: 24000,
  total_duration_ms: 70716,
  raw_markdown: '',
  audio_url: '/audio/code2audio-sample.wav',
  chunks: [
    {
      chunk_id: 'ch04_0001',
      kind: 'heading',
      voice: 'af_heart',
      chimes: false,
      language: null,
      source_label: 'Docling H1 -> Chapter Marker',
      raw_text: 'Chapter 4: Bounded Concurrency & Backpressure',
      spoken_text: 'Chapter 4. Bounded Concurrency and Backpressure.',
      content_hash: 'fdd3ca524e8c',
      start_ms: 0,
      end_ms: 3374,
      duration_ms: 3374,
    },
    {
      chunk_id: 'ch04_0002',
      kind: 'prose',
      voice: 'af_heart',
      chimes: false,
      language: null,
      source_label: 'Regex Technical Normalizer (Direct TTS)',
      raw_text:
        'Unbounded task queues fail silently under bursty traffic when `queue_depth != 0` grows faster than workers drain it. By inserting an `O(1)` semaphore ahead of the worker pool, callers experience predictable backpressure instead of cascading memory exhaustion.',
      spoken_text:
        'Unbounded task queues fail silently under bursty traffic when queue_depth not equal to 0 grows faster than workers drain it. By inserting an big O of 1 semaphore ahead of the worker pool, callers experience predictable backpressure instead of cascading memory exhaustion.',
      content_hash: 'c60dff139616',
      start_ms: 3774,
      end_ms: 18220,
      duration_ms: 14446,
    },
    {
      chunk_id: 'ch04_0003',
      kind: 'code',
      voice: 'am_adam',
      chimes: true,
      language: 'python',
      source_label: 'Gemini 2.5 Flash Narration + Dual Voice & Chimes',
      raw_text:
        'async def bounded_map(items, worker, max_concurrency: int = 8):\n    sem = asyncio.Semaphore(max_concurrency)\n\n    async def _run(item):\n        async with sem:\n            return await worker(item)\n\n    return await asyncio.gather(*(_run(x) for x in items))',
      spoken_text:
        'To cap in-flight work without rewriting every downstream caller, this Python helper wraps an asynchronous worker inside a semaphore configured for eight concurrent slots. Each task acquires a permit before invoking the worker and releases it automatically when finished, allowing asyncio gather to fan out the entire batch while guaranteeing memory usage stays strictly bounded.',
      content_hash: 'c57a036b62f2',
      start_ms: 18620,
      end_ms: 38497,
      duration_ms: 19877,
    },
    {
      chunk_id: 'ch04_0004',
      kind: 'prose',
      voice: 'af_heart',
      chimes: false,
      language: null,
      source_label: 'Prose Passthrough (Direct TTS)',
      raw_text:
        'Choosing the right concurrency policy depends on whether latency spikes should shed load early or buffer work across transient bursts.',
      spoken_text:
        'Choosing the right concurrency policy depends on whether latency spikes should shed load early or buffer work across transient bursts.',
      content_hash: 'dc9e35a06807',
      start_ms: 38897,
      end_ms: 45206,
      duration_ms: 6309,
    },
    {
      chunk_id: 'ch04_0005',
      kind: 'table',
      voice: 'am_adam',
      chimes: true,
      language: null,
      source_label: 'Gemini 2.5 Flash Table Summary + Dual Voice & Chimes',
      raw_text:
        '| Strategy | Memory Bound | Backpressure | Best Fit |\n| :--- | :--- | :--- | :--- |\n| Unbounded Queue | Unbounded (OOM risk) | None | Never in production |\n| Bounded Semaphore | Strict O(k) ceiling | Smooth caller throttling | API workers & GPU jobs |\n| Drop-Oldest Ring | Fixed buffer size | Sheds stale items | Real-time telemetry |',
      spoken_text:
        'The table here compares three concurrency control strategies across memory safety, backpressure, and ideal workload fit. An unbounded queue risks out-of-memory crashes under load, whereas a bounded semaphore enforces a strict memory ceiling by smoothly throttling callers, making it ideal for API workers and GPU jobs. When real-time freshness matters most, a drop-oldest ring buffer keeps memory fixed by shedding stale items.',
      content_hash: '1e6d490b1cd0',
      start_ms: 45606,
      end_ms: 70716,
      duration_ms: 25110,
    },
  ],
}

const STAGE_META = [
  { key: 'parse', num: '01', label: 'Parse', desc: 'Docling PDF' },
  { key: 'chunk', num: '02', label: 'Chunk', desc: 'AST + Context' },
  { key: 'narrate', num: '03', label: 'Narrate', desc: 'Gemini API' },
  { key: 'synth', num: '04', label: 'Synth', desc: 'Kokoro L4 GPU' },
  { key: 'build', num: '05', label: 'Build', desc: 'FFmpeg .m4b' },
] as const

const GEMINI_MODELS = [
  { value: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash (Fast · Best Value)' },
  { value: 'gemini-2.5-pro', label: 'Gemini 2.5 Pro (Deepest Explanations)' },
  { value: 'gemini-2.5-flash-lite', label: 'Gemini 2.5 Flash Lite (Ultra-Fast)' },
]

const PROSE_VOICES = [
  { value: 'af_heart', label: 'af_heart (US Female · Warm)' },
  { value: 'af_bella', label: 'af_bella (US Female · Crisp)' },
  { value: 'bf_emma', label: 'bf_emma (UK Female · Clear)' },
  { value: 'am_michael', label: 'am_michael (US Male · Calm)' },
]

const CODE_VOICES = [
  { value: 'am_adam', label: 'am_adam (US Male · Technical)' },
  { value: 'am_michael', label: 'am_michael (US Male · Calm)' },
  { value: 'bm_george', label: 'bm_george (UK Male · Analytical)' },
  { value: 'af_heart', label: 'af_heart (Match Prose Voice)' },
]

const SIGNPOST_MODES: { value: SignpostMode; label: string }[] = [
  { value: 'both', label: 'Dual Voice + Chimes' },
  { value: 'voice', label: 'Dual Voice Only' },
  { value: 'chimes', label: 'Chimes Only' },
  { value: 'none', label: 'Single Voice (No Chimes)' },
]

const TOKEN_STORAGE_KEY = 'code2audio_studio_token'

const config = useRuntimeConfig()
const apiBase = computed(() =>
  String(config.public.code2audioApiUrl || 'http://localhost:8085').replace(/\/+$/, '')
)

const activeTab = ref<ActiveTab>('sample')

// Control plane health
const apiStatus = ref<'connecting' | 'online' | 'offline'>('connecting')
const healthInfo = ref<HealthResponse | null>(null)

// Public sample audio state
const sample = ref<SampleExcerpt>(FALLBACK_SAMPLE)
const sampleAudioSrc = ref<string>('/audio/code2audio-sample.wav')
const audioRef = ref<HTMLAudioElement | null>(null)
const isPlaying = ref<boolean>(false)
const currentTimeMs = ref<number>(0)
const durationMs = ref<number>(FALLBACK_SAMPLE.total_duration_ms)
const playbackRate = ref<number>(1)

// Studio passphrase auth state
const studioToken = ref<string>('')
const studioExpiresAt = ref<string>('')
const passphraseInput = ref<string>('')
const passphraseRef = ref<HTMLInputElement | null>(null)
const isUnlocking = ref<boolean>(false)
const authError = ref<string>('')

// Upload & job options
const selectedFile = ref<File | null>(null)
const isDragging = ref<boolean>(false)
const jobMode = ref<JobMode>('preview')
const geminiModel = ref<string>('gemini-2.5-flash')
const proseVoice = ref<string>('af_heart')
const codeVoice = ref<string>('am_adam')
const signpostMode = ref<SignpostMode>('both')
const extractFigures = ref<boolean>(false)
const doOcr = ref<boolean>(false)
const customTitle = ref<string>('')
const customAuthor = ref<string>('')

// Submission & live queue state
const isSubmitting = ref<boolean>(false)
const submitPhase = ref<string>('')
const submitError = ref<string>('')
const submitSuccess = ref<string>('')
const jobs = ref<JobRecord[]>([])
const activeJobsCount = ref<number>(0)
const maxActiveJobs = ref<number>(2)
const downloadUrls = ref<Record<string, string>>({})
const downloadingJobId = ref<string>('')

let pollTimer: ReturnType<typeof setTimeout> | null = null
let isUnmounted = false

const isUnlocked = computed(() => Boolean(studioToken.value))

const activeSampleChunk = computed<SampleChunk | null>(() => {
  const t = currentTimeMs.value
  return (
    sample.value.chunks.find(c => t >= c.start_ms && t <= c.end_ms) ??
    sample.value.chunks[0] ??
    null
  )
})

const progressRatio = computed(() => {
  if (!durationMs.value) return 0
  return Math.min(100, Math.max(0, (currentTimeMs.value / durationMs.value) * 100))
})

const hasRunningJob = computed(() =>
  jobs.value.some(
    j =>
      j.state === 'queued' ||
      j.state === 'provisioning_gpu' ||
      j.state === 'parsing' ||
      j.state === 'chunking' ||
      j.state === 'narrating' ||
      j.state === 'synthesizing' ||
      j.state === 'packaging'
  )
)

function formatMs(ms: number): string {
  const totalSec = Math.max(0, Math.floor(ms / 1000))
  const mins = Math.floor(totalSec / 60)
  const secs = totalSec % 60
  return `${mins}:${String(secs).padStart(2, '0')}`
}

function formatBytes(bytes: number): string {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function stateBadgeVariant(state: string): 'success' | 'warning' | 'error' | 'primary' | 'neutral' {
  if (state === 'completed') return 'success'
  if (state === 'failed') return 'error'
  if (state === 'queued' || state === 'provisioning_gpu') return 'warning'
  if (
    state === 'parsing' ||
    state === 'chunking' ||
    state === 'narrating' ||
    state === 'synthesizing' ||
    state === 'packaging'
  ) {
    return 'primary'
  }
  return 'neutral'
}

function formatStateLabel(state: string): string {
  return state.replace(/_/g, ' ').replace(/\b\w/g, m => m.toUpperCase())
}

// ---------------------------------------------------------------------------
// Public Sample Audio Player Controls
// ---------------------------------------------------------------------------
function toggleSamplePlay() {
  const el = audioRef.value
  if (!el) return
  if (el.paused) {
    el.playbackRate = playbackRate.value
    el.play().catch(err => console.warn('[Code2Audio] Playback blocked:', err))
  } else {
    el.pause()
  }
}

function seekToChunk(chunk: SampleChunk) {
  const el = audioRef.value
  if (!el) return
  el.currentTime = chunk.start_ms / 1000
  currentTimeMs.value = chunk.start_ms
  if (el.paused) {
    el.playbackRate = playbackRate.value
    el.play().catch(() => {})
  }
}

function onScrub(event: Event) {
  const input = event.target as HTMLInputElement
  const targetMs = Number(input.value)
  currentTimeMs.value = targetMs
  if (audioRef.value) {
    audioRef.value.currentTime = targetMs / 1000
  }
}

function setSpeed(rate: number) {
  playbackRate.value = rate
  if (audioRef.value) {
    audioRef.value.playbackRate = rate
  }
}

function onAudioTimeUpdate() {
  if (!audioRef.value) return
  currentTimeMs.value = Math.round(audioRef.value.currentTime * 1000)
}

function onAudioLoadedMetadata() {
  if (!audioRef.value || !Number.isFinite(audioRef.value.duration)) return
  durationMs.value = Math.round(audioRef.value.duration * 1000)
}

function onSampleAudioError() {
  // Fall back seamlessly to static host-app sample if API is offline or waking
  if (sampleAudioSrc.value !== '/audio/code2audio-sample.wav') {
    sampleAudioSrc.value = '/audio/code2audio-sample.wav'
  }
}

// ---------------------------------------------------------------------------
// Control Plane API Calls
// ---------------------------------------------------------------------------
function authHeaders(): Record<string, string> {
  return studioToken.value ? { Authorization: `Bearer ${studioToken.value}` } : {}
}

async function fetchHealth() {
  try {
    const res = await fetch(`${apiBase.value}/health`, { cache: 'no-store' })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const data = (await res.json()) as HealthResponse
    healthInfo.value = data
    apiStatus.value = data.status === 'ok' ? 'online' : 'offline'
    activeJobsCount.value = data.active_jobs ?? 0
    maxActiveJobs.value = data.max_active_jobs ?? 2
  } catch {
    apiStatus.value = 'offline'
  }
}

async function fetchSample() {
  try {
    const res = await fetch(`${apiBase.value}/sample`)
    if (!res.ok) return
    const data = (await res.json()) as SampleExcerpt
    if (Array.isArray(data.chunks) && data.chunks.length > 0) {
      sample.value = data
      durationMs.value = data.total_duration_ms || FALLBACK_SAMPLE.total_duration_ms
      if (data.audio_url) {
        sampleAudioSrc.value = data.audio_url
      }
    }
  } catch {
    // Keep built-in fallback excerpt and local static audio
  }
}

async function verifySavedToken() {
  if (!studioToken.value) return
  try {
    const res = await fetch(`${apiBase.value}/auth/status`, {
      headers: authHeaders(),
    })
    if (!res.ok) return
    const data = (await res.json()) as { authenticated: boolean; expires_at?: string | null }
    if (!data.authenticated) {
      lockStudio()
    } else if (data.expires_at) {
      studioExpiresAt.value = data.expires_at
    }
  } catch {
    // Keep token until API responds
  }
}

async function unlockStudio() {
  if (!passphraseInput.value.trim() || isUnlocking.value) return
  authError.value = ''
  isUnlocking.value = true
  try {
    const res = await fetch(`${apiBase.value}/auth/unlock`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ passphrase: passphraseInput.value }),
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) {
      authError.value = data.detail || `Unlock failed (HTTP ${res.status})`
      return
    }
    studioToken.value = data.token
    studioExpiresAt.value = data.expires_at || ''
    passphraseInput.value = ''
    try {
      sessionStorage.setItem(TOKEN_STORAGE_KEY, data.token)
    } catch {}
    await fetchJobs()
  } catch {
    authError.value = 'Could not reach the Code2Audio API. Check that the control plane is online.'
  } finally {
    isUnlocking.value = false
  }
}

function lockStudio() {
  studioToken.value = ''
  studioExpiresAt.value = ''
  downloadUrls.value = {}
  try {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY)
  } catch {}
  fetchJobs()
}

function focusPassphrase() {
  activeTab.value = 'studio'
  passphraseRef.value?.focus()
}

// ---------------------------------------------------------------------------
// File Selection & Enqueue Flow (Direct Signed Upload -> Cloud Run GPU Job)
// ---------------------------------------------------------------------------
function assignPdfFile(file: File | null) {
  submitError.value = ''
  submitSuccess.value = ''
  if (!file) {
    selectedFile.value = null
    return
  }
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    submitError.value = 'Please select a valid .pdf file.'
    return
  }
  if (file.size > 250 * 1024 * 1024) {
    submitError.value = 'PDF exceeds the 250 MB upload limit.'
    return
  }
  selectedFile.value = file
}

function onFileInputChange(event: Event) {
  const input = event.target as HTMLInputElement
  assignPdfFile(input.files?.[0] ?? null)
}

function onDropPdf(event: DragEvent) {
  isDragging.value = false
  assignPdfFile(event.dataTransfer?.files?.[0] ?? null)
}

async function submitGpuJob() {
  if (!isUnlocked.value) {
    focusPassphrase()
    return
  }
  if (!selectedFile.value || isSubmitting.value) return

  submitError.value = ''
  submitSuccess.value = ''
  isSubmitting.value = true

  try {
    const file = selectedFile.value

    // 1. Mint direct-to-GCS V4 Signed PUT URL (or local upload URL in dev)
    submitPhase.value = 'Requesting signed Cloud Storage upload URL...'
    const urlRes = await fetch(`${apiBase.value}/jobs/upload-url`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(),
      },
      body: JSON.stringify({
        filename: file.name,
        content_type: 'application/pdf',
        file_size_bytes: file.size,
      }),
    })
    const urlData = await urlRes.json().catch(() => ({}))
    if (urlRes.status === 401) {
      lockStudio()
      throw new Error('Session expired. Please re-enter the studio passphrase.')
    }
    if (!urlRes.ok) {
      throw new Error(urlData.detail || `Could not mint upload URL (HTTP ${urlRes.status})`)
    }

    // 2. Upload PDF bytes directly to GCS (or local endpoint)
    submitPhase.value = `Uploading ${file.name} (${formatBytes(file.size)}) directly to storage...`
    const isLocalEndpoint = String(urlData.upload_url).includes('/upload-local')
    const putHeaders: Record<string, string> = {
      ...(urlData.required_headers || { 'Content-Type': 'application/pdf' }),
      ...(isLocalEndpoint ? authHeaders() : {}),
    }
    const putRes = await fetch(urlData.upload_url, {
      method: 'PUT',
      headers: putHeaders,
      body: file,
    })
    if (!putRes.ok) {
      throw new Error(`PDF upload failed (HTTP ${putRes.status}). Check GCS bucket CORS config.`)
    }

    // 3. Enqueue & provision Cloud Run NVIDIA L4 GPU Job
    submitPhase.value = 'Provisioning Cloud Run NVIDIA L4 GPU Job...'
    const jobRes = await fetch(`${apiBase.value}/jobs`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(),
      },
      body: JSON.stringify({
        job_id: urlData.job_id,
        filename: file.name,
        file_size_bytes: file.size,
        options: {
          mode: jobMode.value,
          gemini_model: geminiModel.value,
          voice: proseVoice.value,
          code_voice: codeVoice.value,
          signpost_mode: signpostMode.value,
          extract_figures: extractFigures.value,
          do_ocr: doOcr.value,
          title: customTitle.value.trim() || null,
          author: customAuthor.value.trim() || null,
        },
      }),
    })
    const jobData = await jobRes.json().catch(() => ({}))
    if (!jobRes.ok) {
      throw new Error(jobData.detail || `Job enqueue failed (HTTP ${jobRes.status})`)
    }

    submitSuccess.value = `Job ${jobData.job_id} queued on ${jobData.gpu_accelerator}! Tracking live stage progress below.`
    selectedFile.value = null
    await fetchJobs()
    scheduleNextPoll()
  } catch (err) {
    submitError.value = err instanceof Error ? err.message : 'Failed to enqueue audiobook job.'
  } finally {
    isSubmitting.value = false
    submitPhase.value = ''
  }
}

async function fetchJobs() {
  try {
    const res = await fetch(`${apiBase.value}/jobs?limit=12`, {
      headers: authHeaders(),
      cache: 'no-store',
    })
    if (!res.ok) return
    const data = await res.json()
    jobs.value = Array.isArray(data.jobs) ? data.jobs : []
    activeJobsCount.value = data.active_jobs ?? 0
    maxActiveJobs.value = data.max_active_jobs ?? 2
    apiStatus.value = 'online'
  } catch {
    // Keep existing list
  }
}

async function fetchDownloadUrl(job: JobRecord) {
  if (!isUnlocked.value) return
  downloadingJobId.value = job.job_id
  try {
    const res = await fetch(`${apiBase.value}/jobs/${job.job_id}/download`, {
      headers: authHeaders(),
    })
    const data = await res.json().catch(() => ({}))
    if (res.status === 401) {
      lockStudio()
      return
    }
    if (!res.ok) {
      submitError.value = data.detail || 'Could not generate download link.'
      return
    }
    downloadUrls.value = {
      ...downloadUrls.value,
      [job.job_id]: data.download_url,
    }
  } finally {
    downloadingJobId.value = ''
  }
}

function scheduleNextPoll() {
  if (pollTimer) {
    clearTimeout(pollTimer)
    pollTimer = null
  }
  if (isUnmounted) return
  const delay = hasRunningJob.value ? 2500 : 10000
  pollTimer = setTimeout(async () => {
    await fetchJobs()
    scheduleNextPoll()
  }, delay)
}

onMounted(async () => {
  try {
    const saved = sessionStorage.getItem(TOKEN_STORAGE_KEY)
    if (saved) studioToken.value = saved
  } catch {}

  await Promise.all([fetchHealth(), fetchSample()])
  await verifySavedToken()
  await fetchJobs()
  scheduleNextPoll()
})

onBeforeUnmount(() => {
  isUnmounted = true
  if (pollTimer) clearTimeout(pollTimer)
})
</script>

<template>
  <div class="code2audio-page">
    <!-- Header -->
    <header class="page-header">
      <div class="breadcrumb-row">
        <NuxtLink to="/projects" class="back-link">&larr; Projects</NuxtLink>
        <span class="eyebrow">// AI &amp; CLOUD SYSTEMS · SCALE-TO-ZERO L4 GPU</span>
      </div>

      <div class="title-row">
        <div>
          <h1>Code2Audio</h1>
          <p class="lead">
            Converts technical software engineering PDFs into chaptered <code>.m4b</code> audiobooks.
            Instead of reading raw syntax aloud, <strong>Gemini 2.5</strong> narrates code blocks, tables, and
            diagrams while <strong>Kokoro-82M</strong> synthesizes dual-voice speech on a scale-to-zero
            <strong>Cloud Run NVIDIA L4 GPU Job</strong>.
          </p>
        </div>

        <ClientOnly>
          <div class="status-pills">
            <base-badge
              :variant="apiStatus === 'online' ? 'success' : apiStatus === 'connecting' ? 'warning' : 'error'"
              size="sm"
              dot="true"
              :pulse="apiStatus === 'online' ? 'true' : 'false'"
              :label="apiStatus === 'online' ? 'Control Plane Online' : apiStatus === 'connecting' ? 'Waking Control Plane...' : 'API Offline (Demo Ready)'"
            ></base-badge>

            <base-badge
              :variant="healthInfo?.gpu_job_configured ? 'primary' : 'neutral'"
              size="sm"
              :label="healthInfo?.gpu_job_configured ? 'NVIDIA L4 Cloud Run Job' : healthInfo?.dispatcher === 'gpu-disabled' ? 'CPU Demo Mode (GPU Off)' : 'Local Dev Simulator'"
            ></base-badge>

            <base-badge
              :variant="isUnlocked ? 'success' : 'warning'"
              size="sm"
              :label="isUnlocked ? 'Studio Unlocked' : 'Studio Locked (Visitor View)'"
            ></base-badge>
          </div>
        </ClientOnly>
      </div>

      <!-- Mode Switcher -->
      <div class="mode-switcher" role="tablist" aria-label="Code2Audio views">
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'sample'"
          :class="['mode-tab', { active: activeTab === 'sample' }]"
          @click="activeTab = 'sample'"
        >
          <span class="tab-index">01</span>
          <span>Public Pre-Converted Excerpt</span>
          <span class="tab-pill">Open Demo</span>
        </button>

        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'studio'"
          :class="['mode-tab', { active: activeTab === 'studio' }]"
          @click="activeTab = 'studio'"
        >
          <span class="tab-index">02</span>
          <span>Live Cloud GPU Studio</span>
          <span :class="['tab-pill', isUnlocked ? 'unlocked' : 'locked']">
            {{ isUnlocked ? 'Unlocked' : 'Owner Gate' }}
          </span>
        </button>
      </div>
    </header>

    <!-- =================================================================== -->
    <!-- TAB 1: PUBLIC INTERACTIVE EXCERPT (NO PASSWORD NEEDED)               -->
    <!-- =================================================================== -->
    <section v-show="activeTab === 'sample'" class="sample-section">
      <!-- Synced Dual-Voice Audio Player -->
      <div class="player-card">
        <div class="player-top">
          <div>
            <span class="mini-eyebrow">// DUAL-VOICE + CHIME AUDIO SAMPLE</span>
            <h2>{{ sample.chapter }}</h2>
            <p class="player-sub">
              Hit play to hear prose normalized for speech alongside <strong>Gemini 2.5 Flash</strong> code
              &amp; table explanations wrapped in Code2Audio's <code>code_start.wav</code> / <code>code_end.wav</code> chimes.
              Click any chunk below to jump directly to its timestamp.
            </p>
          </div>

          <div class="voice-legend">
            <span class="legend-chip prose-chip">
              <span class="chip-dot"></span>
              {{ sample.voices.prose }} · Author Prose
            </span>
            <span class="legend-chip code-chip">
              <span class="chip-dot"></span>
              {{ sample.voices.code }} · Gemini Code/Table + Chimes
            </span>
          </div>
        </div>

        <audio
          ref="audioRef"
          :src="sampleAudioSrc"
          preload="metadata"
          @play="isPlaying = true"
          @pause="isPlaying = false"
          @ended="isPlaying = false"
          @timeupdate="onAudioTimeUpdate"
          @loadedmetadata="onAudioLoadedMetadata"
          @error="onSampleAudioError"
        />

        <div class="player-controls">
          <button
            type="button"
            class="play-btn"
            :aria-label="isPlaying ? 'Pause excerpt audio' : 'Play excerpt audio'"
            @click="toggleSamplePlay"
          >
            <span v-if="!isPlaying">&#9654; Play Excerpt</span>
            <span v-else>&#10074;&#10074; Pause</span>
          </button>

          <div class="scrubber-wrap">
            <div class="timeline-segments" aria-hidden="true">
              <div
                v-for="chunk in sample.chunks"
                :key="chunk.chunk_id"
                :class="['timeline-seg', `seg-${chunk.kind}`, { active: activeSampleChunk?.chunk_id === chunk.chunk_id }]"
                :style="{
                  left: `${(chunk.start_ms / Math.max(durationMs, 1)) * 100}%`,
                  width: `${((chunk.end_ms - chunk.start_ms) / Math.max(durationMs, 1)) * 100}%`,
                }"
              />
            </div>
            <input
              type="range"
              class="scrubber-input"
              min="0"
              :max="durationMs"
              :value="currentTimeMs"
              aria-label="Seek audiobook excerpt"
              @input="onScrub"
            />
            <div class="time-row">
              <span>{{ formatMs(currentTimeMs) }}</span>
              <span v-if="activeSampleChunk" class="now-speaking">
                Now playing: <strong>{{ activeSampleChunk.chunk_id }}</strong>
                ({{ activeSampleChunk.voice }}{{ activeSampleChunk.chimes ? ' + chimes' : '' }})
              </span>
              <span>{{ formatMs(durationMs) }}</span>
            </div>
          </div>

          <div class="speed-group" role="group" aria-label="Playback speed">
            <button
              v-for="rate in [1, 1.25, 1.5]"
              :key="rate"
              type="button"
              :class="['speed-btn', { active: playbackRate === rate }]"
              @click="setSpeed(rate)"
            >
              {{ rate }}x
            </button>
          </div>
        </div>
      </div>

      <!-- Synced Chunk-by-Chunk Side-by-Side Diff -->
      <div class="chunks-list">
        <article
          v-for="chunk in sample.chunks"
          :key="chunk.chunk_id"
          :class="[
            'chunk-card',
            `kind-${chunk.kind}`,
            { active: activeSampleChunk?.chunk_id === chunk.chunk_id },
          ]"
          @click="seekToChunk(chunk)"
        >
          <div class="chunk-head">
            <div class="chunk-meta-left">
              <span class="chunk-id">{{ chunk.chunk_id }}</span>
              <span :class="['kind-tag', `tag-${chunk.kind}`]">{{ chunk.kind.toUpperCase() }}</span>
              <span class="source-label">{{ chunk.source_label }}</span>
            </div>
            <div class="chunk-meta-right">
              <span class="hash-pill" title="SHA-256 content_hash for resumable caching">
                sha256:{{ chunk.content_hash }}
              </span>
              <span class="voice-pill">{{ chunk.voice }}</span>
              <span v-if="chunk.chimes" class="chime-pill">chimes</span>
              <span class="ts-pill">{{ formatMs(chunk.start_ms) }} – {{ formatMs(chunk.end_ms) }}</span>
            </div>
          </div>

          <div class="chunk-diff">
            <div class="diff-col">
              <span class="col-label">Source PDF / Markdown</span>
              <pre v-if="chunk.kind === 'code' || chunk.kind === 'table'" class="raw-code">{{ chunk.raw_text }}</pre>
              <p v-else class="raw-prose">{{ chunk.raw_text }}</p>
            </div>

            <div class="diff-col spoken-col">
              <span class="col-label">
                {{ chunk.kind === 'code' || chunk.kind === 'table' ? 'Gemini 2.5 Spoken Narration' : 'Normalized TTS Input' }}
              </span>
              <p class="spoken-text">“{{ chunk.spoken_text }}”</p>
            </div>
          </div>
        </article>
      </div>
    </section>

    <!-- =================================================================== -->
    <!-- TAB 2: LIVE CLOUD GPU STUDIO (VISIBLE TO ALL, ENQUEUE LOCKED)        -->
    <!-- =================================================================== -->
    <section v-show="activeTab === 'studio'" class="studio-section">
      <!-- Owner Passphrase Gate Bar -->
      <div :class="['auth-bar', { unlocked: isUnlocked }]">
        <div class="auth-info">
          <span class="mini-eyebrow">
            {{ isUnlocked ? '// STUDIO UNLOCKED · OWNER SESSION ACTIVE' : '// OWNER PASSPHRASE GATE' }}
          </span>
          <p v-if="!isUnlocked">
            Everyone can inspect the Live Studio controls, GPU configuration, and sanitized queue telemetry.
            Enter the owner passphrase to upload a PDF, provision a scale-to-zero <strong>Cloud Run NVIDIA L4 GPU Job</strong>,
            and download the finished <code>.m4b</code> audiobook.
          </p>
          <p v-else>
            Authenticated with a short-lived HMAC-SHA256 studio token. Direct GCS signed uploads, L4 GPU job
            dispatch, and audiobook downloads are enabled.
            <span v-if="studioExpiresAt" class="expiry-note">
              (Expires {{ new Date(studioExpiresAt).toLocaleTimeString() }})
            </span>
          </p>
        </div>

        <form v-if="!isUnlocked" class="unlock-form" @submit.prevent="unlockStudio">
          <input
            ref="passphraseRef"
            v-model="passphraseInput"
            type="password"
            autocomplete="current-password"
            placeholder="Enter studio passphrase..."
            class="passphrase-input"
            aria-label="Studio owner passphrase"
          />
          <button type="submit" class="action-btn primary" :disabled="isUnlocking || !passphraseInput.trim()">
            {{ isUnlocking ? 'Verifying...' : 'Unlock Studio' }}
          </button>
        </form>

        <div v-else class="unlocked-actions">
          <button type="button" class="action-btn ghost" @click="lockStudio">Lock Studio</button>
        </div>
      </div>

      <p v-if="authError" class="inline-alert error" role="alert">{{ authError }}</p>

      <!-- Two-Column Studio Grid -->
      <div class="studio-grid">
        <!-- Left Column: PDF Uploader & Pipeline Configurator -->
        <div class="studio-panel">
          <div class="panel-heading">
            <div>
              <span class="mini-eyebrow">// JOB COMPOSER</span>
              <h3>Upload Technical PDF &amp; Configure Pipeline</h3>
            </div>
            <span class="quota-pill">
              Active GPU Jobs: {{ activeJobsCount }} / {{ maxActiveJobs }}
            </span>
          </div>

          <!-- PDF Dropzone -->
          <label
            :class="['dropzone', { dragging: isDragging, 'has-file': !!selectedFile, locked: !isUnlocked }]"
            @dragover.prevent="isDragging = true"
            @dragleave.prevent="isDragging = false"
            @drop.prevent="onDropPdf"
          >
            <input
              type="file"
              accept=".pdf,application/pdf"
              class="sr-only"
              @change="onFileInputChange"
            />
            <div v-if="selectedFile" class="file-picked">
              <span class="file-badge">PDF</span>
              <div>
                <strong>{{ selectedFile.name }}</strong>
                <span class="file-size">{{ formatBytes(selectedFile.size) }} · Direct-to-GCS V4 Signed Upload</span>
              </div>
            </div>
            <div v-else class="drop-prompt">
              <span class="drop-icon">&#8679;</span>
              <strong>Drop a technical PDF here, or click to browse</strong>
              <span>Supports books up to 250 MB (bypasses Cloud Run's 32 MB HTTP limit via GCS Signed URLs)</span>
            </div>
          </label>

          <!-- Mode Selector -->
          <div class="field-group">
            <span class="field-label">Conversion Scope</span>
            <div class="segmented">
              <button
                type="button"
                :class="['seg-btn', { active: jobMode === 'preview' }]"
                @click="jobMode = 'preview'"
              >
                <strong>Fast Preview</strong>
                <span>Ch. 1 · up to 5 code blocks (~1–2 min)</span>
              </button>
              <button
                type="button"
                :class="['seg-btn', { active: jobMode === 'full' }]"
                @click="jobMode = 'full'"
              >
                <strong>Full Audiobook (.m4b)</strong>
                <span>All chapters · resumable checkpoints</span>
              </button>
            </div>
          </div>

          <!-- Model & Voice Selects -->
          <div class="options-grid">
            <label class="field-group">
              <span class="field-label">Gemini Narration Model</span>
              <select v-model="geminiModel" class="select-input">
                <option v-for="m in GEMINI_MODELS" :key="m.value" :value="m.value">
                  {{ m.label }}
                </option>
              </select>
            </label>

            <label class="field-group">
              <span class="field-label">Code &amp; Table Signposting</span>
              <select v-model="signpostMode" class="select-input">
                <option v-for="s in SIGNPOST_MODES" :key="s.value" :value="s.value">
                  {{ s.label }}
                </option>
              </select>
            </label>

            <label class="field-group">
              <span class="field-label">Primary Prose Voice (Kokoro-82M)</span>
              <select v-model="proseVoice" class="select-input">
                <option v-for="v in PROSE_VOICES" :key="v.value" :value="v.value">
                  {{ v.label }}
                </option>
              </select>
            </label>

            <label class="field-group">
              <span class="field-label">Code / Table Explanation Voice</span>
              <select v-model="codeVoice" class="select-input">
                <option v-for="v in CODE_VOICES" :key="v.value" :value="v.value">
                  {{ v.label }}
                </option>
              </select>
            </label>
          </div>

          <!-- Optional Metadata & Toggles -->
          <div class="options-grid">
            <label class="field-group">
              <span class="field-label">Book Title Override (Optional)</span>
              <input
                v-model="customTitle"
                type="text"
                placeholder="Auto-detected from PDF"
                class="text-input"
              />
            </label>
            <label class="field-group">
              <span class="field-label">Author Metadata (Optional)</span>
              <input
                v-model="customAuthor"
                type="text"
                placeholder="Unknown Author"
                class="text-input"
              />
            </label>
          </div>

          <div class="toggle-row">
            <label class="checkbox-label">
              <input v-model="extractFigures" type="checkbox" />
              <span>Extract diagrams &amp; narrate via Gemini Vision</span>
            </label>
            <label class="checkbox-label">
              <input v-model="doOcr" type="checkbox" />
              <span>Enable Docling OCR (for scanned PDFs)</span>
            </label>
          </div>

          <p v-if="submitError" class="inline-alert error" role="alert">{{ submitError }}</p>
          <p v-if="submitSuccess" class="inline-alert success" role="status">{{ submitSuccess }}</p>

          <!-- Submit CTA -->
          <div class="submit-footer">
            <button
              v-if="isUnlocked"
              type="button"
              class="action-btn primary full-width"
              :disabled="!selectedFile || isSubmitting"
              @click="submitGpuJob"
            >
              <span v-if="isSubmitting">{{ submitPhase || 'Provisioning GPU...' }}</span>
              <span v-else>Upload PDF &amp; Provision L4 GPU Job</span>
            </button>

            <button
              v-else
              type="button"
              class="action-btn locked-cta full-width"
              @click="focusPassphrase"
            >
              &#128274; Unlock Studio with Owner Passphrase to Provision L4 GPU Job
            </button>
          </div>
        </div>

        <!-- Right Column: Live Job Queue & 5-Stage Telemetry -->
        <div class="studio-panel">
          <div class="panel-heading">
            <div>
              <span class="mini-eyebrow">// LIVE PIPELINE QUEUE</span>
              <h3>Cloud Run GPU Executions</h3>
            </div>
            <button type="button" class="action-btn ghost small" @click="fetchJobs">
              Refresh
            </button>
          </div>

          <div v-if="jobs.length === 0" class="empty-queue">
            <p class="empty-code">// NO GPU JOBS QUEUED YET</p>
            <p>
              When a PDF is submitted, the CPU control plane mints a GCS Signed Upload URL, writes
              <code>status.json</code>, and calls the Cloud Run Jobs API v2 to boot an NVIDIA L4 GPU
              container that scales back to <code>$0</code> the second the <code>.m4b</code> finishes.
            </p>
          </div>

          <div v-else class="job-list">
            <article v-for="job in jobs" :key="job.job_id" class="job-card">
              <div class="job-card-top">
                <div class="job-title-wrap">
                  <h4>{{ job.filename || job.book_label || job.job_id }}</h4>
                  <div class="job-tags">
                    <span class="meta-chip">{{ job.job_id }}</span>
                    <span class="meta-chip accent">{{ job.gpu_accelerator }}</span>
                    <span class="meta-chip">{{ job.options?.gemini_model || job.gemini_model || 'gemini-2.5-flash' }}</span>
                    <span class="meta-chip">{{ job.options?.mode || job.mode || 'preview' }}</span>
                  </div>
                </div>
                <ClientOnly>
                  <base-badge
                    :variant="stateBadgeVariant(job.state)"
                    size="sm"
                    dot="true"
                    :pulse="job.state !== 'completed' && job.state !== 'failed' ? 'true' : 'false'"
                    :label="formatStateLabel(job.state)"
                  ></base-badge>
                </ClientOnly>
              </div>

              <div class="progress-wrap">
                <ClientOnly>
                  <base-progress
                    :value="job.progress_percent"
                    :max="100"
                    :label="job.current_detail"
                    :show-value="true"
                  ></base-progress>
                </ClientOnly>
              </div>

              <!-- 5-Stage Pipeline Stepper (full detail when authenticated) -->
              <div v-if="job.stages" class="stage-stepper">
                <div
                  v-for="stage in STAGE_META"
                  :key="stage.key"
                  :class="['stage-pill', `st-${job.stages[stage.key]?.status || 'pending'}`]"
                  :title="job.stages[stage.key]?.detail || stage.desc"
                >
                  <span class="st-num">{{ stage.num }}</span>
                  <span class="st-name">{{ stage.label }}</span>
                </div>
              </div>

              <p v-if="job.error" class="job-error">{{ job.error }}</p>

              <!-- Completed Audiobook Actions (Owner Only) -->
              <div v-if="job.state === 'completed'" class="job-complete-bar">
                <div class="complete-meta">
                  <span v-if="job.total_duration_ms">Duration: <strong>{{ formatMs(job.total_duration_ms) }}</strong></span>
                  <span v-if="job.output_size_bytes">Size: <strong>{{ formatBytes(job.output_size_bytes) }}</strong></span>
                  <span v-if="job.chapters?.length || job.chapter_count">
                    Chapters: <strong>{{ job.chapters?.length || job.chapter_count }}</strong>
                  </span>
                </div>

                <div v-if="isUnlocked" class="download-actions">
                  <button
                    v-if="!downloadUrls[job.job_id]"
                    type="button"
                    class="action-btn primary small"
                    :disabled="downloadingJobId === job.job_id"
                    @click="fetchDownloadUrl(job)"
                  >
                    {{ downloadingJobId === job.job_id ? 'Signing URL...' : 'Get Audiobook Link' }}
                  </button>

                  <template v-else>
                    <a
                      :href="downloadUrls[job.job_id]"
                      :download="job.output_filename || 'audiobook.m4b'"
                      class="action-btn primary small"
                    >
                      Download {{ job.output_filename || '.m4b' }}
                    </a>
                    <audio
                      controls
                      :src="downloadUrls[job.job_id]"
                      class="inline-job-audio"
                    />
                  </template>
                </div>

                <span v-else class="locked-download-note">
                  &#128274; Unlock studio to download completed audiobook
                </span>
              </div>
            </article>
          </div>
        </div>
      </div>
    </section>

    <!-- =================================================================== -->
    <!-- ARCHITECTURAL NOTES (PEDAGOGY OVER PRODUCTION)                       -->
    <!-- =================================================================== -->
    <section class="architecture-section">
      <div class="arch-header">
        <span class="mini-eyebrow">// SYSTEMS ARCHITECTURE</span>
        <h2>Why This Pipeline Is Split Into Two Cloud Run Primitives</h2>
      </div>

      <div class="arch-grid">
        <article class="arch-card">
          <span class="arch-num">01</span>
          <h3>CPU Control Plane vs. L4 GPU Job</h3>
          <p>
            Public traffic and the home page's live <code>/health</code> mesh strip only hit a tiny
            512 MiB CPU FastAPI container. The 24 GB VRAM NVIDIA L4 GPU container only exists during
            an authenticated Cloud Run Job execution and bills zero idle seconds afterward.
          </p>
        </article>

        <article class="arch-card">
          <span class="arch-num">02</span>
          <h3>Direct-to-GCS V4 Signed Uploads</h3>
          <p>
            Cloud Run caps HTTP/1.1 request bodies at 32 MB, while technical textbooks routinely hit
            100+ MB. Minting a short-lived V4 Signed PUT URL via IAM SignBlob lets the browser stream
            PDFs directly to Cloud Storage without touching API memory.
          </p>
        </article>

        <article class="arch-card">
          <span class="arch-num">03</span>
          <h3>Resumable Checkpoints &amp; Gemini API</h3>
          <p>
            Routing code, table, and diagram narration to <strong>Gemini 2.5</strong> removes 9+ GB of
            local LLM weights from the GPU image. Every stage persists atomic checkpoints keyed by
            SHA-256 <code>content_hash</code>—plus a <code>SIGTERM</code> flush handler—so preempted
            jobs resume cleanly.
          </p>
        </article>
      </div>
    </section>
  </div>
</template>

<style scoped>
.code2audio-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  width: 100%;
}

.page-header {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--border-subtle);
}

.breadcrumb-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  flex-wrap: wrap;
}

.back-link {
  font-family: var(--font-mono);
  font-size: 0.82rem;
  color: var(--text-muted);
}

.back-link:hover {
  color: var(--brand-primary);
}

.eyebrow,
.mini-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
}

.title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
  flex-wrap: wrap;
}

.title-row h1 {
  font-size: clamp(2rem, 4vw, 2.85rem);
  margin: 0 0 var(--space-2) 0;
}

.lead {
  max-width: 72ch;
  color: var(--text-muted);
  margin: 0;
  font-size: 0.98rem;
  line-height: 1.65;
}

.lead strong {
  color: var(--text-main);
}

.lead code,
.player-sub code,
.auth-info code,
.arch-card code,
.empty-queue code {
  font-size: 0.86em;
  color: var(--brand-primary);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  padding: 0.08rem 0.35rem;
  border-radius: 4px;
}

.status-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

/* Mode Switcher */
.mode-switcher {
  display: inline-flex;
  gap: 0.5rem;
  padding: 0.35rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  width: fit-content;
  flex-wrap: wrap;
}

.mode-tab {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  padding: 0.6rem 1rem;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  font-family: var(--font-sans);
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.mode-tab:hover {
  color: var(--text-main);
  background: var(--bg-tertiary);
}

.mode-tab.active {
  color: var(--text-main);
  background: var(--bg-elevated);
  border-color: var(--brand-primary-border);
  box-shadow: 0 0 0 1px var(--brand-primary-soft);
}

.tab-index {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--brand-secondary);
}

.tab-pill {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  padding: 0.12rem 0.45rem;
  border-radius: 999px;
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
  border: 1px solid var(--brand-primary-border);
}

.tab-pill.locked {
  background: var(--brand-secondary-soft);
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
}

.tab-pill.unlocked {
  background: rgba(52, 211, 153, 0.14);
  color: var(--status-success);
  border-color: rgba(52, 211, 153, 0.35);
}

/* Public Sample Player */
.sample-section,
.studio-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.player-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.player-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-4);
  flex-wrap: wrap;
}

.player-top h2 {
  margin: 0.25rem 0 0.35rem 0;
  font-size: 1.35rem;
}

.player-sub {
  margin: 0;
  color: var(--text-muted);
  font-size: 0.9rem;
  max-width: 66ch;
}

.voice-legend {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.legend-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  padding: 0.28rem 0.6rem;
  border-radius: var(--radius-sm);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  color: var(--text-muted);
}

.chip-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.prose-chip .chip-dot {
  background: var(--brand-primary);
}

.code-chip .chip-dot {
  background: var(--brand-secondary);
}

.player-controls {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-3);
  padding: 0.9rem 1rem;
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.play-btn {
  padding: 0.65rem 1.15rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--brand-primary-border);
  background: var(--brand-primary);
  color: var(--text-inverse);
  font-weight: 700;
  font-size: 0.86rem;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color var(--transition-fast);
}

.play-btn:hover {
  background: var(--brand-primary-hover);
}

.scrubber-wrap {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  min-width: 0;
}

.timeline-segments {
  position: relative;
  height: 6px;
  background: var(--bg-tertiary);
  border-radius: 999px;
  overflow: hidden;
}

.timeline-seg {
  position: absolute;
  top: 0;
  bottom: 0;
  opacity: 0.55;
  transition: opacity var(--transition-fast);
}

.timeline-seg.active {
  opacity: 1;
}

.seg-heading,
.seg-prose {
  background: var(--brand-primary);
}

.seg-code,
.seg-table,
.seg-figure {
  background: var(--brand-secondary);
}

.scrubber-input {
  width: 100%;
  accent-color: var(--brand-primary);
  cursor: pointer;
  margin: 0;
}

.time-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-subtle);
}

.now-speaking {
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.now-speaking strong {
  color: var(--brand-primary);
}

.speed-group {
  display: inline-flex;
  gap: 0.25rem;
}

.speed-btn {
  padding: 0.35rem 0.55rem;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
  background: var(--bg-secondary);
  color: var(--text-muted);
  cursor: pointer;
}

.speed-btn.active {
  color: var(--brand-primary);
  border-color: var(--brand-primary-border);
  background: var(--brand-primary-soft);
}

/* Chunks Diff Cards */
.chunks-list {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.chunk-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 1rem 1.15rem;
  cursor: pointer;
  transition: border-color var(--transition-fast), background-color var(--transition-fast), transform var(--transition-fast);
}

.chunk-card:hover {
  border-color: var(--border-strong);
  background: var(--bg-elevated);
}

.chunk-card.active {
  border-color: var(--brand-primary);
  box-shadow: 0 0 0 2px var(--brand-primary-soft);
}

.chunk-card.kind-code.active,
.chunk-card.kind-table.active {
  border-color: var(--brand-secondary);
  box-shadow: 0 0 0 2px var(--brand-secondary-soft);
}

.chunk-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.75rem;
  padding-bottom: 0.6rem;
  border-bottom: 1px solid var(--border-subtle);
}

.chunk-meta-left,
.chunk-meta-right {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-wrap: wrap;
}

.chunk-id {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 700;
  color: var(--text-main);
}

.kind-tag {
  font-family: var(--font-mono);
  font-size: 0.66rem;
  font-weight: 700;
  padding: 0.14rem 0.45rem;
  border-radius: 4px;
  letter-spacing: 0.05em;
}

.tag-heading,
.tag-prose {
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
  border: 1px solid var(--brand-primary-border);
}

.tag-code,
.tag-table,
.tag-figure {
  background: var(--brand-secondary-soft);
  color: var(--brand-secondary);
  border: 1px solid var(--brand-secondary-border);
}

.source-label {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.hash-pill,
.voice-pill,
.chime-pill,
.ts-pill {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  padding: 0.12rem 0.45rem;
  border-radius: 4px;
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  color: var(--text-subtle);
}

.voice-pill {
  color: var(--brand-primary);
}

.chime-pill {
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
}

.chunk-diff {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}

.diff-col {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  min-width: 0;
}

.col-label {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-subtle);
}

.raw-code {
  margin: 0;
  padding: 0.75rem;
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  font-size: 0.76rem;
  line-height: 1.5;
  color: var(--text-main);
  overflow-x: auto;
  white-space: pre-wrap;
  word-break: break-word;
}

.raw-prose {
  margin: 0;
  font-size: 0.88rem;
  color: var(--text-muted);
  line-height: 1.6;
}

.spoken-col {
  padding-left: var(--space-3);
  border-left: 2px solid var(--border-subtle);
}

.spoken-text {
  margin: 0;
  font-size: 0.92rem;
  color: var(--text-main);
  line-height: 1.65;
}

/* Studio Auth Bar */
.auth-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  flex-wrap: wrap;
  padding: 1.1rem 1.25rem;
  background: var(--bg-secondary);
  border: 1px solid var(--brand-secondary-border);
  border-radius: var(--radius-lg);
}

.auth-bar.unlocked {
  border-color: rgba(52, 211, 153, 0.4);
  background: rgba(52, 211, 153, 0.05);
}

.auth-info {
  flex: 1;
  min-width: 260px;
}

.auth-info p {
  margin: 0.3rem 0 0 0;
  font-size: 0.88rem;
  color: var(--text-muted);
  line-height: 1.55;
}

.expiry-note {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--status-success);
}

.unlock-form {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.passphrase-input,
.text-input,
.select-input {
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-main);
  padding: 0.62rem 0.85rem;
  font-family: var(--font-sans);
  font-size: 0.88rem;
  outline: none;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
}

.passphrase-input {
  min-width: 230px;
}

.passphrase-input:focus,
.text-input:focus,
.select-input:focus {
  border-color: var(--brand-primary);
  box-shadow: 0 0 0 3px var(--brand-primary-soft);
}

.action-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  padding: 0.65rem 1.15rem;
  border-radius: var(--radius-sm);
  font-weight: 700;
  font-size: 0.86rem;
  cursor: pointer;
  border: 1px solid transparent;
  transition: all var(--transition-fast);
  text-decoration: none;
}

.action-btn.small {
  padding: 0.42rem 0.85rem;
  font-size: 0.78rem;
}

.action-btn.full-width {
  width: 100%;
  padding: 0.8rem 1.2rem;
}

.action-btn.primary {
  background: var(--brand-primary);
  color: var(--text-inverse);
}

.action-btn.primary:hover:not(:disabled) {
  background: var(--brand-primary-hover);
}

.action-btn.ghost {
  background: transparent;
  color: var(--text-muted);
  border-color: var(--border-color);
}

.action-btn.ghost:hover {
  color: var(--text-main);
  border-color: var(--border-strong);
  background: var(--bg-tertiary);
}

.action-btn.locked-cta {
  background: var(--brand-secondary-soft);
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
}

.action-btn.locked-cta:hover {
  background: rgba(249, 115, 22, 0.2);
}

.action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.inline-alert {
  margin: 0;
  padding: 0.7rem 0.95rem;
  border-radius: var(--radius-sm);
  font-size: 0.85rem;
}

.inline-alert.error {
  background: rgba(248, 113, 113, 0.12);
  border: 1px solid rgba(248, 113, 113, 0.35);
  color: var(--status-error);
}

.inline-alert.success {
  background: rgba(52, 211, 153, 0.12);
  border: 1px solid rgba(52, 211, 153, 0.35);
  color: var(--status-success);
}

/* Studio Two-Column Grid */
.studio-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: var(--space-4);
  align-items: start;
}

.studio-panel {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
}

.panel-heading h3 {
  margin: 0.2rem 0 0 0;
  font-size: 1.15rem;
}

.quota-pill {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
  border: 1px solid var(--brand-primary-border);
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
  white-space: nowrap;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  border: 0;
}

.dropzone {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1.5rem 1.25rem;
  background: var(--code-bg);
  border: 1.5px dashed var(--border-strong);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
  text-align: center;
}

.dropzone:hover,
.dropzone.dragging {
  border-color: var(--brand-primary);
  background: var(--brand-primary-soft);
}

.dropzone.has-file {
  border-style: solid;
  border-color: var(--status-success);
  text-align: left;
  justify-content: flex-start;
}

.drop-prompt {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
}

.drop-icon {
  font-size: 1.4rem;
  color: var(--brand-primary);
}

.drop-prompt strong {
  font-size: 0.92rem;
  color: var(--text-main);
}

.drop-prompt span {
  font-size: 0.78rem;
  color: var(--text-subtle);
}

.file-picked {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.file-badge {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 700;
  padding: 0.45rem 0.6rem;
  border-radius: var(--radius-sm);
  background: rgba(52, 211, 153, 0.16);
  color: var(--status-success);
  border: 1px solid rgba(52, 211, 153, 0.35);
}

.file-picked div {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.file-size {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--text-muted);
}

.field-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.field-label {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-muted);
  letter-spacing: 0.03em;
}

.segmented {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.55rem;
}

.seg-btn {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.2rem;
  padding: 0.7rem 0.85rem;
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  cursor: pointer;
  text-align: left;
  transition: all var(--transition-fast);
}

.seg-btn strong {
  font-size: 0.86rem;
  color: var(--text-main);
}

.seg-btn span {
  font-size: 0.73rem;
  color: var(--text-subtle);
}

.seg-btn.active {
  border-color: var(--brand-primary);
  background: var(--brand-primary-soft);
}

.options-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}

.toggle-row {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  padding-top: 0.25rem;
}

.checkbox-label {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.84rem;
  color: var(--text-muted);
  cursor: pointer;
}

.checkbox-label input {
  accent-color: var(--brand-primary);
}

.submit-footer {
  padding-top: 0.35rem;
}

/* Queue & Job Cards */
.empty-queue {
  padding: 2rem 1.25rem;
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);
  background: var(--code-bg);
  text-align: center;
}

.empty-code {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--brand-secondary);
  margin-bottom: 0.5rem;
}

.empty-queue p:last-child {
  margin: 0;
  font-size: 0.86rem;
  color: var(--text-muted);
  line-height: 1.6;
}

.job-list {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.job-card {
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}

.job-card-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
}

.job-title-wrap h4 {
  margin: 0 0 0.35rem 0;
  font-size: 0.98rem;
  word-break: break-word;
}

.job-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.meta-chip {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--text-subtle);
  background: var(--bg-secondary);
  border: 1px solid var(--border-subtle);
  padding: 0.1rem 0.42rem;
  border-radius: 4px;
}

.meta-chip.accent {
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
}

.stage-stepper {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 0.35rem;
}

.stage-pill {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.1rem;
  padding: 0.35rem 0.25rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
  background: var(--bg-secondary);
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--text-subtle);
}

.stage-pill.st-running {
  border-color: var(--brand-primary);
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
}

.stage-pill.st-completed {
  border-color: rgba(52, 211, 153, 0.4);
  background: rgba(52, 211, 153, 0.12);
  color: var(--status-success);
}

.stage-pill.st-failed {
  border-color: rgba(248, 113, 113, 0.4);
  background: rgba(248, 113, 113, 0.12);
  color: var(--status-error);
}

.st-num {
  font-size: 0.6rem;
  opacity: 0.75;
}

.job-error {
  margin: 0;
  font-size: 0.8rem;
  color: var(--status-error);
}

.job-complete-bar {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  padding-top: 0.65rem;
  border-top: 1px solid var(--border-subtle);
}

.complete-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.9rem;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--text-muted);
}

.complete-meta strong {
  color: var(--text-main);
}

.download-actions {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  align-items: flex-start;
}

.inline-job-audio {
  width: 100%;
  height: 36px;
}

.locked-download-note {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--brand-secondary);
}

/* Architecture Cards */
.architecture-section {
  padding-top: var(--space-6);
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.arch-header h2 {
  margin: 0.25rem 0 0 0;
  font-size: 1.45rem;
}

.arch-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
}

.arch-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.arch-num {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 700;
  color: var(--brand-secondary);
}

.arch-card h3 {
  margin: 0;
  font-size: 1.05rem;
}

.arch-card p {
  margin: 0;
  font-size: 0.88rem;
  line-height: 1.6;
  color: var(--text-muted);
}

@media (max-width: 960px) {
  .studio-grid,
  .arch-grid,
  .chunk-diff {
    grid-template-columns: 1fr;
  }

  .spoken-col {
    padding-left: 0;
    padding-top: var(--space-3);
    border-left: none;
    border-top: 1px solid var(--border-subtle);
  }
}

@media (max-width: 680px) {
  .player-controls {
    grid-template-columns: 1fr;
  }

  .options-grid,
  .segmented {
    grid-template-columns: 1fr;
  }
}
</style>
