<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

useSeoMeta({
  title: 'ML Pipeline & Neural/Clustering Visualizer — Polyglot Lab',
  description:
    'Interactive 2D gradient descent, 2-layer MLP backpropagation, and K-Means clustering workbench powered by FastAPI, NumPy, and Scikit-Learn on Google Cloud Run.',
})

type Mode = 'linear' | 'logistic' | 'mlp' | 'kmeans'
const MODES: readonly Mode[] = ['linear', 'logistic', 'mlp', 'kmeans']

interface DataPoint {
  x: number
  y: number
  label?: 0 | 1
}

interface LinearHistoryFrame {
  epoch: number
  w: number
  b: number
  loss: number
}

interface LogisticHistoryFrame {
  epoch: number
  w1: number
  w2: number
  b: number
  loss: number
  accuracy: number
}

interface MlpHistoryFrame {
  epoch: number
  W1: number[][]
  b1: number[]
  W2: number[]
  b2: number
  loss: number
  accuracy: number
}

interface KMeansHistoryFrame {
  iteration: number
  epoch: number
  centroids: [number, number][]
  assignments: number[]
  inertia: number
  loss: number
}

type HistoryFrame = LinearHistoryFrame | LogisticHistoryFrame | MlpHistoryFrame | KMeansHistoryFrame

interface LinearSklearnRef {
  w: number
  b: number
  loss: number
}

interface LogisticSklearnRef {
  w1: number
  w2: number
  b: number
  loss?: number
  accuracy: number
}

interface MlpSklearnRef {
  accuracy: number
  loss: number
  W1?: number[][]
  b1?: number[]
  W2?: number[]
  b2?: number
}

interface KMeansSklearnRef {
  centroids: [number, number][]
  inertia: number
  loss?: number
}

interface TrainResponse {
  history: HistoryFrame[]
  sklearn_reference: LinearSklearnRef | LogisticSklearnRef | MlpSklearnRef | KMeansSklearnRef
  diverged?: boolean
  converged?: boolean
  epochs_completed?: number
  iterations_completed?: number
}

interface PresetMap {
  linear: Record<string, DataPoint[]>
  logistic: Record<string, DataPoint[]>
  mlp: Record<string, DataPoint[]>
  kmeans: Record<string, DataPoint[]>
}

const CLUSTER_COLORS: readonly { hex: string; rgb: [number, number, number] }[] = [
  { hex: '#56ccf2', rgb: [86, 204, 242] },
  { hex: '#f97316', rgb: [249, 115, 22] },
  { hex: '#34d399', rgb: [52, 211, 153] },
  { hex: '#a78bfa', rgb: [167, 139, 250] },
  { hex: '#fb7185', rgb: [251, 113, 133] },
  { hex: '#facc15', rgb: [250, 204, 21] },
  { hex: '#38bdf8', rgb: [56, 189, 248] },
  { hex: '#f472b6', rgb: [244, 114, 182] },
]

const PRESET_OPTIONS_BY_MODE: Record<Mode, { label: string; value: string }[]> = {
  linear: [
    { label: 'Noisy Linear Trend', value: 'linear_noisy' },
    { label: 'Clean Linear Signal', value: 'linear_clean' },
    { label: 'High-Leverage Outliers', value: 'linear_outliers' },
  ],
  logistic: [
    { label: 'Separable Gaussian Blobs', value: 'blobs' },
    { label: 'Diagonal Quadrant Clusters', value: 'diagonal' },
    { label: 'Overlapping Boundary', value: 'overlapping' },
    { label: 'XOR Quadrants (Non-Linear!)', value: 'xor' },
    { label: 'Concentric Circles (Non-Linear!)', value: 'circles' },
    { label: 'Interleaving Half-Moons (Non-Linear!)', value: 'moons' },
  ],
  mlp: [
    { label: 'XOR Quadrants (Classic Non-Linear)', value: 'xor' },
    { label: 'Concentric Circles (Closed Ring)', value: 'circles' },
    { label: 'Interleaving Half-Moons (S-Curve)', value: 'moons' },
    { label: 'Separable Gaussian Blobs', value: 'blobs' },
  ],
  kmeans: [
    { label: 'Three Isotropic Clusters', value: 'three_clusters' },
    { label: 'Anisotropic Sheared Ellipses', value: 'anisotropic' },
    { label: 'Multi-Cluster Satellites & Core', value: 'rings_blobs' },
  ],
}

const LR_PRESETS_BY_MODE: Record<'linear' | 'logistic' | 'mlp', { label: string; value: number }[]> = {
  linear: [
    { label: 'Slow (0.04)', value: 0.04 },
    { label: 'Optimal (0.25)', value: 0.25 },
    { label: 'Oscillating (0.94)', value: 0.94 },
    { label: 'Diverge! (1.18)', value: 1.18 },
  ],
  logistic: [
    { label: 'Slow (0.35)', value: 0.35 },
    { label: 'Optimal (1.60)', value: 1.6 },
    { label: 'Aggressive (8.0)', value: 8.0 },
    { label: 'Unstable! (32.0)', value: 32.0 },
  ],
  mlp: [
    { label: 'Gentle (0.35)', value: 0.35 },
    { label: 'Optimal (1.60)', value: 1.6 },
    { label: 'Fast (4.50)', value: 4.5 },
    { label: 'Overshoot! (22.0)', value: 22.0 },
  ],
}

const config = useRuntimeConfig()
const apiBase = computed(() => String(config.public.mlApiUrl || 'http://localhost:8082').replace(/\/+$/, ''))

const apiStatus = ref<'connecting' | 'online' | 'offline'>('connecting')
const seed = ref<number>(42)
const cachedPresets = ref<PresetMap | null>(null)

const mode = ref<Mode>('linear')
const selectedPreset = ref<string>('linear_noisy')
const activeClass = ref<0 | 1>(0)
const points = ref<DataPoint[]>([])
const hoverCoord = ref<{ x: number; y: number } | null>(null)

// Hyperparameters (driven by <base-slider> & <base-chip> & <base-toggle>)
const learningRate = ref<number>(0.25)
const epochs = ref<number>(80)
const hiddenUnits = ref<number>(8)
const kClusters = ref<number>(3)
const kmeansMaxIters = ref<number>(25)
const kmeansInit = ref<'kmeans++' | 'random'>('kmeans++')

const showSklearn = ref<boolean>(true)
const showResiduals = ref<boolean>(true)
const showHiddenPlanes = ref<boolean>(false)
const showCentroidTrails = ref<boolean>(true)

const isTraining = ref<boolean>(false)
const apiError = ref<string>('')
const trainResult = ref<TrainResponse | null>(null)
const currentFrameIndex = ref<number>(0)
const isPlaying = ref<boolean>(false)
const playbackSpeed = ref<1 | 2>(1)

const mainCanvasRef = ref<HTMLCanvasElement | null>(null)
const lossCanvasRef = ref<HTMLCanvasElement | null>(null)
let heatmapBuffer: HTMLCanvasElement | null = null
let resizeObserver: ResizeObserver | null = null
let rafId: number | null = null
let lastFrameTime = 0
let autoTrainTimer: ReturnType<typeof setTimeout> | null = null
let activeTrainToken = 0
let isScrubbingLoss = false

const modeTabsJson = JSON.stringify([
  'Linear Regression (MSE)',
  'Logistic Regression (2D BCE)',
  '2-Layer Neural Net (MLP)',
  'K-Means Clustering',
])

const activeModeIndex = computed(() => MODES.indexOf(mode.value))
const isClassification = computed(() => mode.value === 'logistic' || mode.value === 'mlp')

const presetOptionsJson = computed(() => JSON.stringify(PRESET_OPTIONS_BY_MODE[mode.value]))

const lrQuickPresets = computed(() =>
  mode.value === 'kmeans' ? [] : LR_PRESETS_BY_MODE[mode.value]
)

const lrRange = computed(() => {
  if (mode.value === 'linear') return { min: 0.01, max: 1.6, step: 0.01 }
  if (mode.value === 'mlp') return { min: 0.05, max: 25.0, step: 0.05 }
  return { min: 0.05, max: 40.0, step: 0.05 }
})

const epochRange = computed(() => {
  if (mode.value === 'mlp') return { min: 40, max: 800, step: 20 }
  return { min: 10, max: 500, step: 10 }
})

const validationMessage = computed<string>(() => {
  if (mode.value === 'kmeans') {
    if (points.value.length < kClusters.value) {
      return `Add at least K = ${kClusters.value} points on the feature plane to partition ${kClusters.value} clusters.`
    }
    return ''
  }
  if (points.value.length < 2) {
    return 'Add at least 2 points on the feature space canvas to run gradient descent.'
  }
  if (isClassification.value) {
    const hasZero = points.value.some(p => (p.label ?? 0) === 0)
    const hasOne = points.value.some(p => p.label === 1)
    if (!hasZero || !hasOne) {
      return 'Binary classification requires at least one Class 0 (Cyan) and one Class 1 (Orange) point.'
    }
  }
  return ''
})

const canTrain = computed(() => validationMessage.value === '')
const historyFrames = computed<HistoryFrame[]>(() => trainResult.value?.history ?? [])
const totalFrames = computed(() => historyFrames.value.length)

const currentFrame = computed<HistoryFrame | null>(() => {
  const frames = historyFrames.value
  if (frames.length === 0) return null
  const idx = Math.min(Math.max(0, currentFrameIndex.value), frames.length - 1)
  return frames[idx] ?? null
})

const currentStepNumber = computed<number>(() => {
  if (!currentFrame.value) return 0
  if (mode.value === 'kmeans') return (currentFrame.value as KMeansHistoryFrame).iteration
  return currentFrame.value.epoch
})

const completedStepTotal = computed<number>(() => {
  if (!trainResult.value) return mode.value === 'kmeans' ? kmeansMaxIters.value : epochs.value
  if (mode.value === 'kmeans') {
    return trainResult.value.iterations_completed ?? (totalFrames.value > 0 ? totalFrames.value - 1 : 0)
  }
  return trainResult.value.epochs_completed ?? epochs.value
})

const progressPercent = computed<number>(() => {
  if (totalFrames.value <= 1) return 0
  return Math.round((currentFrameIndex.value / (totalFrames.value - 1)) * 100)
})

const currentLossOrInertia = computed<number | null>(() => {
  if (!currentFrame.value) return null
  if (mode.value === 'kmeans') return (currentFrame.value as KMeansHistoryFrame).inertia
  return currentFrame.value.loss
})

const sklearnRefLossOrInertia = computed<number | undefined>(() => {
  const refObj = trainResult.value?.sklearn_reference
  if (!refObj) return undefined
  if (mode.value === 'kmeans') return (refObj as KMeansSklearnRef).inertia
  return (refObj as { loss?: number }).loss
})

const sklearnDeltaLoss = computed<string>(() => {
  const cur = currentLossOrInertia.value
  const sk = sklearnRefLossOrInertia.value
  if (cur === null || sk === undefined) return '—'
  const diff = cur - sk
  const sign = diff >= 0 ? '+' : ''
  return `${sign}${diff.toFixed(mode.value === 'kmeans' ? 4 : 5)}`
})

const formattedWeights = computed<string>(() => {
  const frame = currentFrame.value
  if (!frame) return '—'
  if (mode.value === 'linear') {
    const f = frame as LinearHistoryFrame
    return `w = ${f.w.toFixed(3)}, b = ${f.b.toFixed(3)}`
  }
  if (mode.value === 'logistic') {
    const f = frame as LogisticHistoryFrame
    return `w₁ = ${f.w1.toFixed(2)}, w₂ = ${f.w2.toFixed(2)}, b = ${f.b.toFixed(2)}`
  }
  if (mode.value === 'mlp') {
    const h = hiddenUnits.value
    const paramCount = 2 * h + h + h + 1
    return `2→${h}→1 (${paramCount} params, tanh→σ)`
  }
  const kf = frame as KMeansHistoryFrame
  return `${kf.centroids.length} centroids ∈ [-1, 1]² (${kmeansInit.value})`
})

const formattedSklearnWeights = computed<string>(() => {
  if (!trainResult.value) return '—'
  if (mode.value === 'linear') {
    const refModel = trainResult.value.sklearn_reference as LinearSklearnRef
    return `OLS: w* = ${refModel.w.toFixed(3)}, b* = ${refModel.b.toFixed(3)}`
  }
  if (mode.value === 'logistic' || mode.value === 'mlp') {
    const refModel = trainResult.value.sklearn_reference as LogisticSklearnRef | MlpSklearnRef
    return `Sklearn Acc: ${(refModel.accuracy * 100).toFixed(1)}%`
  }
  const refKm = trainResult.value.sklearn_reference as KMeansSklearnRef
  return `Sklearn Inertia: ${refKm.inertia.toFixed(4)}`
})

const currentAccuracyText = computed<string>(() => {
  if (!isClassification.value || !currentFrame.value) return '—'
  const acc = (currentFrame.value as LogisticHistoryFrame | MlpHistoryFrame).accuracy
  return `${(acc * 100).toFixed(1)}%`
})

const classCounts = computed(() => {
  let c0 = 0
  let c1 = 0
  for (const pt of points.value) {
    if (pt.label === 1) c1 += 1
    else c0 += 1
  }
  return { c0, c1 }
})

const lossPanelTitle = computed(() => {
  if (mode.value === 'linear') return 'MEAN SQUARED ERROR (MSE)'
  if (mode.value === 'kmeans') return 'WITHIN-CLUSTER INERTIA (WCSS)'
  return 'BINARY CROSS-ENTROPY (BCE)'
})

const metricLossLabel = computed(() => {
  if (mode.value === 'linear') return 'MSE Loss'
  if (mode.value === 'kmeans') return 'WCSS Inertia'
  return 'BCE Loss'
})

const optimizerBadgeText = computed(() => {
  if (mode.value === 'mlp') return 'Backprop GD'
  if (mode.value === 'kmeans') return "Lloyd's EM"
  return 'Batch GD'
})

function buildLocalFallbackPresets(seedVal: number): PresetMap {
  let s = (seedVal || 42) % 2147483647
  if (s <= 0) s += 2147483646
  const rand = () => {
    s = (s * 16807) % 2147483647
    return (s - 1) / 2147483646
  }
  const randn = () => {
    const u = Math.max(1e-7, rand())
    const v = Math.max(1e-7, rand())
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v)
  }
  const clamp = (v: number) => Math.max(-0.95, Math.min(0.95, Number(v.toFixed(4))))

  const linear_noisy: DataPoint[] = Array.from({ length: 36 }, () => {
    const x = clamp(rand() * 1.7 - 0.85)
    return { x, y: clamp(0.72 * x - 0.08 + randn() * 0.16) }
  })
  const linear_clean: DataPoint[] = Array.from({ length: 36 }, (_, i) => {
    const x = clamp(-0.85 + (1.7 * i) / 35)
    return { x, y: clamp(0.65 * x + 0.12 + randn() * 0.05) }
  })
  const linear_outliers: DataPoint[] = Array.from({ length: 36 }, (_, i) => {
    const x = clamp(rand() * 1.7 - 0.85)
    const outlierYs = [0.85, -0.82, 0.78]
    const y = i < 3 ? outlierYs[i]! : clamp(0.55 * x - 0.1 + randn() * 0.08)
    return { x, y }
  })

  const makeLog = (mx0: number, my0: number, mx1: number, my1: number, sd: number): DataPoint[] => {
    const out: DataPoint[] = []
    for (let i = 0; i < 22; i++) out.push({ x: clamp(mx0 + randn() * sd), y: clamp(my0 + randn() * sd), label: 0 })
    for (let i = 0; i < 22; i++) out.push({ x: clamp(mx1 + randn() * sd), y: clamp(my1 + randn() * sd), label: 1 })
    return out
  }

  const xor: DataPoint[] = []
  const quads: [number, number, 0 | 1][] = [
    [0.46, 0.46, 0],
    [-0.46, -0.46, 0],
    [-0.46, 0.46, 1],
    [0.46, -0.46, 1],
  ]
  for (const [qx, qy, lbl] of quads) {
    for (let i = 0; i < 16; i++) {
      xor.push({ x: clamp(qx + randn() * 0.145), y: clamp(qy + randn() * 0.145), label: lbl })
    }
  }

  const circles: DataPoint[] = []
  for (let i = 0; i < 32; i++) {
    const a = rand() * Math.PI * 2
    const r = 0.72 + randn() * 0.055
    circles.push({ x: clamp(r * Math.cos(a)), y: clamp(r * Math.sin(a)), label: 0 })
  }
  for (let i = 0; i < 32; i++) {
    const a = rand() * Math.PI * 2
    const r = Math.abs(0.24 + randn() * 0.055)
    circles.push({ x: clamp(r * Math.cos(a)), y: clamp(r * Math.sin(a)), label: 1 })
  }

  const moons: DataPoint[] = []
  for (let i = 0; i < 32; i++) {
    const t = (Math.PI * i) / 31
    moons.push({
      x: clamp((Math.cos(t) - 0.5) * 0.52 + randn() * 0.055),
      y: clamp((Math.sin(t) - 0.25) * 0.72 + randn() * 0.055),
      label: 0,
    })
  }
  for (let i = 0; i < 32; i++) {
    const t = (Math.PI * i) / 31
    moons.push({
      x: clamp((1 - Math.cos(t) - 0.5) * 0.52 + randn() * 0.055),
      y: clamp((0.42 - Math.sin(t) - 0.25) * 0.72 + randn() * 0.055),
      label: 1,
    })
  }

  const blobs = makeLog(-0.42, -0.28, 0.42, 0.28, 0.21)

  const three_clusters: DataPoint[] = []
  for (const [cx, cy] of [[-0.52, 0.44], [0.54, 0.38], [-0.04, -0.54]] as const) {
    for (let i = 0; i < 22; i++) {
      three_clusters.push({ x: clamp(cx + randn() * 0.16), y: clamp(cy + randn() * 0.16) })
    }
  }

  const anisotropic: DataPoint[] = []
  for (const [cx, cy] of [[-0.42, 0.42], [0.04, -0.02], [0.45, -0.44]] as const) {
    for (let i = 0; i < 22; i++) {
      const u = randn()
      const v = randn()
      anisotropic.push({
        x: clamp(cx + 0.28 * u + 0.15 * v),
        y: clamp(cy - 0.17 * u + 0.08 * v),
      })
    }
  }

  const rings_blobs: DataPoint[] = []
  for (const [cx, cy, sd] of [
    [-0.54, 0.5, 0.12],
    [0.54, 0.5, 0.12],
    [-0.52, -0.5, 0.12],
    [0.52, -0.5, 0.12],
    [0, 0, 0.1],
  ] as const) {
    for (let i = 0; i < 13; i++) {
      rings_blobs.push({ x: clamp(cx + randn() * sd), y: clamp(cy + randn() * sd) })
    }
  }

  return {
    linear: { linear_noisy, linear_clean, linear_outliers },
    logistic: {
      blobs,
      diagonal: makeLog(-0.32, 0.32, 0.32, -0.32, 0.24),
      overlapping: makeLog(-0.2, -0.15, 0.2, 0.15, 0.32),
      xor,
      circles,
      moons,
    },
    mlp: { xor, circles, moons, blobs },
    kmeans: { three_clusters, anisotropic, rings_blobs },
  }
}

async function checkHealth() {
  try {
    const res = await fetch(`${apiBase.value}/health`)
    apiStatus.value = res.ok ? 'online' : 'offline'
  } catch {
    apiStatus.value = 'offline'
  }
}

async function fetchPresets(seedValue: number) {
  const fallback = buildLocalFallbackPresets(seedValue)
  try {
    const res = await fetch(`${apiBase.value}/datasets?seed=${seedValue}`)
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const data = (await res.json()) as Partial<PresetMap>
    cachedPresets.value = {
      linear: data.linear ?? fallback.linear,
      logistic: { ...fallback.logistic, ...(data.logistic ?? {}) },
      mlp: data.mlp ?? fallback.mlp,
      kmeans: data.kmeans ?? fallback.kmeans,
    }
    apiStatus.value = 'online'
  } catch {
    apiStatus.value = 'offline'
    cachedPresets.value = fallback
  }
}

function applyPresetFromCache(presetKey: string) {
  if (!cachedPresets.value) return
  const bucket = cachedPresets.value[mode.value]
  const list = bucket[presetKey] ?? Object.values(bucket)[0] ?? []
  points.value = list.map(p => ({ ...p }))
}

async function runTraining(options: { autoplay?: boolean; preserveProgress?: boolean } = {}) {
  const { autoplay = true, preserveProgress = false } = options
  if (!canTrain.value) {
    trainResult.value = null
    stopPlayback()
    scheduleRender()
    return
  }

  const token = ++activeTrainToken
  isTraining.value = true
  apiError.value = ''

  let endpoint = '/train/linear'
  let payload: Record<string, unknown>

  if (mode.value === 'linear') {
    endpoint = '/train/linear'
    payload = {
      points: points.value.map(p => ({ x: p.x, y: p.y })),
      learning_rate: Number(learningRate.value),
      epochs: Number(epochs.value),
    }
  } else if (mode.value === 'logistic') {
    endpoint = '/train/logistic'
    payload = {
      points: points.value.map(p => ({ x: p.x, y: p.y, label: p.label === 1 ? 1 : 0 })),
      learning_rate: Number(learningRate.value),
      epochs: Number(epochs.value),
    }
  } else if (mode.value === 'mlp') {
    endpoint = '/train/mlp'
    payload = {
      points: points.value.map(p => ({ x: p.x, y: p.y, label: p.label === 1 ? 1 : 0 })),
      learning_rate: Number(learningRate.value),
      epochs: Number(epochs.value),
      hidden_units: Number(hiddenUnits.value),
      seed: Number(seed.value),
    }
  } else {
    endpoint = '/train/kmeans'
    payload = {
      points: points.value.map(p => ({ x: p.x, y: p.y })),
      k: Number(kClusters.value),
      max_iters: Number(kmeansMaxIters.value),
      init: kmeansInit.value,
      seed: Number(seed.value),
    }
  }

  try {
    const res = await fetch(`${apiBase.value}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })

    if (token !== activeTrainToken) return

    if (!res.ok) {
      let detail = `Training request failed (HTTP ${res.status})`
      try {
        const errBody = await res.json()
        if (errBody?.detail) {
          detail = typeof errBody.detail === 'string' ? errBody.detail : JSON.stringify(errBody.detail)
        }
      } catch {
        // Ignore JSON parse fallback
      }
      throw new Error(detail)
    }

    const result = (await res.json()) as TrainResponse
    apiStatus.value = 'online'
    trainResult.value = result

    if (preserveProgress && result.history.length > 0) {
      currentFrameIndex.value = result.history.length - 1
      stopPlayback()
    } else if (autoplay && result.history.length > 1) {
      currentFrameIndex.value = 0
      startPlayback()
    } else {
      currentFrameIndex.value = Math.max(0, result.history.length - 1)
      stopPlayback()
    }
  } catch (err: unknown) {
    if (token !== activeTrainToken) return
    apiStatus.value = 'offline'
    apiError.value =
      err instanceof Error
        ? `${err.message} — Verify FastAPI service at ${apiBase.value}`
        : 'Unable to reach the FastAPI ML engine.'
  } finally {
    if (token === activeTrainToken) {
      isTraining.value = false
      scheduleRender()
    }
  }
}

function onModeTabChange(e: Event) {
  const detail = (e as CustomEvent).detail
  const idx = Number(Array.isArray(detail) ? detail[0] : detail)
  const next = MODES[idx]
  if (next) switchMode(next)
}

function switchMode(nextMode: Mode) {
  const prevMode = mode.value
  if (prevMode === nextMode) return
  stopPlayback()
  mode.value = nextMode
  apiError.value = ''
  trainResult.value = null

  if (nextMode === 'linear') {
    selectedPreset.value = 'linear_noisy'
    learningRate.value = 0.25
    epochs.value = 80
    applyPresetFromCache(selectedPreset.value)
  } else if (nextMode === 'logistic') {
    const shared = ['xor', 'circles', 'moons', 'blobs'].includes(selectedPreset.value)
    if (prevMode === 'mlp' && shared) {
      // Preserve active points & preset so users can directly compare Logistic vs MLP on XOR/Circles/Moons!
    } else {
      selectedPreset.value = 'blobs'
      applyPresetFromCache(selectedPreset.value)
    }
    learningRate.value = 1.6
    epochs.value = 120
  } else if (nextMode === 'mlp') {
    const sharedNonLinear = ['xor', 'circles', 'moons'].includes(selectedPreset.value)
    if (prevMode === 'logistic' && sharedNonLinear) {
      // Keep exact dataset points from Logistic mode!
    } else {
      selectedPreset.value = 'xor'
      applyPresetFromCache(selectedPreset.value)
    }
    learningRate.value = 1.6
    epochs.value = 320
  } else {
    selectedPreset.value = 'three_clusters'
    kClusters.value = 3
    kmeansMaxIters.value = 25
    applyPresetFromCache(selectedPreset.value)
  }

  void runTraining({ autoplay: true })
}

function onClassChipClick(e: Event, cls: 0 | 1) {
  if (e instanceof CustomEvent) return
  activeClass.value = cls
}

function onQuickLrChipClick(e: Event, val: number) {
  if (e instanceof CustomEvent) return
  applyQuickLr(val)
}

function onKmeansInitChipClick(e: Event, initMode: 'kmeans++' | 'random') {
  if (e instanceof CustomEvent) return
  kmeansInit.value = initMode
  void runTraining({ autoplay: true })
}

function onPresetSelectChange(e: Event) {
  const detail = (e as CustomEvent<{ value: string }>).detail
  if (!detail?.value) return
  selectedPreset.value = detail.value
  applyPresetFromCache(detail.value)
  void runTraining({ autoplay: true })
}

// <base-slider> event handlers
function onLrSliderInput(e: Event) {
  const val = (e as CustomEvent<{ value: number }>).detail?.value
  if (typeof val === 'number') learningRate.value = val
}

function onEpochsSliderInput(e: Event) {
  const val = (e as CustomEvent<{ value: number }>).detail?.value
  if (typeof val === 'number') epochs.value = Math.round(val)
}

function onHiddenUnitsInput(e: Event) {
  const val = (e as CustomEvent<{ value: number }>).detail?.value
  if (typeof val === 'number') hiddenUnits.value = Math.round(val)
}

function onHiddenUnitsChange() {
  if (mode.value === 'mlp' && canTrain.value) {
    void runTraining({ autoplay: true })
  }
}

function onKClustersInput(e: Event) {
  const val = (e as CustomEvent<{ value: number }>).detail?.value
  if (typeof val === 'number') kClusters.value = Math.round(val)
}

function onKClustersChange() {
  if (mode.value === 'kmeans' && canTrain.value) {
    void runTraining({ autoplay: true })
  }
}

function onKmeansMaxItersInput(e: Event) {
  const val = (e as CustomEvent<{ value: number }>).detail?.value
  if (typeof val === 'number') kmeansMaxIters.value = Math.round(val)
}

function onTimelineSliderInput(e: Event) {
  const val = (e as CustomEvent<{ value: number }>).detail?.value
  if (typeof val === 'number') {
    stopPlayback()
    currentFrameIndex.value = Math.round(val)
  }
}

async function handleReseed() {
  stopPlayback()
  seed.value = ((seed.value * 1103515245 + 12345) & 0x7fffffff) % 99991
  await fetchPresets(seed.value)
  applyPresetFromCache(selectedPreset.value)
  void runTraining({ autoplay: true })
}

function handleClearPoints() {
  stopPlayback()
  if (autoTrainTimer) clearTimeout(autoTrainTimer)
  points.value = []
  trainResult.value = null
  currentFrameIndex.value = 0
  apiError.value = ''
  scheduleRender()
}

function handleUndoPoint() {
  if (points.value.length === 0) return
  points.value = points.value.slice(0, -1)
  if (!canTrain.value) {
    stopPlayback()
    trainResult.value = null
    scheduleRender()
    return
  }
  queuePointRetrain()
}

function queuePointRetrain() {
  if (autoTrainTimer) clearTimeout(autoTrainTimer)
  autoTrainTimer = setTimeout(() => {
    if (canTrain.value) {
      void runTraining({ autoplay: false, preserveProgress: true })
    }
  }, 180)
}

function applySafeLearningRate() {
  learningRate.value = mode.value === 'linear' ? 0.25 : 1.6
  void runTraining({ autoplay: true })
}

function applyQuickLr(val: number) {
  learningRate.value = val
  void runTraining({ autoplay: true })
}

function onSklearnToggle(e: Event) {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) {
    showSklearn.value = detail.checked
    scheduleRender()
  }
}

function onResidualsToggle(e: Event) {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) {
    showResiduals.value = detail.checked
    scheduleRender()
  }
}

function onHiddenPlanesToggle(e: Event) {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) {
    showHiddenPlanes.value = detail.checked
    scheduleRender()
  }
}

function onCentroidTrailsToggle(e: Event) {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) {
    showCentroidTrails.value = detail.checked
    scheduleRender()
  }
}

// Playback controls
function startPlayback() {
  if (totalFrames.value <= 1) return
  if (currentFrameIndex.value >= totalFrames.value - 1) {
    currentFrameIndex.value = 0
  }
  isPlaying.value = true
  lastFrameTime = performance.now()
  if (rafId !== null) cancelAnimationFrame(rafId)
  rafId = requestAnimationFrame(tickPlayback)
}

function stopPlayback() {
  isPlaying.value = false
  if (rafId !== null) {
    cancelAnimationFrame(rafId)
    rafId = null
  }
}

function togglePlayback() {
  if (isPlaying.value) stopPlayback()
  else startPlayback()
}

function stepFrame(delta: number) {
  stopPlayback()
  if (totalFrames.value === 0) return
  currentFrameIndex.value = Math.min(totalFrames.value - 1, Math.max(0, currentFrameIndex.value + delta))
}

function resetPlayback() {
  stopPlayback()
  currentFrameIndex.value = 0
}

function cycleSpeed() {
  playbackSpeed.value = playbackSpeed.value === 1 ? 2 : 1
}

function tickPlayback(now: number) {
  if (!isPlaying.value) return
  // K-Means has ~5-15 discrete Lloyd steps, so give each step slightly more dwell time for smooth readability
  const baseInterval = mode.value === 'kmeans' ? 240 : 34
  const intervalMs = playbackSpeed.value === 2 ? Math.round(baseInterval * 0.52) : baseInterval
  if (now - lastFrameTime >= intervalMs) {
    lastFrameTime = now
    if (currentFrameIndex.value < totalFrames.value - 1) {
      currentFrameIndex.value += 1
    } else {
      stopPlayback()
      return
    }
  }
  rafId = requestAnimationFrame(tickPlayback)
}

const PLOT_PADDING = { top: 22, right: 24, bottom: 38, left: 44 }

function getPlotRect(width: number, height: number) {
  return {
    left: PLOT_PADDING.left,
    top: PLOT_PADDING.top,
    width: Math.max(40, width - PLOT_PADDING.left - PLOT_PADDING.right),
    height: Math.max(40, height - PLOT_PADDING.top - PLOT_PADDING.bottom),
  }
}

function worldToCanvas(wx: number, wy: number, width: number, height: number) {
  const rect = getPlotRect(width, height)
  const cx = rect.left + ((wx + 1) / 2) * rect.width
  const cy = rect.top + ((1 - wy) / 2) * rect.height
  return { cx, cy }
}

function canvasToWorld(cx: number, cy: number, width: number, height: number) {
  const rect = getPlotRect(width, height)
  const nx = (cx - rect.left) / rect.width
  const ny = (cy - rect.top) / rect.height
  const wx = nx * 2 - 1
  const wy = 1 - ny * 2
  return {
    wx: Math.max(-0.98, Math.min(0.98, Number(wx.toFixed(4)))),
    wy: Math.max(-0.98, Math.min(0.98, Number(wy.toFixed(4)))),
    inside: nx >= -0.02 && nx <= 1.02 && ny >= -0.02 && ny <= 1.02,
  }
}

function handleMainCanvasClick(event: MouseEvent) {
  const canvas = mainCanvasRef.value
  if (!canvas) return
  const bounds = canvas.getBoundingClientRect()
  const px = event.clientX - bounds.left
  const py = event.clientY - bounds.top
  const { wx, wy, inside } = canvasToWorld(px, py, bounds.width, bounds.height)
  if (!inside) return

  if (isClassification.value) {
    const chosenLabel: 0 | 1 = event.shiftKey ? (activeClass.value === 0 ? 1 : 0) : activeClass.value
    points.value = [...points.value, { x: wx, y: wy, label: chosenLabel }]
  } else {
    points.value = [...points.value, { x: wx, y: wy }]
  }

  scheduleRender()
  if (canTrain.value) {
    queuePointRetrain()
  }
}

function handleMainCanvasMove(event: MouseEvent) {
  const canvas = mainCanvasRef.value
  if (!canvas) return
  const bounds = canvas.getBoundingClientRect()
  const px = event.clientX - bounds.left
  const py = event.clientY - bounds.top
  const { wx, wy, inside } = canvasToWorld(px, py, bounds.width, bounds.height)
  hoverCoord.value = inside ? { x: wx, y: wy } : null
  scheduleRender()
}

function handleMainCanvasLeave() {
  hoverCoord.value = null
  scheduleRender()
}

function scrubLossFromPointer(event: PointerEvent) {
  const canvas = lossCanvasRef.value
  if (!canvas || totalFrames.value <= 1) return
  const bounds = canvas.getBoundingClientRect()
  const padL = 48
  const padR = 16
  const plotW = Math.max(20, bounds.width - padL - padR)
  const ratio = Math.max(0, Math.min(1, (event.clientX - bounds.left - padL) / plotW))
  stopPlayback()
  currentFrameIndex.value = Math.round(ratio * (totalFrames.value - 1))
}

function onLossPointerDown(event: PointerEvent) {
  if (totalFrames.value <= 1) return
  isScrubbingLoss = true
  ;(event.currentTarget as HTMLElement)?.setPointerCapture(event.pointerId)
  scrubLossFromPointer(event)
}

function onLossPointerMove(event: PointerEvent) {
  if (!isScrubbingLoss) return
  scrubLossFromPointer(event)
}

function onLossPointerUp(event: PointerEvent) {
  if (!isScrubbingLoss) return
  isScrubbingLoss = false
  try {
    ;(event.currentTarget as HTMLElement)?.releasePointerCapture(event.pointerId)
  } catch {
    // Ignore
  }
}

function clipLineToUnitSquare(
  a: number,
  b: number,
  c: number
): [{ x: number; y: number }, { x: number; y: number }] | null {
  if (Math.hypot(a, b) < 1e-7) return null
  const hits: { x: number; y: number }[] = []

  const addHit = (x: number, y: number) => {
    if (x < -1.0001 || x > 1.0001 || y < -1.0001 || y > 1.0001) return
    const cx = Math.max(-1, Math.min(1, x))
    const cy = Math.max(-1, Math.min(1, y))
    if (!hits.some(p => Math.hypot(p.x - cx, p.y - cy) < 1e-4)) {
      hits.push({ x: cx, y: cy })
    }
  }

  if (Math.abs(b) > 1e-9) {
    addHit(-1, -(c - a) / b)
    addHit(1, -(c + a) / b)
  }
  if (Math.abs(a) > 1e-9) {
    addHit(-(c - b) / a, -1)
    addHit(-(c + b) / a, 1)
  }

  return hits.length >= 2 ? [hits[0]!, hits[1]!] : null
}

function syncHiDpiCanvas(
  canvas: HTMLCanvasElement
): { ctx: CanvasRenderingContext2D; width: number; height: number } | null {
  const rect = canvas.getBoundingClientRect()
  const width = Math.max(1, Math.floor(rect.width))
  const height = Math.max(1, Math.floor(rect.height))
  const dpr = Math.min(window.devicePixelRatio || 1, 2.5)
  const targetW = Math.round(width * dpr)
  const targetH = Math.round(height * dpr)

  if (canvas.width !== targetW || canvas.height !== targetH) {
    canvas.width = targetW
    canvas.height = targetH
  }

  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  return { ctx, width, height }
}

function ensureHeatmapBuffer(res: number): CanvasRenderingContext2D | null {
  if (!heatmapBuffer && typeof document !== 'undefined') {
    heatmapBuffer = document.createElement('canvas')
  }
  if (!heatmapBuffer) return null
  if (heatmapBuffer.width !== res || heatmapBuffer.height !== res) {
    heatmapBuffer.width = res
    heatmapBuffer.height = res
  }
  return heatmapBuffer.getContext('2d')
}

function shadeProbabilityPixel(data: Uint8ClampedArray, idx: number, p: number) {
  const confidence = Math.abs(p - 0.5) * 2
  let r = 13
  let g = 17
  let bl = 24
  const t = Math.pow(confidence, 0.82) * 0.44
  if (p < 0.5) {
    r = Math.round(r + (86 - r) * t)
    g = Math.round(g + (204 - g) * t)
    bl = Math.round(bl + (242 - bl) * t)
  } else {
    r = Math.round(r + (249 - r) * t)
    g = Math.round(g + (115 - g) * t)
    bl = Math.round(bl + (22 - bl) * t)
  }
  data[idx] = r
  data[idx + 1] = g
  data[idx + 2] = bl
  data[idx + 3] = 255
}

function renderLogisticHeatmap(
  ctx: CanvasRenderingContext2D,
  plot: { left: number; top: number; width: number; height: number },
  w1: number,
  w2: number,
  b: number
) {
  const res = 76
  const bCtx = ensureHeatmapBuffer(res)
  if (!bCtx || !heatmapBuffer) return

  const img = bCtx.createImageData(res, res)
  const data = img.data

  for (let py = 0; py < res; py++) {
    const wy = 1 - ((py + 0.5) / res) * 2
    for (let px = 0; px < res; px++) {
      const wx = ((px + 0.5) / res) * 2 - 1
      const z = Math.max(-40, Math.min(40, w1 * wx + w2 * wy + b))
      const p = 1 / (1 + Math.exp(-z))
      shadeProbabilityPixel(data, (py * res + px) * 4, p)
    }
  }

  bCtx.putImageData(img, 0, 0)
  ctx.save()
  ctx.imageSmoothingEnabled = true
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(heatmapBuffer, plot.left, plot.top, plot.width, plot.height)
  ctx.restore()
}

function evalMlpLogitGrid(
  res: number,
  W1: number[][],
  b1: number[],
  W2: number[],
  b2: number
): Float32Array {
  const grid = new Float32Array(res * res)
  const w1x = W1[0] ?? []
  const w1y = W1[1] ?? []
  const h = Math.min(w1x.length, w1y.length, b1.length, W2.length)

  for (let py = 0; py < res; py++) {
    const wy = 1 - ((py + 0.5) / res) * 2
    for (let px = 0; px < res; px++) {
      const wx = ((px + 0.5) / res) * 2 - 1
      let z2 = b2
      for (let j = 0; j < h; j++) {
        const z1 = w1x[j]! * wx + w1y[j]! * wy + b1[j]!
        z2 += W2[j]! * Math.tanh(z1)
      }
      grid[py * res + px] = z2
    }
  }
  return grid
}

/**
 * Marching Squares iso-contour renderer over an `res x res` scalar grid.
 */
function strokeMarchingSquaresContour(
  ctx: CanvasRenderingContext2D,
  grid: Float32Array,
  res: number,
  iso: number,
  width: number,
  height: number
) {
  const toWorldX = (gx: number) => ((gx + 0.5) / res) * 2 - 1
  const toWorldY = (gy: number) => 1 - ((gy + 0.5) / res) * 2
  const interp = (vA: number, vB: number) => {
    const denom = vB - vA
    if (Math.abs(denom) < 1e-8) return 0.5
    return Math.max(0, Math.min(1, (iso - vA) / denom))
  }

  ctx.beginPath()
  for (let gy = 0; gy < res - 1; gy++) {
    for (let gx = 0; gx < res - 1; gx++) {
      const tl = grid[gy * res + gx]!
      const tr = grid[gy * res + gx + 1]!
      const br = grid[(gy + 1) * res + gx + 1]!
      const bl = grid[(gy + 1) * res + gx]!

      const mask =
        (tl >= iso ? 8 : 0) |
        (tr >= iso ? 4 : 0) |
        (br >= iso ? 2 : 0) |
        (bl >= iso ? 1 : 0)
      if (mask === 0 || mask === 15) continue

      const topPt = () => ({ wx: toWorldX(gx + interp(tl, tr)), wy: toWorldY(gy) })
      const rightPt = () => ({ wx: toWorldX(gx + 1), wy: toWorldY(gy + interp(tr, br)) })
      const bottomPt = () => ({ wx: toWorldX(gx + interp(bl, br)), wy: toWorldY(gy + 1) })
      const leftPt = () => ({ wx: toWorldX(gx), wy: toWorldY(gy + interp(tl, bl)) })

      const seg = (a: { wx: number; wy: number }, b: { wx: number; wy: number }) => {
        const ca = worldToCanvas(a.wx, a.wy, width, height)
        const cb = worldToCanvas(b.wx, b.wy, width, height)
        ctx.moveTo(ca.cx, ca.cy)
        ctx.lineTo(cb.cx, cb.cy)
      }

      switch (mask) {
        case 1:
        case 14:
          seg(leftPt(), bottomPt())
          break
        case 2:
        case 13:
          seg(bottomPt(), rightPt())
          break
        case 3:
        case 12:
          seg(leftPt(), rightPt())
          break
        case 4:
        case 11:
          seg(topPt(), rightPt())
          break
        case 5:
          seg(leftPt(), topPt())
          seg(bottomPt(), rightPt())
          break
        case 6:
        case 9:
          seg(topPt(), bottomPt())
          break
        case 7:
        case 8:
          seg(leftPt(), topPt())
          break
        case 10:
          seg(topPt(), rightPt())
          seg(leftPt(), bottomPt())
          break
      }
    }
  }
  ctx.stroke()
}

function renderMlpHeatmap(
  ctx: CanvasRenderingContext2D,
  plot: { left: number; top: number; width: number; height: number },
  logitGrid: Float32Array,
  res: number
) {
  const bCtx = ensureHeatmapBuffer(res)
  if (!bCtx || !heatmapBuffer) return

  const img = bCtx.createImageData(res, res)
  const data = img.data

  for (let i = 0; i < logitGrid.length; i++) {
    const z = Math.max(-40, Math.min(40, logitGrid[i]!))
    const p = 1 / (1 + Math.exp(-z))
    shadeProbabilityPixel(data, i * 4, p)
  }

  bCtx.putImageData(img, 0, 0)
  ctx.save()
  ctx.imageSmoothingEnabled = true
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(heatmapBuffer, plot.left, plot.top, plot.width, plot.height)
  ctx.restore()
}

function renderKMeansVoronoiField(
  ctx: CanvasRenderingContext2D,
  plot: { left: number; top: number; width: number; height: number },
  centroids: [number, number][]
) {
  if (centroids.length === 0) return
  const res = 92
  const bCtx = ensureHeatmapBuffer(res)
  if (!bCtx || !heatmapBuffer) return

  const img = bCtx.createImageData(res, res)
  const data = img.data

  for (let py = 0; py < res; py++) {
    const wy = 1 - ((py + 0.5) / res) * 2
    for (let px = 0; px < res; px++) {
      const wx = ((px + 0.5) / res) * 2 - 1
      let bestIdx = 0
      let bestD1 = Infinity
      let bestD2 = Infinity

      for (let c = 0; c < centroids.length; c++) {
        const dx = wx - centroids[c]![0]
        const dy = wy - centroids[c]![1]
        const d2 = dx * dx + dy * dy
        if (d2 < bestD1) {
          bestD2 = bestD1
          bestD1 = d2
          bestIdx = c
        } else if (d2 < bestD2) {
          bestD2 = d2
        }
      }

      const palette = CLUSTER_COLORS[bestIdx % CLUSTER_COLORS.length]!
      const edgeGap = Math.sqrt(bestD2) - Math.sqrt(bestD1)
      const isBorder = centroids.length > 1 && edgeGap < 0.028

      const idx = (py * res + px) * 4
      if (isBorder) {
        data[idx] = 46
        data[idx + 1] = 58
        data[idx + 2] = 78
        data[idx + 3] = 255
      } else {
        const proximity = Math.max(0.14, 0.30 - Math.min(0.16, Math.sqrt(bestD1) * 0.14))
        data[idx] = Math.round(11 + (palette.rgb[0] - 11) * proximity)
        data[idx + 1] = Math.round(14 + (palette.rgb[1] - 14) * proximity)
        data[idx + 2] = Math.round(20 + (palette.rgb[2] - 20) * proximity)
        data[idx + 3] = 255
      }
    }
  }

  bCtx.putImageData(img, 0, 0)
  ctx.save()
  ctx.imageSmoothingEnabled = true
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(heatmapBuffer, plot.left, plot.top, plot.width, plot.height)
  ctx.restore()
}

function drawClassificationPoints(ctx: CanvasRenderingContext2D, width: number, height: number) {
  for (const pt of points.value) {
    const { cx, cy } = worldToCanvas(pt.x, pt.y, width, height)
    const isOne = pt.label === 1
    ctx.save()
    ctx.beginPath()
    ctx.arc(cx, cy, 6, 0, Math.PI * 2)
    ctx.fillStyle = isOne ? 'rgba(249, 115, 22, 0.94)' : 'rgba(86, 204, 242, 0.94)'
    ctx.fill()
    ctx.lineWidth = 1.8
    ctx.strokeStyle = '#090b0f'
    ctx.stroke()

    ctx.beginPath()
    ctx.arc(cx, cy, 2.15, 0, Math.PI * 2)
    ctx.fillStyle = isOne ? '#090b0f' : '#eef2f7'
    ctx.fill()
    ctx.restore()
  }
}

function renderMainCanvas() {
  const canvas = mainCanvasRef.value
  if (!canvas || typeof window === 'undefined') return
  const synced = syncHiDpiCanvas(canvas)
  if (!synced) return
  const { ctx, width, height } = synced
  const plot = getPlotRect(width, height)

  ctx.fillStyle = '#0c0f15'
  ctx.fillRect(0, 0, width, height)

  let mlpGrid: Float32Array | null = null
  const mlpRes = 80

  if (mode.value === 'logistic' && currentFrame.value) {
    const lf = currentFrame.value as LogisticHistoryFrame
    renderLogisticHeatmap(ctx, plot, lf.w1, lf.w2, lf.b)
  } else if (mode.value === 'mlp' && currentFrame.value) {
    const mf = currentFrame.value as MlpHistoryFrame
    mlpGrid = evalMlpLogitGrid(mlpRes, mf.W1, mf.b1, mf.W2, mf.b2)
    renderMlpHeatmap(ctx, plot, mlpGrid, mlpRes)
  } else if (mode.value === 'kmeans' && currentFrame.value) {
    const kf = currentFrame.value as KMeansHistoryFrame
    renderKMeansVoronoiField(ctx, plot, kf.centroids)
  } else {
    ctx.fillStyle = '#090b0f'
    ctx.fillRect(plot.left, plot.top, plot.width, plot.height)
  }

  // Coordinate grid & axes
  const ticks = [-1, -0.5, 0, 0.5, 1]
  ctx.save()
  ctx.font = '11px "JetBrains Mono", ui-monospace, monospace'

  for (const t of ticks) {
    const { cx, cy } = worldToCanvas(t, t, width, height)
    const isZero = Math.abs(t) < 1e-6

    ctx.beginPath()
    ctx.strokeStyle = isZero ? 'rgba(139, 152, 171, 0.32)' : 'rgba(50, 64, 86, 0.38)'
    ctx.lineWidth = isZero ? 1.25 : 1
    ctx.moveTo(cx, plot.top)
    ctx.lineTo(cx, plot.top + plot.height)
    ctx.stroke()

    ctx.beginPath()
    ctx.strokeStyle = isZero ? 'rgba(139, 152, 171, 0.32)' : 'rgba(50, 64, 86, 0.38)'
    ctx.lineWidth = isZero ? 1.25 : 1
    ctx.moveTo(plot.left, cy)
    ctx.lineTo(plot.left + plot.width, cy)
    ctx.stroke()

    ctx.fillStyle = '#5c687a'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'top'
    ctx.fillText(t.toFixed(1), cx, plot.top + plot.height + 10)

    ctx.textAlign = 'right'
    ctx.textBaseline = 'middle'
    ctx.fillText(t.toFixed(1), plot.left - 8, cy)
  }
  ctx.restore()

  ctx.save()
  ctx.beginPath()
  ctx.rect(plot.left, plot.top, plot.width, plot.height)
  ctx.clip()

  if (mode.value === 'linear') {
    const frame = currentFrame.value as LinearHistoryFrame | null
    const skRef = trainResult.value?.sklearn_reference as LinearSklearnRef | undefined

    if (frame && showResiduals.value) {
      ctx.save()
      ctx.strokeStyle = 'rgba(249, 115, 22, 0.48)'
      ctx.lineWidth = 1.4
      ctx.setLineDash([3, 3])
      for (const pt of points.value) {
        const yHat = frame.w * pt.x + frame.b
        const pActual = worldToCanvas(pt.x, pt.y, width, height)
        const pPred = worldToCanvas(pt.x, yHat, width, height)
        ctx.beginPath()
        ctx.moveTo(pActual.cx, pActual.cy)
        ctx.lineTo(pPred.cx, pPred.cy)
        ctx.stroke()
      }
      ctx.restore()
    }

    if (skRef && showSklearn.value) {
      const clippedSk = clipLineToUnitSquare(-skRef.w, 1, -skRef.b)
      if (clippedSk) {
        const p0 = worldToCanvas(clippedSk[0].x, clippedSk[0].y, width, height)
        const p1 = worldToCanvas(clippedSk[1].x, clippedSk[1].y, width, height)
        ctx.save()
        ctx.strokeStyle = '#34d399'
        ctx.lineWidth = 2.2
        ctx.setLineDash([7, 5])
        ctx.beginPath()
        ctx.moveTo(p0.cx, p0.cy)
        ctx.lineTo(p1.cx, p1.cy)
        ctx.stroke()
        ctx.restore()
      }
    }

    if (frame) {
      const clippedGd = clipLineToUnitSquare(-frame.w, 1, -frame.b)
      if (clippedGd) {
        const p0 = worldToCanvas(clippedGd[0].x, clippedGd[0].y, width, height)
        const p1 = worldToCanvas(clippedGd[1].x, clippedGd[1].y, width, height)
        ctx.save()
        ctx.strokeStyle = '#56ccf2'
        ctx.lineWidth = 3
        ctx.shadowColor = 'rgba(86, 204, 242, 0.55)'
        ctx.shadowBlur = 12
        ctx.beginPath()
        ctx.moveTo(p0.cx, p0.cy)
        ctx.lineTo(p1.cx, p1.cy)
        ctx.stroke()
        ctx.restore()
      }
    }

    for (const pt of points.value) {
      const { cx, cy } = worldToCanvas(pt.x, pt.y, width, height)
      ctx.beginPath()
      ctx.arc(cx, cy, 5.5, 0, Math.PI * 2)
      ctx.fillStyle = '#090b0f'
      ctx.fill()
      ctx.lineWidth = 2.2
      ctx.strokeStyle = '#56ccf2'
      ctx.stroke()

      ctx.beginPath()
      ctx.arc(cx, cy, 2.3, 0, Math.PI * 2)
      ctx.fillStyle = '#eef2f7'
      ctx.fill()
    }
  } else if (mode.value === 'logistic') {
    const frame = currentFrame.value as LogisticHistoryFrame | null
    const skRef = trainResult.value?.sklearn_reference as LogisticSklearnRef | undefined

    if (frame) {
      const logit75 = Math.log(3)
      for (const offset of [-logit75, logit75]) {
        const contour = clipLineToUnitSquare(frame.w1, frame.w2, frame.b - offset)
        if (contour) {
          const p0 = worldToCanvas(contour[0].x, contour[0].y, width, height)
          const p1 = worldToCanvas(contour[1].x, contour[1].y, width, height)
          ctx.save()
          ctx.strokeStyle = 'rgba(238, 242, 247, 0.18)'
          ctx.lineWidth = 1
          ctx.setLineDash([3, 5])
          ctx.beginPath()
          ctx.moveTo(p0.cx, p0.cy)
          ctx.lineTo(p1.cx, p1.cy)
          ctx.stroke()
          ctx.restore()
        }
      }
    }

    if (skRef && showSklearn.value) {
      const skBoundary = clipLineToUnitSquare(skRef.w1, skRef.w2, skRef.b)
      if (skBoundary) {
        const p0 = worldToCanvas(skBoundary[0].x, skBoundary[0].y, width, height)
        const p1 = worldToCanvas(skBoundary[1].x, skBoundary[1].y, width, height)
        ctx.save()
        ctx.strokeStyle = '#34d399'
        ctx.lineWidth = 2.4
        ctx.setLineDash([7, 5])
        ctx.beginPath()
        ctx.moveTo(p0.cx, p0.cy)
        ctx.lineTo(p1.cx, p1.cy)
        ctx.stroke()
        ctx.restore()
      }
    }

    if (frame) {
      const gdBoundary = clipLineToUnitSquare(frame.w1, frame.w2, frame.b)
      if (gdBoundary) {
        const p0 = worldToCanvas(gdBoundary[0].x, gdBoundary[0].y, width, height)
        const p1 = worldToCanvas(gdBoundary[1].x, gdBoundary[1].y, width, height)
        ctx.save()
        ctx.strokeStyle = '#eef2f7'
        ctx.lineWidth = 2.8
        ctx.shadowColor = 'rgba(86, 204, 242, 0.65)'
        ctx.shadowBlur = 10
        ctx.beginPath()
        ctx.moveTo(p0.cx, p0.cy)
        ctx.lineTo(p1.cx, p1.cy)
        ctx.stroke()
        ctx.restore()
      }
    }

    drawClassificationPoints(ctx, width, height)
  } else if (mode.value === 'mlp') {
    const frame = currentFrame.value as MlpHistoryFrame | null
    const skRef = trainResult.value?.sklearn_reference as MlpSklearnRef | undefined

    // Optional constituent hidden tanh neuron hyperplanes: W1[0][j]*x + W1[1][j]*y + b1[j] = 0
    if (frame && showHiddenPlanes.value && frame.W1[0] && frame.W1[1]) {
      ctx.save()
      ctx.strokeStyle = 'rgba(86, 204, 242, 0.30)'
      ctx.lineWidth = 1.15
      ctx.setLineDash([4, 4])
      for (let j = 0; j < frame.b1.length; j++) {
        const seg = clipLineToUnitSquare(frame.W1[0][j] ?? 0, frame.W1[1][j] ?? 0, frame.b1[j] ?? 0)
        if (seg) {
          const p0 = worldToCanvas(seg[0].x, seg[0].y, width, height)
          const p1 = worldToCanvas(seg[1].x, seg[1].y, width, height)
          ctx.beginPath()
          ctx.moveTo(p0.cx, p0.cy)
          ctx.lineTo(p1.cx, p1.cy)
          ctx.stroke()
        }
      }
      ctx.restore()
    }

    // p = 0.25 and p = 0.75 non-linear iso-contours
    if (mlpGrid) {
      const logit75 = Math.log(3)
      ctx.save()
      ctx.strokeStyle = 'rgba(238, 242, 247, 0.18)'
      ctx.lineWidth = 1
      ctx.setLineDash([3, 5])
      strokeMarchingSquaresContour(ctx, mlpGrid, mlpRes, -logit75, width, height)
      strokeMarchingSquaresContour(ctx, mlpGrid, mlpRes, logit75, width, height)
      ctx.restore()
    }

    // Scikit-Learn MLPClassifier non-linear boundary (dashed emerald)
    if (skRef && showSklearn.value && skRef.W1 && skRef.b1 && skRef.W2 && skRef.b2 !== undefined) {
      const skGrid = evalMlpLogitGrid(mlpRes, skRef.W1, skRef.b1, skRef.W2, skRef.b2)
      ctx.save()
      ctx.strokeStyle = '#34d399'
      ctx.lineWidth = 2.3
      ctx.setLineDash([7, 5])
      strokeMarchingSquaresContour(ctx, skGrid, mlpRes, 0, width, height)
      ctx.restore()
    }

    // NumPy Backprop MLP p = 0.5 non-linear decision boundary
    if (mlpGrid) {
      ctx.save()
      ctx.strokeStyle = '#eef2f7'
      ctx.lineWidth = 2.8
      ctx.shadowColor = 'rgba(86, 204, 242, 0.65)'
      ctx.shadowBlur = 10
      strokeMarchingSquaresContour(ctx, mlpGrid, mlpRes, 0, width, height)
      ctx.restore()
    }

    drawClassificationPoints(ctx, width, height)
  } else {
    // K-MEANS CLUSTERING
    const frame = currentFrame.value as KMeansHistoryFrame | null
    const skRef = trainResult.value?.sklearn_reference as KMeansSklearnRef | undefined

    // 1. Faint spokes from each point to its assigned centroid
    if (frame) {
      ctx.save()
      ctx.lineWidth = 1
      for (let i = 0; i < points.value.length; i++) {
        const pt = points.value[i]!
        const cIdx = frame.assignments[i] ?? 0
        const cent = frame.centroids[cIdx]
        if (!cent) continue
        const pal = CLUSTER_COLORS[cIdx % CLUSTER_COLORS.length]!
        const pPt = worldToCanvas(pt.x, pt.y, width, height)
        const pCent = worldToCanvas(cent[0], cent[1], width, height)
        ctx.strokeStyle = `rgba(${pal.rgb[0]}, ${pal.rgb[1]}, ${pal.rgb[2]}, 0.19)`
        ctx.beginPath()
        ctx.moveTo(pPt.cx, pPt.cy)
        ctx.lineTo(pCent.cx, pCent.cy)
        ctx.stroke()
      }
      ctx.restore()
    }

    // 2. Color-coded data points
    for (let i = 0; i < points.value.length; i++) {
      const pt = points.value[i]!
      const { cx, cy } = worldToCanvas(pt.x, pt.y, width, height)
      const cIdx = frame ? (frame.assignments[i] ?? 0) : 0
      const colorHex = frame ? CLUSTER_COLORS[cIdx % CLUSTER_COLORS.length]!.hex : '#8b98ab'

      ctx.save()
      ctx.beginPath()
      ctx.arc(cx, cy, 5.6, 0, Math.PI * 2)
      ctx.fillStyle = colorHex
      ctx.fill()
      ctx.lineWidth = 1.6
      ctx.strokeStyle = '#090b0f'
      ctx.stroke()
      ctx.restore()
    }

    // 3. Animated centroid migration paths from iteration 0 -> activeIdx
    const frames = historyFrames.value as KMeansHistoryFrame[]
    const activeIdx = Math.min(Math.max(0, currentFrameIndex.value), Math.max(0, frames.length - 1))
    if (frame && showCentroidTrails.value && activeIdx >= 1) {
      for (let c = 0; c < frame.centroids.length; c++) {
        const pal = CLUSTER_COLORS[c % CLUSTER_COLORS.length]!
        ctx.save()
        ctx.strokeStyle = pal.hex
        ctx.lineWidth = 2.2
        ctx.setLineDash([4, 3])
        ctx.beginPath()
        for (let step = 0; step <= activeIdx; step++) {
          const cent = frames[step]?.centroids[c]
          if (!cent) continue
          const { cx, cy } = worldToCanvas(cent[0], cent[1], width, height)
          if (step === 0) ctx.moveTo(cx, cy)
          else ctx.lineTo(cx, cy)
        }
        ctx.stroke()

        // Starting anchor dot at iteration 0
        const startCent = frames[0]?.centroids[c]
        if (startCent) {
          const sPos = worldToCanvas(startCent[0], startCent[1], width, height)
          ctx.setLineDash([])
          ctx.beginPath()
          ctx.arc(sPos.cx, sPos.cy, 3.5, 0, Math.PI * 2)
          ctx.fillStyle = '#090b0f'
          ctx.fill()
          ctx.lineWidth = 1.6
          ctx.strokeStyle = pal.hex
          ctx.stroke()
        }
        ctx.restore()
      }
    }

    // 4. Scikit-Learn reference centroids (dashed emerald target rings)
    if (skRef && showSklearn.value) {
      ctx.save()
      ctx.strokeStyle = '#34d399'
      ctx.lineWidth = 2
      ctx.setLineDash([4, 3])
      for (const cent of skRef.centroids) {
        const { cx, cy } = worldToCanvas(cent[0], cent[1], width, height)
        ctx.beginPath()
        ctx.arc(cx, cy, 13, 0, Math.PI * 2)
        ctx.stroke()
      }
      ctx.restore()
    }

    // 5. Current Lloyd Centroids (bold glowing crosshair beacons)
    if (frame) {
      for (let c = 0; c < frame.centroids.length; c++) {
        const cent = frame.centroids[c]!
        const pal = CLUSTER_COLORS[c % CLUSTER_COLORS.length]!
        const { cx, cy } = worldToCanvas(cent[0], cent[1], width, height)

        ctx.save()
        ctx.shadowColor = pal.hex
        ctx.shadowBlur = 14
        ctx.beginPath()
        ctx.arc(cx, cy, 9, 0, Math.PI * 2)
        ctx.fillStyle = '#090b0f'
        ctx.fill()
        ctx.lineWidth = 3
        ctx.strokeStyle = pal.hex
        ctx.stroke()

        ctx.shadowBlur = 0
        ctx.strokeStyle = '#eef2f7'
        ctx.lineWidth = 1.8
        ctx.beginPath()
        ctx.moveTo(cx - 4.5, cy)
        ctx.lineTo(cx + 4.5, cy)
        ctx.moveTo(cx, cy - 4.5)
        ctx.lineTo(cx, cy + 4.5)
        ctx.stroke()
        ctx.restore()
      }
    }
  }

  // Hover placement preview cursor
  if (hoverCoord.value) {
    const { cx, cy } = worldToCanvas(hoverCoord.value.x, hoverCoord.value.y, width, height)
    const previewColor =
      isClassification.value && activeClass.value === 1 ? '#f97316' : '#56ccf2'
    ctx.save()
    ctx.beginPath()
    ctx.arc(cx, cy, 7, 0, Math.PI * 2)
    ctx.strokeStyle = previewColor
    ctx.lineWidth = 1.5
    ctx.setLineDash([2, 2])
    ctx.stroke()
    ctx.restore()
  }

  ctx.restore()

  ctx.strokeStyle = '#232c3b'
  ctx.lineWidth = 1
  ctx.strokeRect(plot.left, plot.top, plot.width, plot.height)
}

function frameLossValue(f: HistoryFrame): number {
  return mode.value === 'kmeans' ? (f as KMeansHistoryFrame).inertia : f.loss
}

function frameStepLabel(f: HistoryFrame): string {
  const prefix = mode.value === 'kmeans' ? 'it' : 'ep'
  const num = mode.value === 'kmeans' ? (f as KMeansHistoryFrame).iteration : f.epoch
  return `${prefix} ${num}`
}

function renderLossCanvas() {
  const canvas = lossCanvasRef.value
  if (!canvas || typeof window === 'undefined') return
  const synced = syncHiDpiCanvas(canvas)
  if (!synced) return
  const { ctx, width, height } = synced

  ctx.fillStyle = '#0c0f15'
  ctx.fillRect(0, 0, width, height)

  const padL = 50
  const padR = 16
  const padT = 18
  const padB = 28
  const plotW = Math.max(30, width - padL - padR)
  const plotH = Math.max(30, height - padT - padB)

  ctx.fillStyle = '#090b0f'
  ctx.fillRect(padL, padT, plotW, plotH)
  ctx.strokeStyle = '#232c3b'
  ctx.lineWidth = 1
  ctx.strokeRect(padL, padT, plotW, plotH)

  const frames = historyFrames.value
  if (frames.length === 0) {
    ctx.fillStyle = '#5c687a'
    ctx.font = '12px "JetBrains Mono", ui-monospace, monospace'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText('Train model to plot optimization curve', padL + plotW / 2, padT + plotH / 2)
    return
  }

  const skLoss = sklearnRefLossOrInertia.value
  const rawLosses = frames.map(f => Math.max(0, frameLossValue(f)))
  if (skLoss !== undefined && showSklearn.value) {
    rawLosses.push(Math.max(0, skLoss))
  }

  const minRaw = Math.min(...rawLosses)
  const maxRaw = Math.max(...rawLosses)
  const useLogScale = maxRaw > Math.max(2.5, (minRaw + 1e-4) * 35)

  const transformY = (v: number) => (useLogScale ? Math.log10(Math.max(v, 1e-6) + 1e-5) : v)
  const transformed = rawLosses.map(transformY)
  let yMin = Math.min(...transformed)
  let yMax = Math.max(...transformed)
  if (Math.abs(yMax - yMin) < 1e-6) {
    yMax += 0.1
    yMin = Math.max(0, yMin - 0.1)
  } else {
    const pad = (yMax - yMin) * 0.1
    yMax += pad
    yMin = useLogScale ? yMin - pad * 0.5 : Math.max(0, yMin - pad * 0.5)
  }

  const xAt = (idx: number) =>
    frames.length === 1 ? padL + plotW / 2 : padL + (idx / (frames.length - 1)) * plotW
  const yAt = (lossVal: number) => {
    const tv = transformY(lossVal)
    const norm = (tv - yMin) / (yMax - yMin)
    return padT + plotH - Math.max(0, Math.min(1, norm)) * plotH
  }

  ctx.save()
  ctx.font = '10px "JetBrains Mono", ui-monospace, monospace'
  ctx.fillStyle = '#5c687a'
  ctx.textAlign = 'right'
  ctx.textBaseline = 'middle'
  for (let i = 0; i <= 3; i++) {
    const ratio = i / 3
    const gy = padT + ratio * plotH
    ctx.strokeStyle = 'rgba(50, 64, 86, 0.34)'
    ctx.beginPath()
    ctx.moveTo(padL, gy)
    ctx.lineTo(padL + plotW, gy)
    ctx.stroke()

    const tv = yMax - ratio * (yMax - yMin)
    const val = useLogScale ? Math.max(0, Math.pow(10, tv) - 1e-5) : tv
    const label = val >= 100 ? val.toExponential(0) : val.toFixed(val < 0.1 ? 3 : 2)
    ctx.fillText(label, padL - 6, gy)
  }

  ctx.textAlign = 'left'
  ctx.textBaseline = 'top'
  ctx.fillText(frameStepLabel(frames[0]!), padL, padT + plotH + 7)
  ctx.textAlign = 'right'
  ctx.fillText(frameStepLabel(frames[frames.length - 1]!), padL + plotW, padT + plotH + 7)

  if (useLogScale) {
    ctx.fillStyle = '#fb923c'
    ctx.textAlign = 'right'
    ctx.textBaseline = 'top'
    ctx.fillText('LOG₁₀ SCALE', padL + plotW - 6, padT + 6)
  }
  ctx.restore()

  if (skLoss !== undefined && showSklearn.value) {
    const sy = yAt(skLoss)
    ctx.save()
    ctx.strokeStyle = 'rgba(52, 211, 153, 0.78)'
    ctx.lineWidth = 1.4
    ctx.setLineDash([5, 4])
    ctx.beginPath()
    ctx.moveTo(padL, sy)
    ctx.lineTo(padL + plotW, sy)
    ctx.stroke()
    ctx.restore()
  }

  ctx.save()
  ctx.strokeStyle = 'rgba(139, 152, 171, 0.28)'
  ctx.lineWidth = 1.5
  ctx.beginPath()
  frames.forEach((f, idx) => {
    const px = xAt(idx)
    const py = yAt(frameLossValue(f))
    if (idx === 0) ctx.moveTo(px, py)
    else ctx.lineTo(px, py)
  })
  ctx.stroke()
  ctx.restore()

  const activeIdx = Math.min(Math.max(0, currentFrameIndex.value), frames.length - 1)
  const strokeColor = trainResult.value?.diverged ? '#fb923c' : '#56ccf2'

  if (activeIdx >= 1) {
    ctx.save()
    const grad = ctx.createLinearGradient(0, padT, 0, padT + plotH)
    grad.addColorStop(
      0,
      trainResult.value?.diverged ? 'rgba(249, 115, 22, 0.26)' : 'rgba(86, 204, 242, 0.24)'
    )
    grad.addColorStop(1, 'rgba(9, 11, 15, 0.0)')
    ctx.fillStyle = grad
    ctx.beginPath()
    ctx.moveTo(xAt(0), padT + plotH)
    for (let i = 0; i <= activeIdx; i++) {
      ctx.lineTo(xAt(i), yAt(frameLossValue(frames[i]!)))
    }
    ctx.lineTo(xAt(activeIdx), padT + plotH)
    ctx.closePath()
    ctx.fill()
    ctx.restore()
  }

  ctx.save()
  ctx.strokeStyle = strokeColor
  ctx.lineWidth = 2.4
  ctx.beginPath()
  for (let i = 0; i <= activeIdx; i++) {
    const px = xAt(i)
    const py = yAt(frameLossValue(frames[i]!))
    if (i === 0) ctx.moveTo(px, py)
    else ctx.lineTo(px, py)
  }
  ctx.stroke()
  ctx.restore()

  const headX = xAt(activeIdx)
  const headY = yAt(frameLossValue(frames[activeIdx]!))
  ctx.save()
  ctx.strokeStyle = 'rgba(238, 242, 247, 0.2)'
  ctx.lineWidth = 1
  ctx.beginPath()
  ctx.moveTo(headX, padT)
  ctx.lineTo(headX, padT + plotH)
  ctx.stroke()

  ctx.beginPath()
  ctx.arc(headX, headY, 4.5, 0, Math.PI * 2)
  ctx.fillStyle = strokeColor
  ctx.shadowColor = strokeColor
  ctx.shadowBlur = 10
  ctx.fill()
  ctx.lineWidth = 1.5
  ctx.strokeStyle = '#090b0f'
  ctx.stroke()
  ctx.restore()
}

function scheduleRender() {
  if (typeof window === 'undefined') return
  renderMainCanvas()
  renderLossCanvas()
}

watch(
  [
    currentFrameIndex,
    showSklearn,
    showResiduals,
    showHiddenPlanes,
    showCentroidTrails,
    points,
    trainResult,
    activeClass,
  ],
  () => {
    scheduleRender()
  }
)

onMounted(async () => {
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      scheduleRender()
    })
    if (mainCanvasRef.value) resizeObserver.observe(mainCanvasRef.value)
    if (lossCanvasRef.value) resizeObserver.observe(lossCanvasRef.value)
  }

  await Promise.all([checkHealth(), fetchPresets(seed.value)])
  applyPresetFromCache(selectedPreset.value)
  await nextTick()
  scheduleRender()
  void runTraining({ autoplay: true })
})

onBeforeUnmount(() => {
  stopPlayback()
  if (autoTrainTimer) clearTimeout(autoTrainTimer)
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
})
</script>

<template>
  <div class="ml-workbench">
    <!-- Header -->
    <header class="workbench-header">
      <div class="header-top">
        <div class="header-meta">
          <span class="eyebrow">// DATA SCIENCE &amp; NUMERICAL OPTIMIZATION</span>
          <ClientOnly>
            <base-badge
              v-if="apiStatus === 'online'"
              variant="success"
              size="sm"
              dot="true"
              pulse="true"
            >
              FastAPI Engine Online
            </base-badge>
            <base-badge
              v-else-if="apiStatus === 'connecting'"
              variant="warning"
              size="sm"
              dot="true"
            >
              Connecting to Cloud Run...
            </base-badge>
            <base-badge
              v-else
              variant="error"
              size="sm"
              dot="true"
            >
              API Unreachable
            </base-badge>
          </ClientOnly>
        </div>
      </div>

      <div class="header-body">
        <h1>ML Pipeline, Neural Net &amp; Clustering Visualizer</h1>
        <p class="subtitle">
          Train from-scratch <strong>NumPy</strong> batch gradient descent, 2-layer
          <strong>Backpropagation (MLP)</strong>, and <strong>Lloyd’s K-Means</strong> against
          <strong>Scikit-Learn</strong> analytical, L-BFGS, and <code>k-means++</code> solvers over a live Python FastAPI
          microservice. Inject custom points directly on the plane and scrub every step of convergence at 60fps.
        </p>
      </div>

      <!-- 4-Model Switcher (Design System BaseTabs) -->
      <div class="mode-switcher">
        <ClientOnly>
          <base-tabs
            :tabs="modeTabsJson"
            :active-tab="activeModeIndex"
            @change="onModeTabChange"
          ></base-tabs>
        </ClientOnly>
      </div>
    </header>

    <!-- Alerts: Divergence, Validation, or API Errors -->
    <ClientOnly>
      <div v-if="trainResult?.diverged" class="alert-banner">
        <base-alert
          variant="warning"
          title="Gradient Descent Diverged / Overshot Stability Bound"
          :message="`At η = ${learningRate.toFixed(2)}, parameter updates exceeded the local curvature threshold, causing the optimizer to overshoot across ${completedStepTotal} epochs.`"
        >
          <div slot="actions">
            <base-button variant="outline" @click="applySafeLearningRate">
              Auto-Tune Learning Rate &amp; Retrain
            </base-button>
          </div>
        </base-alert>
      </div>

      <div v-if="apiError" class="alert-banner">
        <base-alert
          variant="error"
          title="FastAPI Training Request Error"
          :message="apiError"
        ></base-alert>
      </div>

      <div v-else-if="validationMessage" class="alert-banner">
        <base-alert
          variant="info"
          title="Awaiting Data Points"
          :message="validationMessage"
        ></base-alert>
      </div>
    </ClientOnly>

    <!-- Main 2-Column Engineering Grid -->
    <div class="workbench-grid">
      <!-- LEFT COLUMN: 2D Canvas + Timeline Scrubber + Live Telemetry -->
      <section class="visual-column" aria-label="Interactive feature space and epoch timeline">
        <div class="panel canvas-panel">
          <div class="panel-toolbar">
            <div class="toolbar-group">
              <span class="panel-eyebrow">// FEATURE SPACE [-1, 1]²</span>
              <ClientOnly>
                <base-badge variant="neutral" size="sm">
                  {{ points.length }} pts
                </base-badge>
              </ClientOnly>
            </div>

            <!-- Class selector for Logistic & 2-Layer MLP modes (Design System BaseChip) -->
            <div
              v-if="isClassification"
              class="class-picker"
              role="group"
              aria-label="Point class to add on click"
            >
              <ClientOnly>
                <base-chip
                  :label="`+ Class 0 (${classCounts.c0})`"
                  clickable="true"
                  :active="activeClass === 0 || undefined"
                  @click="onClassChipClick($event, 0)"
                ></base-chip>
                <base-chip
                  :label="`+ Class 1 (${classCounts.c1})`"
                  clickable="true"
                  :active="activeClass === 1 || undefined"
                  @click="onClassChipClick($event, 1)"
                ></base-chip>
              </ClientOnly>
            </div>

            <div class="coord-readout">
              <template v-if="hoverCoord">
                x: {{ hoverCoord.x.toFixed(2) }}, y: {{ hoverCoord.y.toFixed(2) }}
              </template>
              <template v-else>
                Click grid to add point
              </template>
            </div>
          </div>

          <div class="canvas-stage">
            <canvas
              ref="mainCanvasRef"
              class="main-canvas"
              aria-label="Interactive 2D machine learning feature space canvas. Click to add data points."
              @click="handleMainCanvasClick"
              @mousemove="handleMainCanvasMove"
              @mouseleave="handleMainCanvasLeave"
            ></canvas>
          </div>

          <!-- Canvas Legend -->
          <div class="canvas-legend">
            <span v-if="mode !== 'kmeans'" class="legend-item">
              <span class="legend-line gd"></span>
              {{ mode === 'mlp' ? 'NumPy MLP Contour (p = 0.5)' : 'NumPy Gradient Descent' }}
            </span>
            <span v-else class="legend-item">
              <span class="legend-centroid"></span>
              NumPy Lloyd Centroids &amp; Voronoi
            </span>

            <span v-if="showSklearn" class="legend-item">
              <span class="legend-line sk"></span>
              Scikit-Learn Reference
            </span>

            <span v-if="mode === 'linear' && showResiduals" class="legend-item">
              <span class="legend-line res"></span>
              Residuals (y − ŷ)
            </span>

            <span v-if="isClassification" class="legend-item">
              <span class="legend-gradient"></span>
              P(y = 1 | x) Field
            </span>

            <span v-if="mode === 'mlp' && showHiddenPlanes" class="legend-item">
              <span class="legend-line hidden-plane"></span>
              Hidden tanh Hyperplanes
            </span>

            <span v-if="mode === 'kmeans' && showCentroidTrails" class="legend-item">
              <span class="legend-line res"></span>
              Centroid Migration Path
            </span>
          </div>
        </div>

        <!-- Playback & Scrub Timeline Panel -->
        <div class="panel timeline-panel">
          <div class="timeline-controls">
            <div class="transport-buttons">
              <ClientOnly>
                <base-button
                  variant="ghost"
                  size="sm"
                  title="Reset to Step 0"
                  aria-label="Reset to Step 0"
                  :disabled="totalFrames <= 1 || undefined"
                  @click="resetPlayback"
                >
                  ⏮
                </base-button>
                <base-button
                  variant="ghost"
                  size="sm"
                  title="Previous frame"
                  aria-label="Step backward one frame"
                  :disabled="totalFrames <= 1 || currentFrameIndex <= 0 || undefined"
                  @click="stepFrame(-1)"
                >
                  ◀
                </base-button>
                <base-button
                  variant="primary"
                  size="sm"
                  :disabled="totalFrames <= 1 || undefined"
                  :aria-label="isPlaying ? 'Pause trajectory playback' : 'Play trajectory playback'"
                  @click="togglePlayback"
                >
                  {{ isPlaying ? '❚❚ Pause' : '▶ Play' }}
                </base-button>
                <base-button
                  variant="ghost"
                  size="sm"
                  title="Next frame"
                  aria-label="Step forward one frame"
                  :disabled="totalFrames <= 1 || currentFrameIndex >= totalFrames - 1 || undefined"
                  @click="stepFrame(1)"
                >
                  ▶
                </base-button>
                <base-button
                  variant="outline"
                  size="sm"
                  title="Toggle playback speed"
                  @click="cycleSpeed"
                >
                  {{ playbackSpeed }}x
                </base-button>
              </ClientOnly>
            </div>

            <div class="epoch-counter">
              <span class="counter-label">{{ mode === 'kmeans' ? 'ITERATION' : 'EPOCH' }}</span>
              <span class="counter-value">
                {{ currentStepNumber }}
                <span class="counter-total">/ {{ completedStepTotal }}</span>
              </span>
            </div>
          </div>

          <div class="scrubber-row">
            <ClientOnly>
              <base-slider
                :value="currentFrameIndex"
                min="0"
                :max="Math.max(1, totalFrames - 1)"
                step="1"
                show-value="false"
                :disabled="totalFrames <= 1 ? 'true' : 'false'"
                aria-label="Scrub optimization timeline"
                @input="onTimelineSliderInput"
              ></base-slider>
              <base-progress :value="progressPercent"></base-progress>
            </ClientOnly>
          </div>
        </div>

        <!-- Live Telemetry Readout Cards -->
        <div class="metrics-grid" aria-label="Live training metrics">
          <div class="metric-card">
            <span class="metric-label">{{ mode === 'kmeans' ? 'Lloyd Step' : 'Epoch Step' }}</span>
            <strong class="metric-value cyan">
              {{ currentFrame ? currentStepNumber : '—' }}
            </strong>
            <span class="metric-sub">
              {{ totalFrames }} sampled frames
            </span>
          </div>

          <div class="metric-card">
            <span class="metric-label">{{ metricLossLabel }}</span>
            <strong :class="['metric-value', trainResult?.diverged ? 'orange' : '']">
              {{ currentLossOrInertia !== null ? currentLossOrInertia.toFixed(mode === 'kmeans' ? 4 : 5) : '—' }}
            </strong>
            <span class="metric-sub">
              Sklearn Δ: <span class="emerald">{{ sklearnDeltaLoss }}</span>
            </span>
          </div>

          <div class="metric-card metric-wide">
            <span class="metric-label">{{ mode === 'kmeans' ? 'Partition Topology' : 'Model Parameters' }}</span>
            <strong class="metric-value mono-sm">
              {{ formattedWeights }}
            </strong>
            <span class="metric-sub emerald">
              {{ formattedSklearnWeights }}
            </span>
          </div>

          <div class="metric-card">
            <span class="metric-label">{{ isClassification ? 'Accuracy' : 'Convergence' }}</span>
            <strong class="metric-value emerald">
              <template v-if="isClassification">
                {{ currentAccuracyText }}
              </template>
              <template v-else-if="mode === 'kmeans' && trainResult">
                {{ trainResult.converged ? 'Converged' : 'Stepping' }}
              </template>
              <template v-else-if="trainResult">
                {{ trainResult.diverged ? 'Diverged' : 'Stable' }}
              </template>
              <template v-else>—</template>
            </strong>
            <span class="metric-sub">
              <template v-if="isClassification">Decision threshold p ≥ 0.5</template>
              <template v-else-if="mode === 'kmeans'">K = {{ kClusters }} Voronoi cells</template>
              <template v-else>η = {{ learningRate.toFixed(2) }}</template>
            </span>
          </div>
        </div>
      </section>

      <!-- RIGHT COLUMN: Dataset Controls + Hyperparameters (<base-slider>) + Loss/Inertia Curve -->
      <aside class="control-column" aria-label="Dataset and hyperparameter controls">
        <!-- Dataset Panel -->
        <div class="panel control-panel">
          <div class="panel-toolbar">
            <span class="panel-eyebrow">// SYNTHETIC DATASET</span>
            <span class="seed-tag">seed={{ seed }}</span>
          </div>

          <div class="panel-body">
            <ClientOnly>
              <base-select
                label="Preset Distribution"
                :value="selectedPreset"
                :options="presetOptionsJson"
                @change="onPresetSelectChange"
              ></base-select>
            </ClientOnly>

            <div class="dataset-actions">
              <ClientOnly>
                <base-button variant="outline" size="sm" @click="handleReseed">
                  Reseed
                </base-button>
                <base-button
                  variant="ghost"
                  size="sm"
                  :disabled="points.length === 0 || undefined"
                  @click="handleUndoPoint"
                >
                  Undo Pt
                </base-button>
                <base-button
                  variant="ghost"
                  size="sm"
                  :disabled="points.length === 0 || undefined"
                  @click="handleClearPoints"
                >
                  Clear
                </base-button>
              </ClientOnly>
            </div>
          </div>
        </div>

        <!-- Hyperparameters Panel (100% Design System Web Components!) -->
        <div class="panel control-panel">
          <div class="panel-toolbar">
            <span class="panel-eyebrow">// HYPERPARAMETERS</span>
            <ClientOnly>
              <base-badge :variant="trainResult?.diverged ? 'warning' : 'primary'" size="sm">
                {{ optimizerBadgeText }}
              </base-badge>
            </ClientOnly>
          </div>

          <div class="panel-body">
            <!-- Gradient-based modes: Learning Rate + Epochs (+ Hidden Units for MLP) -->
            <template v-if="mode !== 'kmeans'">
              <div class="slider-field">
                <ClientOnly>
                  <base-slider
                    label="Learning Rate (η)"
                    :value="learningRate"
                    :min="lrRange.min"
                    :max="lrRange.max"
                    :step="lrRange.step"
                    decimals="2"
                    @input="onLrSliderInput"
                  ></base-slider>
                </ClientOnly>

                <div class="quick-pills" aria-label="Learning rate quick presets">
                  <ClientOnly>
                    <base-chip
                      v-for="preset in lrQuickPresets"
                      :key="preset.label"
                      :label="preset.label"
                      clickable="true"
                      :active="Math.abs(learningRate - preset.value) < 0.005 || undefined"
                      @click="onQuickLrChipClick($event, preset.value)"
                    ></base-chip>
                  </ClientOnly>
                </div>
              </div>

              <div v-if="mode === 'mlp'" class="slider-field">
                <ClientOnly>
                  <base-slider
                    label="Hidden Layer Units (H)"
                    variant="secondary"
                    :value="hiddenUnits"
                    min="2"
                    max="16"
                    step="1"
                    decimals="0"
                    unit=" tanh"
                    @input="onHiddenUnitsInput"
                    @change="onHiddenUnitsChange"
                  ></base-slider>
                </ClientOnly>
              </div>

              <div class="slider-field">
                <ClientOnly>
                  <base-slider
                    label="Epochs"
                    :value="epochs"
                    :min="epochRange.min"
                    :max="epochRange.max"
                    :step="epochRange.step"
                    decimals="0"
                    @input="onEpochsSliderInput"
                  ></base-slider>
                </ClientOnly>
              </div>
            </template>

            <!-- K-Means mode: K Clusters + Max Iterations + Seeding Strategy -->
            <template v-else>
              <div class="slider-field">
                <ClientOnly>
                  <base-slider
                    label="Clusters (K)"
                    variant="secondary"
                    :value="kClusters"
                    min="2"
                    max="6"
                    step="1"
                    decimals="0"
                    unit=" clusters"
                    @input="onKClustersInput"
                    @change="onKClustersChange"
                  ></base-slider>
                </ClientOnly>
              </div>

              <div class="slider-field">
                <ClientOnly>
                  <base-slider
                    label="Max Lloyd Iterations"
                    :value="kmeansMaxIters"
                    min="5"
                    max="40"
                    step="1"
                    decimals="0"
                    @input="onKmeansMaxItersInput"
                  ></base-slider>
                </ClientOnly>
              </div>

              <div class="slider-field">
                <span class="field-caption">Centroid Seeding Strategy</span>
                <div class="quick-pills" role="group" aria-label="K-Means seeding strategy">
                  <ClientOnly>
                    <base-chip
                      label="k-means++ (D² Weighted)"
                      clickable="true"
                      :active="kmeansInit === 'kmeans++' || undefined"
                      @click="onKmeansInitChipClick($event, 'kmeans++')"
                    ></base-chip>
                    <base-chip
                      label="Uniform Random"
                      clickable="true"
                      :active="kmeansInit === 'random' || undefined"
                      @click="onKmeansInitChipClick($event, 'random')"
                    ></base-chip>
                  </ClientOnly>
                </div>
              </div>
            </template>

            <!-- Toggles -->
            <div class="toggles-stack">
              <ClientOnly>
                <base-toggle
                  label="Show Scikit-Learn Reference"
                  :description="
                    mode === 'kmeans'
                      ? 'Overlay multi-init sklearn.cluster.KMeans centroids in dashed emerald.'
                      : mode === 'mlp'
                        ? 'Overlay L-BFGS MLPClassifier non-linear boundary in dashed emerald.'
                        : 'Overlay exact OLS / L-BFGS optimum in dashed emerald.'
                  "
                  size="sm"
                  :checked="showSklearn ? 'true' : 'false'"
                  @change="onSklearnToggle"
                ></base-toggle>

                <base-toggle
                  v-if="mode === 'linear'"
                  label="Show Residuals"
                  description="Render vertical error vectors (yᵢ − ŷᵢ) minimized by MSE."
                  size="sm"
                  :checked="showResiduals ? 'true' : 'false'"
                  @change="onResidualsToggle"
                ></base-toggle>

                <base-toggle
                  v-if="mode === 'mlp'"
                  label="Show Hidden Neuron Hyperplanes"
                  description="Reveal the H linear tanh folds (W₁·x + b₁ = 0) composing the curved boundary."
                  size="sm"
                  :checked="showHiddenPlanes ? 'true' : 'false'"
                  @change="onHiddenPlanesToggle"
                ></base-toggle>

                <base-toggle
                  v-if="mode === 'kmeans'"
                  label="Show Centroid Migration Trails"
                  description="Trace centroid coordinate descent paths from seeding to Voronoi equilibrium."
                  size="sm"
                  :checked="showCentroidTrails ? 'true' : 'false'"
                  @change="onCentroidTrailsToggle"
                ></base-toggle>
              </ClientOnly>
            </div>

            <!-- Primary Train CTA -->
            <div class="train-cta">
              <ClientOnly>
                <base-button
                  variant="primary"
                  :disabled="!canTrain || isTraining || undefined"
                  @click="runTraining({ autoplay: true })"
                >
                  {{
                    isTraining
                      ? 'Running on FastAPI...'
                      : mode === 'kmeans'
                        ? '⚡ Cluster & Animate Voronoi'
                        : '⚡ Train & Replay Trajectory'
                  }}
                </base-button>
              </ClientOnly>
            </div>
          </div>
        </div>

        <!-- Live Loss / Inertia Curve Panel -->
        <div class="panel loss-panel">
          <div class="panel-toolbar">
            <span class="panel-eyebrow">// {{ lossPanelTitle }}</span>
            <span class="scrub-hint">Drag to scrub</span>
          </div>
          <div class="loss-stage">
            <canvas
              ref="lossCanvasRef"
              class="loss-canvas"
              aria-label="Optimization curve across steps. Click or drag to scrub timeline."
              @pointerdown="onLossPointerDown"
              @pointermove="onLossPointerMove"
              @pointerup="onLossPointerUp"
              @pointercancel="onLossPointerUp"
            ></canvas>
          </div>
        </div>
      </aside>
    </div>

    <!-- Dynamic Under-the-Hood Mathematical Architecture (All 4 Modes) -->
    <section class="architecture-section" aria-label="Mathematical implementation details">
      <div class="arch-header">
        <span class="eyebrow">// MATHEMATICAL ARCHITECTURE</span>
        <h2>From-Scratch NumPy vs. Scikit-Learn</h2>
      </div>

      <div class="arch-grid">
        <ClientOnly>
          <!-- Card 1: Pure NumPy First-Principles Engine -->
          <base-card variant="outlined" padding="md">
            <h3 slot="header" class="arch-card-title cyan">
              <template v-if="mode === 'linear'">1. Manual Batch Gradient Descent (MSE)</template>
              <template v-else-if="mode === 'logistic'">1. Manual Batch Gradient Descent (2D BCE)</template>
              <template v-else-if="mode === 'mlp'">1. Manual 2-Layer Backpropagation (tanh → σ)</template>
              <template v-else>1. Manual Lloyd’s Algorithm &amp; Voronoi Partitioning</template>
            </h3>

            <p v-if="mode === 'linear'" class="arch-copy">
              Starting from <code>(w, b) = (0, 0)</code>, each epoch evaluates predictions
              <code>ŷ = w·x + b</code> across all <code>N</code> points and steps opposite the exact analytical MSE gradient:
            </p>
            <p v-else-if="mode === 'logistic'" class="arch-copy">
              Starting from <code>(w₁, w₂, b) = (0, 0, 0)</code>, each epoch maps 2D coordinates through a single linear hyperplane and sigmoid
              <code>p = σ(z)</code>—which can only carve straight boundaries (watch it stall around ~50% on XOR or Circles!):
            </p>
            <p v-else-if="mode === 'mlp'" class="arch-copy">
              Our pure-NumPy network projects <code>X ∈ ℝᴺˣ²</code> into <code>H = {{ hiddenUnits }}</code> non-linear
              <code>tanh</code> hidden units before an output sigmoid, propagating Binary Cross-Entropy gradients backward via the chain rule:
            </p>
            <p v-else class="arch-copy">
              Lloyd’s alternating coordinate descent minimizes Within-Cluster Sum of Squares (Inertia <code>J</code>) by alternating exact Euclidean Voronoi assignments with cluster center-of-mass updates:
            </p>

            <pre v-if="mode === 'linear'" class="formula-code"><code>L(w, b) = (1/N) Σ (w·xᵢ + b − yᵢ)²
∂L/∂w   = (2/N) Σ (ŷᵢ − yᵢ)·xᵢ
∂L/∂b   = (2/N) Σ (ŷᵢ − yᵢ)</code></pre>
            <pre v-else-if="mode === 'logistic'" class="formula-code"><code>zᵢ = w₁·xᵢ + w₂·yᵢ + b,   pᵢ = σ(zᵢ)
L  = (1/N) Σ [log(1 + eᶻᵢ) − yᵢ·zᵢ]
∇w = (1/N) Xᵀ(p − y),   ∂L/∂b = (1/N) Σ (pᵢ − yᵢ)</code></pre>
            <pre v-else-if="mode === 'mlp'" class="formula-code"><code>A₁ = tanh(X·W₁ + b₁),   P = σ(A₁·W₂ + b₂)
dZ₂ = (P − Y) / N,      dW₂ = A₁ᵀ·dZ₂
dZ₁ = (dZ₂·W₂ᵀ) ⊙ (1 − A₁²),  dW₁ = Xᵀ·dZ₁</code></pre>
            <pre v-else class="formula-code"><code>J(C, μ) = Σᵢ ‖xᵢ − μ_cᵢ‖₂²   (WCSS Inertia)
E-Step: cᵢ ← argmin_k ‖xᵢ − μₖ‖₂²
M-Step: μₖ ← (1 / |Sₖ|) Σ_{i ∈ Sₖ} xᵢ</code></pre>
          </base-card>

          <!-- Card 2: Scikit-Learn Benchmark Solver -->
          <base-card variant="outlined" padding="md">
            <h3 slot="header" class="arch-card-title emerald">
              <template v-if="mode === 'linear'">2. Scikit-Learn OLS Closed-Form Benchmark</template>
              <template v-else-if="mode === 'logistic'">2. Scikit-Learn L-BFGS Reference Benchmark</template>
              <template v-else-if="mode === 'mlp'">2. Scikit-Learn MLPClassifier (Quasi-Newton L-BFGS)</template>
              <template v-else>2. Scikit-Learn KMeans (Multi-Init k-means++)</template>
            </h3>

            <p v-if="mode === 'linear'" class="arch-copy">
              <code>sklearn.linear_model.LinearRegression</code> solves the normal equations directly via singular value decomposition (SVD) in one analytical shot—giving us the exact global minimum floor to verify convergence.
            </p>
            <p v-else-if="mode === 'logistic'" class="arch-copy">
              <code>sklearn.linear_model.LogisticRegression(C=100)</code> uses second-order quasi-Newton (L-BFGS) curvature approximations, yet shares the exact same linear hypothesis class limitation on non-linear manifolds.
            </p>
            <p v-else-if="mode === 'mlp'" class="arch-copy">
              <code>sklearn.neural_network.MLPClassifier</code> solves the identical <code>2 → {{ hiddenUnits }} → 1</code>
              <code>tanh</code> topology using inverse-Hessian L-BFGS updates while the browser evaluates streamed weight matrices via Marching Squares at 60fps.
            </p>
            <p v-else class="arch-copy">
              <code>sklearn.cluster.KMeans(n_init=10)</code> runs ten independent Arthur-Vassilvitskii <code>D²</code>-weighted seedings and retains the lowest-inertia Voronoi equilibrium to guard against suboptimal local minima.
            </p>

            <pre v-if="mode === 'linear'" class="formula-code"><code>θ* = argmin ‖Xθ − y‖₂² = X⁺y   (LAPACK SVD)
Stability condition: 0 &lt; η &lt; 2 / λ_max(2/N · XᵀX)</code></pre>
            <pre v-else-if="mode === 'logistic'" class="formula-code"><code>Linear Boundary: w₁·x + w₂·y + b = 0  (p = 0.5)
Convex Hessian: H = (1/N) Xᵀ diag(pᵢ(1 − pᵢ)) X ⪰ 0</code></pre>
            <pre v-else-if="mode === 'mlp'" class="formula-code"><code>Non-Linear Manifold: W₂ᵀ tanh(W₁·x + b₁) + b₂ = 0
Universal Approximation: H ≥ 3 folds closed 2D regions</code></pre>
            <pre v-else class="formula-code"><code>k-means++ Seeding: P(μₘ = xᵢ) = D(xᵢ)² / Σⱼ D(xⱼ)²
Monotonic Descent: J(t + 1) ≤ J(t) every half-step</code></pre>
          </base-card>
        </ClientOnly>
      </div>
    </section>
  </div>
</template>
<style scoped>
.ml-workbench {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

/* Header */
.workbench-header {
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.header-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.header-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.eyebrow {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
  text-transform: uppercase;
}

.header-body h1 {
  margin: 0 0 var(--space-2) 0;
  font-size: clamp(1.85rem, 3.2vw, 2.5rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--text-main);
}

.subtitle {
  margin: 0;
  max-width: 78ch;
  font-size: 0.96rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.subtitle strong {
  color: var(--text-main);
  font-weight: 600;
}

.subtitle code {
  font-family: var(--font-mono);
  font-size: 0.84rem;
  color: var(--brand-primary);
  background: var(--code-bg);
  padding: 0.1rem 0.36rem;
  border-radius: 4px;
}

/* 4-Model Switcher (hosts <base-tabs>) */
.mode-switcher {
  width: 100%;
  overflow-x: auto;
  padding-top: var(--space-1);
}

.mode-switcher base-tabs {
  display: block;
  min-width: max-content;
}

.alert-banner {
  width: 100%;
}

/* Main Grid */
.workbench-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.32fr) minmax(330px, 0.92fr);
  gap: var(--space-4);
  align-items: start;
}

.visual-column,
.control-column {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  min-width: 0;
}

/* Shared Obsidian Panels */
.panel {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  overflow: hidden;
}

.panel-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-2);
  padding: 0.62rem var(--space-3);
  background: var(--code-bg);
  border-bottom: 1px solid var(--border-color);
}

.toolbar-group {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.panel-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.71rem;
  font-weight: 600;
  letter-spacing: 0.07em;
  color: var(--brand-secondary);
  text-transform: uppercase;
}

.panel-body {
  padding: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.class-picker {
  display: inline-flex;
  gap: 0.35rem;
}

.coord-readout {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-subtle);
  font-variant-numeric: tabular-nums;
}

/* Main 2D Canvas */
.canvas-stage {
  width: 100%;
  aspect-ratio: 16 / 11.5;
  min-height: 360px;
  background: #0c0f15;
}

.main-canvas {
  display: block;
  width: 100%;
  height: 100%;
  cursor: crosshair;
}

.canvas-legend {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  padding: 0.55rem var(--space-3);
  background: var(--code-bg);
  border-top: 1px solid var(--border-subtle);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-muted);
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}

.legend-line {
  display: inline-block;
  width: 18px;
  height: 0;
}

.legend-line.gd {
  border-top: 2.5px solid var(--brand-primary);
}

.legend-line.sk {
  border-top: 2.5px dashed var(--status-success);
}

.legend-line.res {
  border-top: 2px dashed var(--brand-secondary);
}

.legend-line.hidden-plane {
  border-top: 1.5px dashed rgba(86, 204, 242, 0.65);
}

.legend-centroid {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: 2.5px solid var(--brand-primary);
  background: #090b0f;
}

.legend-gradient {
  display: inline-block;
  width: 22px;
  height: 8px;
  border-radius: 3px;
  background: linear-gradient(90deg, #56ccf2 0%, #151a23 50%, #f97316 100%);
  border: 1px solid var(--border-strong);
}

/* Timeline Scrubber Panel */
.timeline-panel {
  padding: 0.85rem var(--space-3);
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.timeline-controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.transport-buttons {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.epoch-counter {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

.counter-label {
  font-size: 0.68rem;
  letter-spacing: 0.08em;
  color: var(--text-subtle);
}

.counter-value {
  font-size: 0.98rem;
  font-weight: 700;
  color: var(--brand-primary);
}

.counter-total {
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--text-muted);
}

.scrubber-row {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

/* Telemetry Stat Cards */
.metrics-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.65rem;
}

.metric-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 0.75rem 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  min-width: 0;
}

.metric-label {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-subtle);
}

.metric-value {
  font-family: var(--font-mono);
  font-size: 1.02rem;
  font-weight: 700;
  color: var(--text-main);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.metric-value.mono-sm {
  font-size: 0.78rem;
}

.metric-value.cyan {
  color: var(--brand-primary);
}

.metric-value.orange {
  color: var(--brand-secondary);
}

.metric-value.emerald,
.emerald {
  color: var(--status-success);
}

.metric-sub {
  font-family: var(--font-mono);
  font-size: 0.69rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Right Column Controls */
.seed-tag,
.scrub-hint {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--text-subtle);
}

.dataset-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.slider-field {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.field-caption {
  font-size: 0.84rem;
  font-weight: 500;
  color: var(--text-main);
}

.quick-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin-top: 0.15rem;
}

.toggles-stack {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding-top: 0.35rem;
  border-top: 1px solid var(--border-subtle);
}

.train-cta {
  display: flex;
  padding-top: 0.25rem;
}

.train-cta base-button {
  width: 100%;
}

/* Loss / Inertia Curve Canvas */
.loss-stage {
  width: 100%;
  height: 195px;
  background: #0c0f15;
}

.loss-canvas {
  display: block;
  width: 100%;
  height: 100%;
  cursor: ew-resize;
  touch-action: none;
}

/* Mathematical Architecture Section */
.architecture-section {
  margin-top: var(--space-4);
  padding-top: var(--space-6);
  border-top: 1px solid var(--border-color);
}

.arch-header {
  margin-bottom: var(--space-4);
}

.arch-header h2 {
  margin: var(--space-1) 0 0 0;
  font-size: 1.45rem;
  font-weight: 700;
}

.arch-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}

.arch-grid base-card {
  display: block;
  height: 100%;
  min-width: 0;
}

.arch-card-title {
  margin: 0;
  font-size: 1.02rem;
  font-weight: 600;
  color: var(--text-main);
}

.arch-card-title.cyan {
  color: var(--brand-primary);
}

.arch-card-title.emerald {
  color: var(--status-success);
}

.arch-copy {
  margin: 0 0 var(--space-3) 0;
  font-size: 0.9rem;
  color: var(--text-muted);
  line-height: 1.6;
}

.arch-copy code {
  font-size: 0.82rem;
  color: var(--brand-primary);
  background: var(--code-bg);
  padding: 0.1rem 0.35rem;
  border-radius: 4px;
}

.formula-code {
  margin: auto 0 0 0;
  padding: 0.85rem 1rem;
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  font-family: var(--font-mono);
  font-size: 0.78rem;
  line-height: 1.55;
  color: var(--text-main);
  overflow-x: auto;
}

.formula-code code {
  background: transparent;
  padding: 0;
  color: inherit;
}

@media (max-width: 1024px) {
  .workbench-grid {
    grid-template-columns: 1fr;
  }

  .metrics-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .header-top {
    flex-direction: column;
    align-items: flex-start;
  }

  .metrics-grid,
  .arch-grid {
    /* minmax(0, …), not bare 1fr (= minmax(auto, 1fr)): otherwise the track
       floors at the cards' min-content — the long <pre> lines — and the
       grid overflows narrow viewports instead of wrapping. */
    grid-template-columns: minmax(0, 1fr);
  }

  .canvas-stage {
    aspect-ratio: 1 / 1;
    min-height: 300px;
  }
}
</style>
