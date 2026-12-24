<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

useSeoMeta({
  title: 'Rust/Wasm Physics Lab & Linear Memory Benchmark — Polyglot Lab',
  description:
    'Real-time 2D spatial-hashed flocking & gravity simulation sharing zero-copy WebAssembly linear memory with HTML5 Canvas, benchmarked live against pure JavaScript.',
})

type EngineKind = 'wasm' | 'js'
type PointerTool = 'attract' | 'repel'

interface WasmSimulationInstance {
  particles_ptr(): number
  particles_len(): number
  count(): number
  grid_density_ptr(): number
  grid_cols(): number
  grid_rows(): number
  cell_size(): number
  sim_memory_bytes(): number
  set_pointer(x: number, y: number, mode: number, radius: number, strength: number): void
  clear_pointer(): void
  resize_world(width: number, height: number): void
  set_count(newCount: number): void
  set_preset(preset: number, reinitialize: boolean): void
  reset(seed: number): void
  load_state(snapshot: Float32Array): void
  trigger_pulse(x: number, y: number, impulse: number): void
  step(dt: number): void
  free?: () => void
}

interface WasmLabModule {
  default: (input?: { module_or_path: string } | string) => Promise<{ memory?: WebAssembly.Memory }>
  Simulation: new (
    count: number,
    width: number,
    height: number,
    preset: number,
    seed: number
  ) => WasmSimulationInstance
  wasm_memory?: () => WebAssembly.Memory
}

interface PresetConfig {
  id: number
  key: string
  label: string
  perceptionR: number
  sepR: number
  sepW: number
  aliW: number
  cohW: number
  minSpeed: number
  maxSpeed: number
  drag: number
  haloV0Sq: number
  haloCoreSq: number
  centralSwirl: number
  jetShear: number
  thermalWave: number
  wrapX: boolean
}

interface JsParticle {
  x: number
  y: number
  vx: number
  vy: number
}

interface StepHistorySample {
  ms: number
  engine: EngineKind
}

const STRIDE = 4
const CELL_SIZE = 26.0
const MAX_PER_CELL = 10
const MAX_NEIGHBORS = 42
const SUBSTEPS = 2
const MAX_PARTICLES = 20_000
const COLOR_TIERS = 16
const HISTORY_LEN = 120

const PARTICLE_COUNTS = [500, 2500, 5000, 10000, 15000] as const

const PRESETS: readonly PresetConfig[] = [
  {
    id: 0,
    key: 'boids',
    label: 'Boids Murmuration (Emergent 3-Rule Flocking)',
    perceptionR: 26.0,
    sepR: 12.5,
    sepW: 155.0,
    aliW: 3.5,
    cohW: 2.4,
    minSpeed: 58.0,
    maxSpeed: 195.0,
    drag: 0.996,
    haloV0Sq: 0.0,
    haloCoreSq: 1.0,
    centralSwirl: 0.0,
    jetShear: 0.0,
    thermalWave: 0.0,
    wrapX: false,
  },
  {
    id: 1,
    key: 'galaxy',
    label: 'Galactic Accretion Vortex (Orbital Gravity Well)',
    perceptionR: 24.0,
    sepR: 10.5,
    sepW: 120.0,
    aliW: 1.25,
    cohW: 0.65,
    minSpeed: 36.0,
    maxSpeed: 255.0,
    drag: 0.9985,
    haloV0Sq: 150.0 * 150.0,
    haloCoreSq: 56.0 * 56.0,
    centralSwirl: 32.0,
    jetShear: 0.0,
    thermalWave: 0.0,
    wrapX: false,
  },
  {
    id: 2,
    key: 'plasma',
    label: 'Plasma Repulsion Lattice (Electrostatic Crystal)',
    perceptionR: 26.0,
    sepR: 20.0,
    sepW: 260.0,
    aliW: 1.9,
    cohW: 0.75,
    minSpeed: 10.0,
    maxSpeed: 195.0,
    drag: 0.968,
    haloV0Sq: 42.0 * 42.0,
    haloCoreSq: 90.0 * 90.0,
    centralSwirl: 10.0,
    jetShear: 0.0,
    thermalWave: 28.0,
    wrapX: false,
  },
  {
    id: 3,
    key: 'collider',
    label: 'Kelvin-Helmholtz Collider (Counter-Shear Jets)',
    perceptionR: 25.0,
    sepR: 11.5,
    sepW: 165.0,
    aliW: 2.9,
    cohW: 1.35,
    minSpeed: 52.0,
    maxSpeed: 235.0,
    drag: 0.994,
    haloV0Sq: 0.0,
    haloCoreSq: 1.0,
    centralSwirl: 0.0,
    jetShear: 175.0,
    thermalWave: 0.0,
    wrapX: true,
  },
]

// 16-tier velocity color ramp: Deep Cyan -> Bright Cyan -> Emerald -> Amber -> Fiery Orange -> White-Hot
const VELOCITY_PALETTE: readonly string[] = [
  '#1e90c8',
  '#2db3e6',
  '#45c5f0',
  '#56ccf2',
  '#47d1d8',
  '#3ad5b8',
  '#34d399',
  '#52d681',
  '#84d363',
  '#bcd04a',
  '#eab839',
  '#f79c29',
  '#fb8822',
  '#f97316',
  '#fd9a54',
  '#fff1e0',
]

/**
 * Pure JavaScript twin of `projects/wasm-lab/src/lib.rs`.
 * Implements the exact same O(N) uniform spatial hash grid, bounded 3x3 neighborhood
 * physics, substeps, and boundary conditions using idiomatic JS heap objects & bucket arrays.
 */
class PureJsSimulation {
  count: number
  width: number
  height: number
  presetId: number
  seed: number
  simTime = 0

  particles: JsParticle[] = []
  nextParticles: JsParticle[] = []
  renderBuffer: Float32Array

  gridCols = 1
  gridRows = 1
  cellCounts: Uint16Array = new Uint16Array(1)

  pointerX = 0
  pointerY = 0
  pointerMode = 0
  pointerRadius = 220
  pointerStrength = 1.0

  constructor(count: number, width: number, height: number, presetId: number, seed: number) {
    this.count = Math.max(1, Math.min(MAX_PARTICLES, count))
    this.width = Math.max(120, width)
    this.height = Math.max(120, height)
    this.presetId = Math.min(3, Math.max(0, presetId))
    this.seed = seed >>> 0
    this.renderBuffer = new Float32Array(this.count * STRIDE)
    this.syncGridDimensions()
    this.seedParticles(this.seed)
  }

  private makeRng(seed: number) {
    let state = seed >>> 0 || 0x9e3779b9
    const nextU32 = () => {
      let x = state >>> 0
      x ^= (x << 13) >>> 0
      x ^= x >>> 17
      x ^= (x << 5) >>> 0
      state = x >>> 0
      return Math.imul(x, 0x85ebca6b) >>> 0
    }
    const nextF32 = () => (nextU32() >>> 8) / 16777216.0
    const range = (min: number, max: number) => min + (max - min) * nextF32()
    return { nextF32, range }
  }

  private syncGridDimensions() {
    this.gridCols = Math.max(1, Math.ceil(this.width / CELL_SIZE))
    this.gridRows = Math.max(1, Math.ceil(this.height / CELL_SIZE))
    const total = this.gridCols * this.gridRows
    if (this.cellCounts.length !== total) {
      this.cellCounts = new Uint16Array(total)
    }
  }

  private initSingleParticle(i: number, rng: { nextF32: () => number; range: (a: number, b: number) => number }): JsParticle {
    const w = this.width
    const h = this.height
    const cx = w * 0.5
    const cy = h * 0.5
    const TAU = Math.PI * 2

    if (this.presetId === 1) {
      const maxR = Math.min(w, h) * 0.44
      const r = 10.0 + maxR * Math.sqrt(rng.nextF32())
      const theta = rng.range(0, TAU)
      const cosT = Math.cos(theta)
      const sinT = Math.sin(theta)
      const px = Math.min(w - 4, Math.max(4, cx + r * cosT))
      const py = Math.min(h - 4, Math.max(4, cy + r * sinT))
      const vOrb = ((150.0 * r) / Math.sqrt(r * r + 56.0 * 56.0)) * rng.range(0.92, 1.08)
      return { x: px, y: py, vx: -sinT * vOrb, vy: cosT * vOrb }
    }

    if (this.presetId === 2) {
      const px = rng.range(20, w - 20)
      const py = rng.range(20, h - 20)
      const angle = rng.range(0, TAU)
      const speed = rng.range(12, 48)
      return { x: px, y: py, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed }
    }

    if (this.presetId === 3) {
      const py = rng.range(18, h - 18)
      const px = rng.range(4, w - 4)
      const band = py / h - 0.5
      const dir = Math.abs(band) < 0.22 ? 1.0 : -1.0
      const speed = rng.range(105, 165)
      return { x: px, y: py, vx: dir * speed, vy: rng.range(-24, 24) }
    }

    const cluster = i % 5
    const anchorAngle = cluster * (TAU / 5.0) + 0.4
    const spread = Math.min(w, h) * 0.26
    const ax = cx + Math.cos(anchorAngle) * spread * 0.65
    const ay = cy + Math.sin(anchorAngle) * spread * 0.65
    const jitterR = spread * Math.sqrt(rng.nextF32())
    const jitterA = rng.range(0, TAU)
    const px = Math.min(w - 12, Math.max(12, ax + jitterR * Math.cos(jitterA)))
    const py = Math.min(h - 12, Math.max(12, ay + jitterR * Math.sin(jitterA)))
    const heading = anchorAngle + Math.PI * 0.5 + rng.range(-0.35, 0.35)
    const speed = rng.range(95, 155)
    return { x: px, y: py, vx: Math.cos(heading) * speed, vy: Math.sin(heading) * speed }
  }

  seedParticles(seed: number) {
    const rng = this.makeRng(seed)
    this.particles = new Array(this.count)
    this.nextParticles = new Array(this.count)
    for (let i = 0; i < this.count; i++) {
      const p = this.initSingleParticle(i, rng)
      this.particles[i] = p
      this.nextParticles[i] = { x: p.x, y: p.y, vx: p.vx, vy: p.vy }
    }
    this.syncRenderBuffer()
  }

  syncRenderBuffer() {
    if (this.renderBuffer.length !== this.count * STRIDE) {
      this.renderBuffer = new Float32Array(this.count * STRIDE)
    }
    const buf = this.renderBuffer
    const pts = this.particles
    for (let i = 0; i < this.count; i++) {
      const p = pts[i]!
      const base = i * STRIDE
      buf[base] = p.x
      buf[base + 1] = p.y
      buf[base + 2] = p.vx
      buf[base + 3] = p.vy
    }
  }

  loadState(snapshot: Float32Array) {
    const target = Math.max(1, Math.min(MAX_PARTICLES, Math.floor(snapshot.length / STRIDE)))
    this.count = target
    this.particles = new Array(target)
    this.nextParticles = new Array(target)
    for (let i = 0; i < target; i++) {
      const base = i * STRIDE
      const x = snapshot[base]!
      const y = snapshot[base + 1]!
      const vx = snapshot[base + 2]!
      const vy = snapshot[base + 3]!
      this.particles[i] = { x, y, vx, vy }
      this.nextParticles[i] = { x, y, vx, vy }
    }
    this.syncRenderBuffer()
  }

  setCount(newCount: number) {
    const target = Math.max(1, Math.min(MAX_PARTICLES, newCount))
    if (target === this.count) return
    const oldCount = this.count
    this.count = target
    if (target < oldCount) {
      this.particles.length = target
      this.nextParticles.length = target
    } else {
      const rng = this.makeRng((this.seed + oldCount * 7919) >>> 0)
      for (let i = oldCount; i < target; i++) {
        const p = this.initSingleParticle(i, rng)
        this.particles.push(p)
        this.nextParticles.push({ x: p.x, y: p.y, vx: p.vx, vy: p.vy })
      }
    }
    this.syncRenderBuffer()
  }

  resizeWorld(width: number, height: number) {
    const w = Math.max(120, width)
    const h = Math.max(120, height)
    if (Math.abs(w - this.width) < 0.5 && Math.abs(h - this.height) < 0.5) return
    const sx = w / this.width
    const sy = h / this.height
    this.width = w
    this.height = h
    for (let i = 0; i < this.count; i++) {
      const p = this.particles[i]!
      p.x = Math.min(w - 2, Math.max(2, p.x * sx))
      p.y = Math.min(h - 2, Math.max(2, p.y * sy))
    }
    this.syncGridDimensions()
    this.syncRenderBuffer()
  }

  setPreset(presetId: number, reinitialize: boolean) {
    this.presetId = Math.min(3, Math.max(0, presetId))
    if (reinitialize) {
      this.seedParticles(this.seed)
    }
  }

  reset(seed: number) {
    this.seed = seed >>> 0
    this.simTime = 0
    this.seedParticles(this.seed)
  }

  setPointer(x: number, y: number, mode: number, radius: number, strength: number) {
    this.pointerX = x
    this.pointerY = y
    this.pointerMode = Math.max(-1, Math.min(1, mode))
    this.pointerRadius = Math.max(24, radius)
    this.pointerStrength = Math.max(0.1, Math.min(4.0, strength))
  }

  clearPointer() {
    this.pointerMode = 0
  }

  triggerPulse(x: number, y: number, impulse: number) {
    const radius = Math.max(160, Math.min(this.width, this.height) * 0.48)
    const r2Max = radius * radius
    for (let i = 0; i < this.count; i++) {
      const p = this.particles[i]!
      const dx = p.x - x
      const dy = p.y - y
      const d2 = dx * dx + dy * dy
      if (d2 < r2Max) {
        const dist = Math.sqrt(d2 + 16.0)
        const kick = impulse * (1.0 - dist / radius)
        p.vx += (dx / dist) * kick
        p.vy += (dy / dist) * kick
      }
    }
    this.syncRenderBuffer()
  }

  step(dt: number) {
    const frameDt = Math.min(0.034, Math.max(0.002, dt))
    const subDt = frameDt / SUBSTEPS
    const params = PRESETS[this.presetId] ?? PRESETS[0]!

    for (let s = 0; s < SUBSTEPS; s++) {
      this.simTime += subDt
      this.stepOnce(subDt, params)
    }
    this.syncRenderBuffer()
  }

  private stepOnce(dt: number, params: PresetConfig) {
    const n = this.count
    const w = this.width
    const h = this.height
    const halfW = w * 0.5
    const halfH = h * 0.5
    const cols = this.gridCols
    const rows = this.gridRows
    const numCells = cols * rows
    const maxCx = cols - 1
    const maxCy = rows - 1
    const invCell = 1.0 / CELL_SIZE

    // Idiomatic JS spatial grid: dynamic bucket array of particle references per cell
    const buckets: JsParticle[][] = new Array(numCells)
    for (let c = 0; c < numCells; c++) {
      buckets[c] = []
    }
    this.cellCounts.fill(0)

    const pts = this.particles
    for (let i = 0; i < n; i++) {
      const p = pts[i]!
      let cx = Math.floor(p.x * invCell)
      let cy = Math.floor(p.y * invCell)
      if (cx < 0) cx = 0
      else if (cx > maxCx) cx = maxCx
      if (cy < 0) cy = 0
      else if (cy > maxCy) cy = maxCy
      const idx = cy * cols + cx
      buckets[idx]!.push(p)
      this.cellCounts[idx] = Math.min(65535, this.cellCounts[idx]! + 1)
    }

    const percR2 = params.perceptionR * params.perceptionR
    const sepR = params.sepR
    const sepR2 = sepR * sepR
    const invSepR = 1.0 / sepR

    const ptrMode = this.pointerMode
    const ptrX = this.pointerX
    const ptrY = this.pointerY
    const ptrR = this.pointerRadius
    const ptrStrength = this.pointerStrength

    const margin = 46.0
    const invMargin = 1.0 / margin
    const turnAccel = 420.0

    for (let i = 0; i < n; i++) {
      const selfP = pts[i]!
      const px = selfP.x
      const py = selfP.y
      let vx = selfP.vx
      let vy = selfP.vy

      let cx = Math.floor(px * invCell)
      let cy = Math.floor(py * invCell)
      if (cx < 0) cx = 0
      else if (cx > maxCx) cx = maxCx
      if (cy < 0) cy = 0
      else if (cy > maxCy) cy = maxCy

      let sepX = 0
      let sepY = 0
      let aliX = 0
      let aliY = 0
      let cohX = 0
      let cohY = 0
      let neighbors = 0

      const yStart = cy > 0 ? cy - 1 : 0
      const yEnd = cy < maxCy ? cy + 1 : maxCy
      const xStart = cx > 0 ? cx - 1 : 0
      const xEnd = cx < maxCx ? cx + 1 : maxCx

      outer: for (let nyCell = yStart; nyCell <= yEnd; nyCell++) {
        const rowOffset = nyCell * cols
        for (let nxCell = xStart; nxCell <= xEnd; nxCell++) {
          const cellBucket = buckets[rowOffset + nxCell]!
          const limit = Math.min(cellBucket.length, MAX_PER_CELL)
          for (let k = cellBucket.length - 1, visited = 0; k >= 0 && visited < limit; k--, visited++) {
            const other = cellBucket[k]!
            if (other === selfP) continue

            const dx = other.x - px
            const dy = other.y - py
            const d2 = dx * dx + dy * dy

            if (d2 > 1e-5 && d2 < percR2) {
              cohX += other.x
              cohY += other.y
              aliX += other.vx
              aliY += other.vy

              if (d2 < sepR2) {
                const d = Math.sqrt(d2)
                const factor = ((sepR - d) * invSepR) / d
                sepX -= dx * factor
                sepY -= dy * factor
              }

              neighbors++
              if (neighbors >= MAX_NEIGHBORS) {
                break outer
              }
            }
          }
        }
      }

      let ax = sepX * params.sepW
      let ay = sepY * params.sepW

      if (neighbors > 0) {
        const invN = 1.0 / neighbors
        ax += (aliX * invN - vx) * params.aliW
        ay += (aliY * invN - vy) * params.aliW
        ax += (cohX * invN - px) * params.cohW
        ay += (cohY * invN - py) * params.cohW
      }

      if (params.haloV0Sq > 0 || params.centralSwirl > 0) {
        const cdx = halfW - px
        const cdy = halfH - py
        const r2 = cdx * cdx + cdy * cdy
        const gScale = params.haloV0Sq / (r2 + params.haloCoreSq)
        ax += cdx * gScale
        ay += cdy * gScale

        if (params.centralSwirl > 0) {
          const invR = 1.0 / Math.sqrt(r2 + 64.0)
          ax += -cdy * invR * params.centralSwirl
          ay += cdx * invR * params.centralSwirl
        }
      }

      if (params.jetShear > 0) {
        const normY = py / h - 0.5
        const targetVx = Math.abs(normY) < 0.22 ? params.jetShear : -params.jetShear
        ax += (targetVx - vx) * 1.35
      }

      if (params.thermalWave > 0) {
        ax += Math.sin(py * 0.025 + this.simTime * 2.2) * params.thermalWave
        ay += Math.cos(px * 0.025 - this.simTime * 1.8) * params.thermalWave
      }

      if (ptrMode !== 0) {
        const pdx = ptrX - px
        const pdy = ptrY - py
        const pd2 = pdx * pdx + pdy * pdy

        if (ptrMode > 0) {
          const reach = ptrR * 1.65
          if (pd2 < reach * reach) {
            const dist = Math.sqrt(pd2 + 25.0)
            const falloff = 1.0 - dist / reach
            const pull = 640.0 * ptrStrength * (0.32 + 0.68 * falloff)
            const swirl = 270.0 * ptrStrength * falloff
            const invD = 1.0 / dist
            ax += (pdx * pull - pdy * swirl) * invD
            ay += (pdy * pull + pdx * swirl) * invD
          }
        } else if (pd2 < ptrR * ptrR) {
          const dist = Math.sqrt(pd2 + 12.0)
          const falloff = 1.0 - dist / ptrR
          const push = (1200.0 * ptrStrength * falloff * falloff) / dist
          ax -= pdx * push
          ay -= pdy * push
        }
      }

      if (!params.wrapX) {
        if (px < margin) ax += (margin - px) * invMargin * turnAccel
        else if (px > w - margin) ax -= (px - (w - margin)) * invMargin * turnAccel
      }
      if (py < margin) ay += (margin - py) * invMargin * turnAccel
      else if (py > h - margin) ay -= (py - (h - margin)) * invMargin * turnAccel

      vx = (vx + ax * dt) * params.drag
      vy = (vy + ay * dt) * params.drag

      const speed2 = vx * vx + vy * vy
      const maxS = params.maxSpeed
      const minS = params.minSpeed
      if (speed2 > maxS * maxS) {
        const scale = maxS / Math.sqrt(speed2)
        vx *= scale
        vy *= scale
      } else if (speed2 > 1e-6 && speed2 < minS * minS) {
        const scale = minS / Math.sqrt(speed2)
        vx *= scale
        vy *= scale
      }

      let nx = px + vx * dt
      let ny = py + vy * dt

      if (params.wrapX) {
        if (nx < 0) nx += w
        else if (nx >= w) nx -= w
      } else if (nx < 2) {
        nx = 2
        vx = Math.abs(vx) * 0.78
      } else if (nx > w - 2) {
        nx = w - 2
        vx = -Math.abs(vx) * 0.78
      }

      if (ny < 2) {
        ny = 2
        vy = Math.abs(vy) * 0.78
      } else if (ny > h - 2) {
        ny = h - 2
        vy = -Math.abs(vy) * 0.78
      }

      const dst = this.nextParticles[i]!
      dst.x = nx
      dst.y = ny
      dst.vx = vx
      dst.vy = vy
    }

    const tmp = this.particles
    this.particles = this.nextParticles
    this.nextParticles = tmp
  }
}

const config = useRuntimeConfig()
const wasmBase = computed(() =>
  String(config.public.wasmLabUrl || 'http://localhost:8084').replace(/\/+$/, '')
)

// Microservice & Wasm binary state
const wasmStatus = ref<'loading' | 'ready' | 'offline'>('loading')
const wasmError = ref<string>('')

// Simulation controls
const activeEngine = ref<EngineKind>('wasm')
const tabsRenderKey = ref<number>(0)
const particleCount = ref<number>(5000)
const selectedPresetKey = ref<string>('boids')
const pointerTool = ref<PointerTool>('attract')
const fieldStrength = ref<number>(1.25)
const isPaused = ref<boolean>(false)
const showTrails = ref<boolean>(true)
const showSpatialGrid = ref<boolean>(false)
const seed = ref<number>(2026)

// Automated head-to-head benchmark state
const isBenchmarking = ref<boolean>(false)
const benchmarkProgress = ref<number>(0)

// Live pointer HUD state
const pointerState = ref<{
  inside: boolean
  activeMode: number // 0 = hover, 1 = attract, -1 = repel
  x: number
  y: number
}>({
  inside: false,
  activeMode: 0,
  x: 0,
  y: 0,
})

// Live performance telemetry (updated at throttled UI cadence so DOM never bottlenecks 60fps loop)
const fpsDisplay = ref<number>(60)
const frameMsDisplay = ref<number>(16.6)
const stepMsDisplay = ref<number>(1.4)
const avgSpeedDisplay = ref<number>(125)
const speedupMultiplierDisplay = ref<string>('—')
const speedupSubtitleDisplay = ref<string>('Toggle engine or run benchmark')
const wasmPtrHex = ref<string>('0x00000000')
const zeroCopyViewKb = ref<number>(78.1)
const simArenaKb = ref<number>(210.0)
const wasmTotalLinearKb = ref<number>(1088.0)

// Non-reactive per-count timing baselines updated inside 60fps loop without triggering Vue reactivity
const rawWasmBaselines: Record<number, number> = {}
const rawJsBaselines: Record<number, number> = {}

// Canvas refs & non-reactive engine handles
const simCanvasRef = ref<HTMLCanvasElement | null>(null)
const graphCanvasRef = ref<HTMLCanvasElement | null>(null)

let wasmMod: WasmLabModule | null = null
let wasmMemory: WebAssembly.Memory | null = null
let wasmSim: WasmSimulationInstance | null = null
let jsSim: PureJsSimulation | null = null

let canvasWidth = 840
let canvasHeight = 540
let needsFullClear = true
let rafId: number | null = null
let resizeObserver: ResizeObserver | null = null
let lastRafTimestamp = 0
let lastTelemetryUpdate = 0

let smoothFrameMs = 16.67
let smoothStepMs = 1.5
const stepHistory: StepHistorySample[] = []

// Pre-allocated zero-GC typed arrays for 16-bucket velocity path batching
const bucketCounts = new Int32Array(COLOR_TIERS)
const bucketOffsets = new Int32Array(COLOR_TIERS * MAX_PARTICLES)

const engineTabsJson = JSON.stringify([
  'Rust / WebAssembly (wasm32)',
  'Pure JavaScript (V8 Heap)',
])

const presetOptionsJson = computed(() =>
  JSON.stringify(PRESETS.map(p => ({ label: p.label, value: p.key })))
)

const activePreset = computed<PresetConfig>(
  () => PRESETS.find(p => p.key === selectedPresetKey.value) ?? PRESETS[0]!
)

const frameBudgetPercent = computed<number>(() =>
  Math.min(100, Math.max(2, Math.round((stepMsDisplay.value / 16.67) * 100)))
)

function syncSpeedupTelemetry() {
  const n = particleCount.value
  const wMs = rawWasmBaselines[n]
  const jMs = rawJsBaselines[n]
  if (!wMs || !jMs || wMs <= 0.005) {
    speedupMultiplierDisplay.value = '—'
    speedupSubtitleDisplay.value = 'Toggle engine or run benchmark'
    return
  }
  speedupMultiplierDisplay.value = `${(jMs / wMs).toFixed(1)}×`
  speedupSubtitleDisplay.value = `Wasm ${wMs.toFixed(2)}ms vs JS ${jMs.toFixed(2)}ms`
}

function setEngineProgrammatically(nextEngine: EngineKind) {
  if (activeEngine.value === nextEngine) return
  switchEngine(nextEngine)
  tabsRenderKey.value += 1
}

function switchEngine(nextEngine: EngineKind) {
  if (nextEngine === 'wasm' && (!wasmSim || wasmStatus.value !== 'ready')) {
    return
  }
  if (activeEngine.value === nextEngine) return

  // Hot-swap exact live [x, y, vx, vy] particle state across the FFI boundary!
  if (nextEngine === 'js' && wasmSim && wasmMemory && jsSim) {
    const view = new Float32Array(
      wasmMemory.buffer,
      wasmSim.particles_ptr(),
      wasmSim.particles_len()
    )
    jsSim.setPreset(activePreset.value.id, false)
    jsSim.resizeWorld(canvasWidth, canvasHeight)
    jsSim.loadState(view)
  } else if (nextEngine === 'wasm' && wasmSim && jsSim) {
    wasmSim.set_preset(activePreset.value.id, false)
    wasmSim.resize_world(canvasWidth, canvasHeight)
    wasmSim.load_state(jsSim.renderBuffer)
  }

  activeEngine.value = nextEngine
  syncMemoryTelemetry()
}

function calibrateBaselineForCount(count: number) {
  // Run 2 quick off-screen warm steps on each engine if unmeasured so the Speedup card
  // always reflects genuine measured hardware timings on this user's CPU.
  if (wasmSim && wasmStatus.value === 'ready' && !rawWasmBaselines[count]) {
    const t0 = performance.now()
    wasmSim.step(0.016)
    wasmSim.step(0.016)
    const elapsed = (performance.now() - t0) / 2
    rawWasmBaselines[count] = Math.max(0.04, elapsed)
  }
  if (jsSim && !rawJsBaselines[count]) {
    const t0 = performance.now()
    jsSim.step(0.016)
    jsSim.step(0.016)
    const elapsed = (performance.now() - t0) / 2
    rawJsBaselines[count] = Math.max(0.08, elapsed)
  }
  syncSpeedupTelemetry()
}

function syncMemoryTelemetry() {
  const n = particleCount.value
  zeroCopyViewKb.value = Number(((n * STRIDE * 4) / 1024).toFixed(1))

  if (wasmSim && wasmMemory) {
    const ptr = wasmSim.particles_ptr() >>> 0
    wasmPtrHex.value = `0x${ptr.toString(16).padStart(8, '0')}`
    simArenaKb.value = Number((wasmSim.sim_memory_bytes() / 1024).toFixed(1))
    wasmTotalLinearKb.value = Number((wasmMemory.buffer.byteLength / 1024).toFixed(0))
  } else {
    wasmPtrHex.value = 'JS Heap (Boxed)'
    // Approximate V8 object graph + dynamic grid buckets footprint
    simArenaKb.value = Number(((n * 96) / 1024).toFixed(1))
  }
}

async function loadWasmEngine() {
  wasmStatus.value = 'loading'
  wasmError.value = ''

  try {
    const mod = (await import(
      /* @vite-ignore */ `${wasmBase.value}/wasm_lab.js`
    )) as WasmLabModule

    const wasmUrl = `${wasmBase.value}/wasm_lab_bg.wasm`
    let initOut: { memory?: WebAssembly.Memory } | undefined
    try {
      initOut = await mod.default({ module_or_path: wasmUrl })
    } catch {
      initOut = await mod.default(wasmUrl)
    }

    const mem =
      initOut?.memory ?? (typeof mod.wasm_memory === 'function' ? mod.wasm_memory() : null)
    if (!mem) {
      throw new Error('WebAssembly.Memory export missing from compiled module.')
    }

    wasmMod = mod
    wasmMemory = mem
    wasmSim = new mod.Simulation(
      particleCount.value,
      canvasWidth,
      canvasHeight,
      activePreset.value.id,
      seed.value
    )

    // Hot-transfer current JS particle positions if JS already booted during network load
    if (jsSim && jsSim.count === particleCount.value) {
      wasmSim.load_state(jsSim.renderBuffer)
    }

    wasmStatus.value = 'ready'
    setEngineProgrammatically('wasm')
    calibrateBaselineForCount(particleCount.value)
    syncMemoryTelemetry()
  } catch (err: unknown) {
    wasmStatus.value = 'offline'
    const msg = err instanceof Error ? err.message : 'Failed to fetch Wasm module'
    wasmError.value = `${msg} — Expected ES module at ${wasmBase.value}/wasm_lab.js. Running Pure JavaScript fallback engine.`
    setEngineProgrammatically('js')
    calibrateBaselineForCount(particleCount.value)
    syncMemoryTelemetry()
  }
}

function onEngineTabChange(e: Event) {
  const detail = (e as CustomEvent).detail
  const idx = Array.isArray(detail) ? detail[0] : detail
  if (idx === 0) {
    if (wasmStatus.value !== 'ready') {
      void loadWasmEngine()
      tabsRenderKey.value += 1
      return
    }
    switchEngine('wasm')
  } else if (idx === 1) {
    switchEngine('js')
  }
}

function onCountChipClick(e: Event, nextCount: number) {
  if (e instanceof CustomEvent) return
  if (isBenchmarking.value || particleCount.value === nextCount) return

  particleCount.value = nextCount
  if (wasmSim) wasmSim.set_count(nextCount)
  if (jsSim) jsSim.setCount(nextCount)

  needsFullClear = true
  calibrateBaselineForCount(nextCount)
  syncMemoryTelemetry()
}

function onPointerToolChipClick(e: Event, tool: PointerTool) {
  if (e instanceof CustomEvent) return
  pointerTool.value = tool
}

function onPresetSelectChange(e: Event) {
  const detail = (e as CustomEvent<{ value: string }>).detail
  if (!detail?.value) return
  selectedPresetKey.value = detail.value
  const preset = PRESETS.find(p => p.key === detail.value) ?? PRESETS[0]!

  if (wasmSim) wasmSim.set_preset(preset.id, true)
  if (jsSim) jsSim.setPreset(preset.id, true)
  needsFullClear = true
}

function onTrailsToggle(e: Event) {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) {
    showTrails.value = detail.checked
    needsFullClear = true
  }
}

function onGridToggle(e: Event) {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) {
    showSpatialGrid.value = detail.checked
    needsFullClear = true
  }
}

function togglePause() {
  isPaused.value = !isPaused.value
}

function handleResetField() {
  seed.value = ((seed.value * 1664525 + 1013904223) >>> 0) % 999983
  if (wasmSim) wasmSim.reset(seed.value)
  if (jsSim) jsSim.reset(seed.value)
  needsFullClear = true
}

function handleShockwavePulse() {
  const cx = canvasWidth * 0.5
  const cy = canvasHeight * 0.5
  if (activeEngine.value === 'wasm' && wasmSim) {
    wasmSim.trigger_pulse(cx, cy, 175.0)
  } else if (jsSim) {
    jsSim.triggerPulse(cx, cy, 175.0)
  }
}

async function runAutoBenchmark() {
  if (isBenchmarking.value || wasmStatus.value !== 'ready' || !wasmSim || !jsSim) return

  isBenchmarking.value = true
  benchmarkProgress.value = 0
  const wasPaused = isPaused.value
  isPaused.value = false

  const framesPerEngine = 42
  const totalBenchFrames = framesPerEngine * 2
  const targetCount = particleCount.value

  const waitNextFrame = () =>
    new Promise<void>(resolve => {
      requestAnimationFrame(() => resolve())
    })

  try {
    // Phase 1: Pure JavaScript timed run
    setEngineProgrammatically('js')
    await waitNextFrame()
    let jsAccum = 0
    for (let f = 0; f < framesPerEngine; f++) {
      const t0 = performance.now()
      jsSim.step(0.0166)
      const dtMs = performance.now() - t0
      jsAccum += dtMs
      stepHistory.push({ ms: dtMs, engine: 'js' })
      if (stepHistory.length > HISTORY_LEN) stepHistory.shift()
      benchmarkProgress.value = Math.round(((f + 1) / totalBenchFrames) * 100)
      await waitNextFrame()
    }
    rawJsBaselines[targetCount] = Math.max(0.08, jsAccum / framesPerEngine)
    syncSpeedupTelemetry()

    // Phase 2: Rust / WebAssembly timed run on the exact same particle population
    setEngineProgrammatically('wasm')
    await waitNextFrame()
    let wasmAccum = 0
    for (let f = 0; f < framesPerEngine; f++) {
      const t0 = performance.now()
      wasmSim.step(0.0166)
      const dtMs = performance.now() - t0
      wasmAccum += dtMs
      stepHistory.push({ ms: dtMs, engine: 'wasm' })
      if (stepHistory.length > HISTORY_LEN) stepHistory.shift()
      benchmarkProgress.value = Math.round(((framesPerEngine + f + 1) / totalBenchFrames) * 100)
      await waitNextFrame()
    }
    rawWasmBaselines[targetCount] = Math.max(0.04, wasmAccum / framesPerEngine)
    syncSpeedupTelemetry()
  } finally {
    isPaused.value = wasPaused
    isBenchmarking.value = false
    benchmarkProgress.value = 100
    syncMemoryTelemetry()
  }
}

// Pointer event handlers on the main simulation canvas
function resolvePointerMode(event: PointerEvent): number {
  const invert = event.shiftKey || event.button === 2 || (event.buttons & 2) !== 0
  const baseMode = pointerTool.value === 'attract' ? 1 : -1
  return invert ? -baseMode : baseMode
}

function updateCanvasPointerCoords(event: PointerEvent) {
  const canvas = simCanvasRef.value
  if (!canvas) return
  const rect = canvas.getBoundingClientRect()
  pointerState.value.x = Math.max(0, Math.min(rect.width, event.clientX - rect.left))
  pointerState.value.y = Math.max(0, Math.min(rect.height, event.clientY - rect.top))
}

function pushPointerToEngines() {
  const ps = pointerState.value
  const radius = 215
  if (ps.inside && ps.activeMode !== 0) {
    wasmSim?.set_pointer(ps.x, ps.y, ps.activeMode, radius, fieldStrength.value)
    jsSim?.setPointer(ps.x, ps.y, ps.activeMode, radius, fieldStrength.value)
  } else {
    wasmSim?.clear_pointer()
    jsSim?.clearPointer()
  }
}

function onCanvasPointerDown(event: PointerEvent) {
  event.preventDefault()
  ;(event.currentTarget as HTMLElement)?.setPointerCapture(event.pointerId)
  updateCanvasPointerCoords(event)
  pointerState.value.inside = true
  pointerState.value.activeMode = resolvePointerMode(event)
  pushPointerToEngines()
}

function onCanvasPointerMove(event: PointerEvent) {
  updateCanvasPointerCoords(event)
  pointerState.value.inside = true
  if (pointerState.value.activeMode !== 0) {
    const invert = event.shiftKey || (event.buttons & 2) !== 0
    const baseMode = pointerTool.value === 'attract' ? 1 : -1
    pointerState.value.activeMode = invert ? -baseMode : baseMode
  }
  pushPointerToEngines()
}

function onCanvasPointerUp(event: PointerEvent) {
  pointerState.value.activeMode = 0
  pushPointerToEngines()
  try {
    ;(event.currentTarget as HTMLElement)?.releasePointerCapture(event.pointerId)
  } catch {
    // Ignore if not captured
  }
}

function onCanvasPointerLeave() {
  pointerState.value.inside = false
  pointerState.value.activeMode = 0
  pushPointerToEngines()
}

function syncHiDpiCanvas(canvas: HTMLCanvasElement): {
  ctx: CanvasRenderingContext2D
  width: number
  height: number
  resized: boolean
} | null {
  const rect = canvas.getBoundingClientRect()
  const width = Math.max(120, Math.floor(rect.width))
  const height = Math.max(120, Math.floor(rect.height))
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const targetW = Math.round(width * dpr)
  const targetH = Math.round(height * dpr)

  let resized = false
  if (canvas.width !== targetW || canvas.height !== targetH) {
    canvas.width = targetW
    canvas.height = targetH
    resized = true
  }

  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  return { ctx, width, height, resized }
}

function renderSpatialGridOverlay(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number
) {
  let cols = 0
  let rows = 0
  let cellData: Uint16Array | null = null

  if (activeEngine.value === 'wasm' && wasmSim && wasmMemory) {
    cols = wasmSim.grid_cols()
    rows = wasmSim.grid_rows()
    cellData = new Uint16Array(wasmMemory.buffer, wasmSim.grid_density_ptr(), cols * rows)
  } else if (jsSim) {
    cols = jsSim.gridCols
    rows = jsSim.gridRows
    cellData = jsSim.cellCounts
  }

  if (!cellData || cols <= 0 || rows <= 0) return

  ctx.save()
  // Fill active cells proportionally to particle density
  for (let r = 0; r < rows; r++) {
    const y = r * CELL_SIZE
    const rowBase = r * cols
    for (let c = 0; c < cols; c++) {
      const count = cellData[rowBase + c]!
      if (count === 0) continue
      const x = c * CELL_SIZE
      const norm = Math.min(1, count / 18)
      if (norm > 0.65) {
        ctx.fillStyle = `rgba(249, 115, 22, ${(0.08 + norm * 0.18).toFixed(3)})`
      } else if (norm > 0.3) {
        ctx.fillStyle = `rgba(52, 211, 153, ${(0.06 + norm * 0.14).toFixed(3)})`
      } else {
        ctx.fillStyle = `rgba(86, 204, 242, ${(0.04 + norm * 0.12).toFixed(3)})`
      }
      ctx.fillRect(x, y, CELL_SIZE, CELL_SIZE)
    }
  }

  // Subtle grid hairlines
  ctx.strokeStyle = 'rgba(50, 64, 86, 0.35)'
  ctx.lineWidth = 0.75
  ctx.beginPath()
  for (let c = 1; c < cols; c++) {
    const gx = c * CELL_SIZE
    ctx.moveTo(gx, 0)
    ctx.lineTo(gx, height)
  }
  for (let r = 1; r < rows; r++) {
    const gy = r * CELL_SIZE
    ctx.moveTo(0, gy)
    ctx.lineTo(width, gy)
  }
  ctx.stroke()

  // Highlight active 3x3 spatial lookup neighborhood under cursor
  if (pointerState.value.inside) {
    const cx = Math.min(cols - 1, Math.max(0, Math.floor(pointerState.value.x / CELL_SIZE)))
    const cy = Math.min(rows - 1, Math.max(0, Math.floor(pointerState.value.y / CELL_SIZE)))
    const x0 = Math.max(0, cx - 1) * CELL_SIZE
    const y0 = Math.max(0, cy - 1) * CELL_SIZE
    const x1 = Math.min(cols, cx + 2) * CELL_SIZE
    const y1 = Math.min(rows, cy + 2) * CELL_SIZE

    ctx.strokeStyle = 'rgba(52, 211, 153, 0.82)'
    ctx.lineWidth = 1.5
    ctx.strokeRect(x0, y0, x1 - x0, y1 - y0)
  }
  ctx.restore()
}

function renderSimulationFrame(particles: Float32Array, count: number): number {
  const canvas = simCanvasRef.value
  if (!canvas) return 0
  const synced = syncHiDpiCanvas(canvas)
  if (!synced) return 0
  const { ctx, width, height, resized } = synced

  if (resized || Math.abs(width - canvasWidth) > 0.5 || Math.abs(height - canvasHeight) > 0.5) {
    canvasWidth = width
    canvasHeight = height
    wasmSim?.resize_world(width, height)
    jsSim?.resizeWorld(width, height)
    needsFullClear = true
  }

  // Obsidian background or phosphor decay veil
  if (needsFullClear || !showTrails.value || showSpatialGrid.value) {
    ctx.fillStyle = '#090b0f'
    ctx.fillRect(0, 0, width, height)
    needsFullClear = false
  } else {
    ctx.fillStyle = 'rgba(9, 11, 15, 0.26)'
    ctx.fillRect(0, 0, width, height)
  }

  if (showSpatialGrid.value) {
    renderSpatialGridOverlay(ctx, width, height)
  }

  // Bucket particles into 16 precomputed velocity color tiers (0 allocations!)
  bucketCounts.fill(0)
  const maxS = activePreset.value.maxSpeed
  const invSpeedRange = (COLOR_TIERS - 1) / Math.max(40, maxS)
  let speedSum = 0

  for (let i = 0; i < count; i++) {
    const base = i * STRIDE
    const vx = particles[base + 2]!
    const vy = particles[base + 3]!
    const speed = Math.sqrt(vx * vx + vy * vy)
    speedSum += speed

    let tier = (speed * invSpeedRange) | 0
    if (tier < 0) tier = 0
    else if (tier >= COLOR_TIERS) tier = COLOR_TIERS - 1

    const slot = bucketCounts[tier]!
    bucketOffsets[tier * MAX_PARTICLES + slot] = base
    bucketCounts[tier] = slot + 1
  }

  // Draw all 500–15,000 particles in just 16 batched GPU path strokes!
  ctx.save()
  if (showTrails.value) {
    ctx.globalCompositeOperation = 'lighter'
  }
  ctx.lineCap = 'round'
  const lineWidth = count >= 10000 ? 1.55 : count >= 5000 ? 1.85 : 2.35
  const streakScale = showTrails.value ? 0.036 : 0.022
  ctx.lineWidth = lineWidth

  for (let tier = 0; tier < COLOR_TIERS; tier++) {
    const tierCount = bucketCounts[tier]!
    if (tierCount === 0) continue

    ctx.strokeStyle = VELOCITY_PALETTE[tier]!
    ctx.beginPath()
    const tierBase = tier * MAX_PARTICLES

    for (let k = 0; k < tierCount; k++) {
      const base = bucketOffsets[tierBase + k]!
      const px = particles[base]!
      const py = particles[base + 1]!
      const vx = particles[base + 2]!
      const vy = particles[base + 3]!

      const tx = px - vx * streakScale
      const ty = py - vy * streakScale
      ctx.moveTo(tx, ty)
      // Guarantee minimum 1px segment length so stationary particles render crisp dots
      if (Math.abs(px - tx) < 0.6 && Math.abs(py - ty) < 0.6) {
        ctx.lineTo(px + 0.8, py + 0.8)
      } else {
        ctx.lineTo(px, py)
      }
    }
    ctx.stroke()
  }
  ctx.restore()

  // Active pointer force-field HUD reticle
  if (pointerState.value.inside) {
    const { x, y, activeMode } = pointerState.value
    ctx.save()
    if (activeMode !== 0) {
      const isAttract = activeMode > 0
      const accent = isAttract ? '#56ccf2' : '#f97316'
      const radius = isAttract ? 78 : 96

      const grad = ctx.createRadialGradient(x, y, 4, x, y, radius)
      grad.addColorStop(
        0,
        isAttract ? 'rgba(86, 204, 242, 0.22)' : 'rgba(249, 115, 22, 0.24)'
      )
      grad.addColorStop(1, 'rgba(9, 11, 15, 0)')
      ctx.fillStyle = grad
      ctx.beginPath()
      ctx.arc(x, y, radius, 0, Math.PI * 2)
      ctx.fill()

      ctx.strokeStyle = accent
      ctx.lineWidth = 1.6
      ctx.setLineDash(isAttract ? [6, 4] : [3, 4])
      ctx.beginPath()
      ctx.arc(x, y, isAttract ? 36 : 54, 0, Math.PI * 2)
      ctx.stroke()

      ctx.setLineDash([])
      ctx.fillStyle = accent
      ctx.beginPath()
      ctx.arc(x, y, 3.5, 0, Math.PI * 2)
      ctx.fill()
    } else {
      ctx.strokeStyle =
        pointerTool.value === 'attract'
          ? 'rgba(86, 204, 242, 0.45)'
          : 'rgba(249, 115, 22, 0.45)'
      ctx.lineWidth = 1.2
      ctx.setLineDash([3, 3])
      ctx.beginPath()
      ctx.arc(x, y, 16, 0, Math.PI * 2)
      ctx.stroke()
    }
    ctx.restore()
  }

  return count > 0 ? speedSum / count : 0
}

function renderTelemetryOscilloscope() {
  const canvas = graphCanvasRef.value
  if (!canvas) return
  const synced = syncHiDpiCanvas(canvas)
  if (!synced) return
  const { ctx, width, height } = synced

  ctx.fillStyle = '#0c0f15'
  ctx.fillRect(0, 0, width, height)

  const padL = 44
  const padR = 14
  const padT = 16
  const padB = 24
  const plotW = Math.max(30, width - padL - padR)
  const plotH = Math.max(30, height - padT - padB)

  ctx.fillStyle = '#090b0f'
  ctx.fillRect(padL, padT, plotW, plotH)
  ctx.strokeStyle = '#232c3b'
  ctx.lineWidth = 1
  ctx.strokeRect(padL, padT, plotW, plotH)

  if (stepHistory.length < 2) return

  let peakMs = 18.0
  for (let i = 0; i < stepHistory.length; i++) {
    if (stepHistory[i]!.ms > peakMs) peakMs = stepHistory[i]!.ms
  }
  const yMax = Math.ceil(peakMs * 1.12)

  const xAt = (idx: number) => padL + (idx / (HISTORY_LEN - 1)) * plotW
  const yAt = (ms: number) => padT + plotH - Math.min(1, Math.max(0, ms / yMax)) * plotH

  // Gridlines & Y-axis ms labels
  ctx.save()
  ctx.font = '10px "JetBrains Mono", ui-monospace, monospace'
  ctx.fillStyle = '#5c687a'
  ctx.textAlign = 'right'
  ctx.textBaseline = 'middle'

  for (let i = 0; i <= 3; i++) {
    const ratio = i / 3
    const gy = padT + ratio * plotH
    ctx.strokeStyle = 'rgba(50, 64, 86, 0.32)'
    ctx.beginPath()
    ctx.moveTo(padL, gy)
    ctx.lineTo(padL + plotW, gy)
    ctx.stroke()

    const val = yMax * (1 - ratio)
    ctx.fillText(`${val.toFixed(0)}ms`, padL - 6, gy)
  }

  // 16.67ms (60 FPS frame budget ceiling) reference line
  if (yMax >= 16.67) {
    const budgetY = yAt(16.67)
    ctx.strokeStyle = 'rgba(248, 113, 113, 0.65)'
    ctx.setLineDash([4, 4])
    ctx.lineWidth = 1.2
    ctx.beginPath()
    ctx.moveTo(padL, budgetY)
    ctx.lineTo(padL + plotW, budgetY)
    ctx.stroke()
    ctx.setLineDash([])

    ctx.fillStyle = '#f87171'
    ctx.textAlign = 'right'
    ctx.textBaseline = 'bottom'
    ctx.fillText('16.7ms (60 FPS budget)', padL + plotW - 4, budgetY - 3)
  }
  ctx.restore()

  // Draw color-coded segments (Cyan = Rust/Wasm, Orange = Pure JS)
  const startOffset = HISTORY_LEN - stepHistory.length
  ctx.save()
  ctx.lineWidth = 2.1
  for (let i = 1; i < stepHistory.length; i++) {
    const prev = stepHistory[i - 1]!
    const curr = stepHistory[i]!
    ctx.strokeStyle = curr.engine === 'wasm' ? '#56ccf2' : '#f97316'
    ctx.beginPath()
    ctx.moveTo(xAt(startOffset + i - 1), yAt(prev.ms))
    ctx.lineTo(xAt(startOffset + i), yAt(curr.ms))
    ctx.stroke()
  }
  ctx.restore()

  // Bottom axis caption
  ctx.save()
  ctx.font = '10px "JetBrains Mono", ui-monospace, monospace'
  ctx.fillStyle = '#5c687a'
  ctx.textAlign = 'left'
  ctx.textBaseline = 'top'
  ctx.fillText('-120 frames', padL, padT + plotH + 6)
  ctx.textAlign = 'right'
  ctx.fillText('now', padL + plotW, padT + plotH + 6)
  ctx.restore()
}

function animationLoop(now: number) {
  const rawDeltaMs = lastRafTimestamp > 0 ? now - lastRafTimestamp : 16.67
  lastRafTimestamp = now

  const clampedDeltaMs = Math.min(80, Math.max(4, rawDeltaMs))
  smoothFrameMs = smoothFrameMs * 0.88 + clampedDeltaMs * 0.12
  const simDt = Math.min(0.032, clampedDeltaMs / 1000)

  let activeView: Float32Array | null = null
  let activeCount = particleCount.value

  if (!isBenchmarking.value) {
    if (activeEngine.value === 'wasm' && wasmSim && wasmMemory) {
      if (!isPaused.value) {
        const t0 = performance.now()
        wasmSim.step(simDt)
        const stepElapsed = performance.now() - t0
        smoothStepMs = smoothStepMs * 0.84 + stepElapsed * 0.16
        stepHistory.push({ ms: stepElapsed, engine: 'wasm' })
        if (stepHistory.length > HISTORY_LEN) stepHistory.shift()

        const prev = rawWasmBaselines[activeCount]
        rawWasmBaselines[activeCount] = prev
          ? prev * 0.92 + stepElapsed * 0.08
          : stepElapsed
      }
      activeCount = wasmSim.count()
      // ZERO-COPY VIEW directly into WebAssembly linear memory!
      activeView = new Float32Array(
        wasmMemory.buffer,
        wasmSim.particles_ptr(),
        wasmSim.particles_len()
      )
    } else if (jsSim) {
      if (!isPaused.value) {
        const t0 = performance.now()
        jsSim.step(simDt)
        const stepElapsed = performance.now() - t0
        smoothStepMs = smoothStepMs * 0.84 + stepElapsed * 0.16
        stepHistory.push({ ms: stepElapsed, engine: 'js' })
        if (stepHistory.length > HISTORY_LEN) stepHistory.shift()

        const prev = rawJsBaselines[activeCount]
        rawJsBaselines[activeCount] = prev
          ? prev * 0.92 + stepElapsed * 0.08
          : stepElapsed
      }
      activeCount = jsSim.count
      activeView = jsSim.renderBuffer
    }
  } else {
    // During automated benchmark, render whichever engine is currently under test
    if (activeEngine.value === 'wasm' && wasmSim && wasmMemory) {
      activeCount = wasmSim.count()
      activeView = new Float32Array(
        wasmMemory.buffer,
        wasmSim.particles_ptr(),
        wasmSim.particles_len()
      )
    } else if (jsSim) {
      activeCount = jsSim.count
      activeView = jsSim.renderBuffer
    }
  }

  let avgSpeed = avgSpeedDisplay.value
  if (activeView) {
    avgSpeed = renderSimulationFrame(activeView, activeCount)
  }

  // Throttle reactive Vue telemetry & oscilloscope redraws to ~8 Hz
  if (now - lastTelemetryUpdate >= 120) {
    lastTelemetryUpdate = now
    frameMsDisplay.value = Number(smoothFrameMs.toFixed(1))
    fpsDisplay.value = Math.min(144, Math.max(1, Math.round(1000 / Math.max(1, smoothFrameMs))))
    stepMsDisplay.value = Number(smoothStepMs.toFixed(2))
    avgSpeedDisplay.value = Math.round(avgSpeed)
    syncSpeedupTelemetry()
    syncMemoryTelemetry()
    renderTelemetryOscilloscope()
  }

  rafId = requestAnimationFrame(animationLoop)
}

onMounted(async () => {
  await nextTick()

  if (simCanvasRef.value) {
    const rect = simCanvasRef.value.getBoundingClientRect()
    canvasWidth = Math.max(300, Math.floor(rect.width))
    canvasHeight = Math.max(300, Math.floor(rect.height))
  }

  // Boot Pure JS twin immediately so the canvas is live on frame 0
  jsSim = new PureJsSimulation(
    particleCount.value,
    canvasWidth,
    canvasHeight,
    activePreset.value.id,
    seed.value
  )

  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      needsFullClear = true
      renderTelemetryOscilloscope()
    })
    if (simCanvasRef.value) resizeObserver.observe(simCanvasRef.value)
    if (graphCanvasRef.value) resizeObserver.observe(graphCanvasRef.value)
  }

  rafId = requestAnimationFrame(animationLoop)
  await loadWasmEngine()
})

onBeforeUnmount(() => {
  if (rafId !== null) {
    cancelAnimationFrame(rafId)
    rafId = null
  }
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
  if (wasmSim?.free) {
    try {
      wasmSim.free()
    } catch {
      // Ignore cleanup race
    }
  }
  wasmSim = null
  wasmMod = null
})
</script>

<template>
  <div class="wasm-workbench">
    <!-- Header -->
    <header class="workbench-header">
      <div class="header-top">
        <div class="header-meta">
          <span class="eyebrow">// SYSTEMS ENGINEERING &amp; LINEAR MEMORY FFI</span>
          <ClientOnly>
            <base-badge
              v-if="wasmStatus === 'ready'"
              variant="success"
              size="sm"
              dot="true"
              pulse="true"
            >
              wasm32 Binary Streaming Ready
            </base-badge>
            <base-badge
              v-else-if="wasmStatus === 'loading'"
              variant="warning"
              size="sm"
              dot="true"
            >
              Compiling WebAssembly...
            </base-badge>
            <base-badge
              v-else
              variant="error"
              size="sm"
              dot="true"
            >
              Wasm Offline (JS Fallback)
            </base-badge>

            <base-badge
              :variant="activeEngine === 'wasm' ? 'primary' : 'secondary'"
              size="sm"
            >
              {{ activeEngine === 'wasm' ? 'Zero-Copy Float32Array' : 'V8 Managed Heap' }}
            </base-badge>
          </ClientOnly>
        </div>

        <!-- Live Engine Switcher (Design System BaseTabs) -->
        <div class="engine-switcher">
          <ClientOnly>
            <base-tabs
              :key="tabsRenderKey"
              :tabs="engineTabsJson"
              :active-tab="activeEngine === 'wasm' ? 0 : 1"
              @change="onEngineTabChange"
            ></base-tabs>
          </ClientOnly>
        </div>
      </div>

      <div class="header-body">
        <h1>Rust + WebAssembly Real-Time Physics Lab</h1>
        <p class="subtitle">
          Simulate up to <strong>15,000 interacting particles</strong> inside a flat contiguous
          <strong>Rust</strong> <code>Vec&lt;f32&gt;</code> shared directly with HTML5 Canvas via a
          zero-copy <code>WebAssembly.Memory</code> view. Hot-swap to an algorithmically identical
          <strong>Pure JavaScript</strong> engine mid-flight to observe heap/GC pressure and frame-time scaling live.
        </p>
      </div>
    </header>

    <!-- Offline / Connection Alert Banner -->
    <ClientOnly>
      <div v-if="wasmError" class="alert-banner">
        <base-alert
          variant="warning"
          title="WebAssembly Microservice Unreachable — Running Pure JS Engine"
          :message="wasmError"
        >
          <div slot="actions">
            <base-button variant="outline" size="sm" @click="loadWasmEngine">
              Retry Wasm Stream Compilation
            </base-button>
          </div>
        </base-alert>
      </div>
    </ClientOnly>

    <!-- Main 2-Column Systems Workbench -->
    <div class="workbench-grid">
      <!-- LEFT COLUMN: HiDPI Simulation Canvas + Transport Bar + Live Telemetry -->
      <section class="visual-column" aria-label="Interactive particle simulation and telemetry">
        <div class="panel canvas-panel">
          <div class="panel-toolbar">
            <div class="toolbar-group">
              <span class="panel-eyebrow">// 2D SPATIAL-HASH ARENA</span>
              <ClientOnly>
                <base-badge variant="neutral" size="sm">
                  {{ particleCount.toLocaleString() }} particles
                </base-badge>
                <base-badge
                  :variant="fpsDisplay >= 50 ? 'success' : fpsDisplay >= 30 ? 'warning' : 'error'"
                  size="sm"
                >
                  {{ fpsDisplay }} FPS
                </base-badge>
              </ClientOnly>
            </div>

            <!-- Pointer Mode Quick Switcher -->
            <div class="pointer-picker" role="group" aria-label="Canvas pointer force mode">
              <ClientOnly>
                <base-chip
                  label="◎ Attractor"
                  clickable="true"
                  :active="pointerTool === 'attract' || undefined"
                  @click="onPointerToolChipClick($event, 'attract')"
                ></base-chip>
                <base-chip
                  label="✹ Repulsor"
                  clickable="true"
                  :active="pointerTool === 'repel' || undefined"
                  @click="onPointerToolChipClick($event, 'repel')"
                ></base-chip>
              </ClientOnly>
            </div>

            <div class="coord-readout">
              <template v-if="pointerState.inside">
                x: {{ Math.round(pointerState.x) }}, y: {{ Math.round(pointerState.y) }}
              </template>
              <template v-else>
                Hold click: {{ pointerTool === 'attract' ? 'Attract' : 'Repel' }} · Shift: Invert
              </template>
            </div>
          </div>

          <div class="canvas-stage">
            <canvas
              ref="simCanvasRef"
              class="sim-canvas"
              aria-label="Interactive 2D particle physics simulation canvas. Click and drag to attract or repel particles."
              @contextmenu.prevent
              @pointerdown="onCanvasPointerDown"
              @pointermove="onCanvasPointerMove"
              @pointerup="onCanvasPointerUp"
              @pointercancel="onCanvasPointerUp"
              @pointerleave="onCanvasPointerLeave"
            ></canvas>
          </div>

          <!-- Velocity & Memory Legend -->
          <div class="canvas-legend">
            <span class="legend-item">
              <span class="velocity-ramp"></span>
              Velocity Field (Cyan → Emerald → Orange)
            </span>
            <span class="legend-item">
              <span class="legend-dot cyan"></span>
              ptr: {{ wasmPtrHex }}
            </span>
            <span class="legend-item">
              avg |v|: {{ avgSpeedDisplay }} px/s
            </span>
          </div>
        </div>

        <!-- Transport & Benchmark Action Bar -->
        <div class="panel transport-panel">
          <div class="transport-row">
            <div class="transport-actions">
              <ClientOnly>
                <base-button
                  variant="primary"
                  size="sm"
                  :disabled="isBenchmarking || undefined"
                  @click="togglePause"
                >
                  {{ isPaused ? '▶ Resume' : '❚❚ Pause' }}
                </base-button>
                <base-button
                  variant="outline"
                  size="sm"
                  :disabled="isBenchmarking || undefined"
                  @click="handleShockwavePulse"
                >
                  💥 Shockwave
                </base-button>
                <base-button
                  variant="ghost"
                  size="sm"
                  :disabled="isBenchmarking || undefined"
                  @click="handleResetField"
                >
                  ↺ Reset Field
                </base-button>
              </ClientOnly>
            </div>

            <div class="benchmark-cta">
              <ClientOnly>
                <base-button
                  variant="outline"
                  size="sm"
                  :disabled="wasmStatus !== 'ready' || isBenchmarking || undefined"
                  @click="runAutoBenchmark"
                >
                  {{
                    isBenchmarking
                      ? `Benchmarking (${benchmarkProgress}%)...`
                      : '⚡ Benchmark Rust vs JS'
                  }}
                </base-button>
              </ClientOnly>
            </div>
          </div>

          <!-- Frame Budget Progress Bar -->
          <div class="budget-meter">
            <div class="budget-labels">
              <span>60 FPS Physics Budget (16.67 ms ceiling)</span>
              <span :class="['budget-val', frameBudgetPercent > 85 ? 'orange' : 'cyan']">
                {{ stepMsDisplay.toFixed(2) }} ms ({{ frameBudgetPercent }}%)
              </span>
            </div>
            <ClientOnly>
              <base-progress :value="frameBudgetPercent" :max="100"></base-progress>
            </ClientOnly>
          </div>
        </div>

        <!-- Live Performance Telemetry Grid -->
        <div class="metrics-grid" aria-label="Live WebAssembly vs JavaScript performance metrics">
          <div class="metric-card">
            <span class="metric-label">Physics Step</span>
            <strong :class="['metric-value', activeEngine === 'wasm' ? 'cyan' : 'orange']">
              {{ stepMsDisplay.toFixed(2) }} ms
            </strong>
            <span class="metric-sub">
              {{ SUBSTEPS }} substeps · O(N) spatial hash
            </span>
          </div>

          <div class="metric-card">
            <span class="metric-label">Frame Time / FPS</span>
            <strong :class="['metric-value', fpsDisplay >= 50 ? 'emerald' : 'orange']">
              {{ fpsDisplay }} FPS
            </strong>
            <span class="metric-sub">
              {{ frameMsDisplay.toFixed(1) }} ms total frame Δ
            </span>
          </div>

          <div class="metric-card">
            <span class="metric-label">Rust vs JS Speedup</span>
            <strong class="metric-value emerald">
              {{ speedupMultiplierDisplay }}
            </strong>
            <span class="metric-sub" :title="speedupSubtitleDisplay">
              {{ speedupSubtitleDisplay }}
            </span>
          </div>

          <div class="metric-card">
            <span class="metric-label">Linear Memory</span>
            <strong class="metric-value cyan">
              {{ zeroCopyViewKb }} KB
            </strong>
            <span class="metric-sub">
              <template v-if="wasmStatus === 'ready'">
                Arena {{ simArenaKb }} KB / {{ wasmTotalLinearKb }} KB Wasm
              </template>
              <template v-else>
                ~{{ simArenaKb }} KB JS object graph
              </template>
            </span>
          </div>
        </div>
      </section>

      <!-- RIGHT COLUMN: Engine & Particle Count Controls + Preset Config + Step Oscilloscope -->
      <aside class="control-column" aria-label="Simulation parameters and step-time oscilloscope">
        <!-- Particle Population & Preset Panel -->
        <div class="panel control-panel">
          <div class="panel-toolbar">
            <span class="panel-eyebrow">// POPULATION &amp; FIELD TOPOLOGY</span>
            <span class="seed-tag">seed={{ seed }}</span>
          </div>

          <div class="panel-body">
            <!-- Particle Count Chips -->
            <div class="control-group">
              <div class="group-header">
                <span class="group-label">Particle Count (N)</span>
                <span class="group-readout">{{ (particleCount * 4).toLocaleString() }} floats</span>
              </div>
              <div class="chip-row" role="group" aria-label="Select particle count">
                <ClientOnly>
                  <base-chip
                    v-for="cnt in PARTICLE_COUNTS"
                    :key="cnt"
                    :label="cnt.toLocaleString()"
                    clickable="true"
                    :active="particleCount === cnt || undefined"
                    @click="onCountChipClick($event, cnt)"
                  ></base-chip>
                </ClientOnly>
              </div>
            </div>

            <!-- Preset Selector -->
            <ClientOnly>
              <base-select
                label="Physics Regime Preset"
                :value="selectedPresetKey"
                :options="presetOptionsJson"
                @change="onPresetSelectChange"
              ></base-select>
            </ClientOnly>

            <!-- Pointer Force Multiplier -->
            <div class="slider-field">
              <div class="slider-header">
                <label for="strength-slider">Cursor Force Gain</label>
                <span class="slider-readout">{{ fieldStrength.toFixed(2) }}×</span>
              </div>
              <input
                id="strength-slider"
                v-model.number="fieldStrength"
                type="range"
                class="param-slider"
                min="0.4"
                max="2.8"
                step="0.05"
              />
            </div>

            <!-- Visual & Memory Inspection Toggles -->
            <div class="toggles-stack">
              <ClientOnly>
                <base-toggle
                  label="Phosphor Trails &amp; Additive Bloom"
                  description="Accumulate high-velocity kinetic streaks with lighter blending."
                  size="sm"
                  :checked="showTrails ? 'true' : 'false'"
                  @change="onTrailsToggle"
                ></base-toggle>

                <base-toggle
                  label="Overlay O(N) Spatial Hash Grid"
                  description="Read Rust's Uint16Array cell occupancy buffer zero-copy."
                  size="sm"
                  :checked="showSpatialGrid ? 'true' : 'false'"
                  @change="onGridToggle"
                ></base-toggle>
              </ClientOnly>
            </div>
          </div>
        </div>

        <!-- Zero-Copy Memory Map Inspector Panel -->
        <div class="panel memory-panel">
          <div class="panel-toolbar">
            <span class="panel-eyebrow">// ZERO-COPY MEMORY LAYOUT</span>
            <ClientOnly>
              <base-badge variant="primary" size="sm">
                16 B / particle
              </base-badge>
            </ClientOnly>
          </div>
          <div class="panel-body memory-body">
            <div class="struct-diagram" aria-label="Contiguous f32 stride layout">
              <div class="struct-cell cyan">
                <span class="byte-offset">+0x00</span>
                <strong>x: f32</strong>
              </div>
              <div class="struct-cell cyan">
                <span class="byte-offset">+0x04</span>
                <strong>y: f32</strong>
              </div>
              <div class="struct-cell emerald">
                <span class="byte-offset">+0x08</span>
                <strong>vx: f32</strong>
              </div>
              <div class="struct-cell orange">
                <span class="byte-offset">+0x0C</span>
                <strong>vy: f32</strong>
              </div>
            </div>
            <p class="memory-note">
              4 particles pack cleanly into a single <strong>64-byte CPU cache line</strong> with
              zero object headers, pointer indirection, or JSON serialization across FFI.
            </p>
          </div>
        </div>

        <!-- Live Physics Step Time Oscilloscope -->
        <div class="panel graph-panel">
          <div class="panel-toolbar">
            <span class="panel-eyebrow">// PHYSICS STEP OSCILLOSCOPE (MS)</span>
            <div class="trace-legend">
              <span class="trace-key cyan">■ Wasm</span>
              <span class="trace-key orange">■ JS</span>
            </div>
          </div>
          <div class="graph-stage">
            <canvas
              ref="graphCanvasRef"
              class="graph-canvas"
              aria-label="Real-time physics step execution time oscilloscope comparing Rust WebAssembly and JavaScript"
            ></canvas>
          </div>
        </div>
      </aside>
    </div>

    <!-- Systems Architecture Deep-Dive (Design System BaseCards) -->
    <section class="architecture-section" aria-label="Systems architecture and memory model">
      <div class="arch-header">
        <span class="eyebrow">// SYSTEMS ARCHITECTURE</span>
        <h2>Why Rust + WebAssembly Outperforms Managed JavaScript</h2>
      </div>

      <div class="arch-grid">
        <ClientOnly>
          <base-card variant="outlined" padding="md">
            <h3 slot="header" class="arch-card-title cyan">
              1. Zero-Copy Linear Memory FFI
            </h3>
            <p class="arch-copy">
              Passing 15,000 objects across the JS ↔ Wasm boundary via <code>serde</code> or array
              cloning would copy 240+ KB every frame. Instead, Rust owns a flat
              <code>Vec&lt;f32&gt;</code> inside <code>WebAssembly.Memory</code> and exports its raw
              pointer so Canvas reads coordinates directly in place:
            </p>
            <pre class="formula-code"><code>// Rust exports raw pointer into Wasm linear memory
pub fn particles_ptr(&amp;self) -&gt; *const f32 { self.state.as_ptr() }

// JS creates a zero-copy typed array view (0 bytes copied!)
const view = new Float32Array(wasm.memory.buffer, ptr, N * 4)</code></pre>
          </base-card>

          <base-card variant="outlined" padding="md">
            <h3 slot="header" class="arch-card-title emerald">
              2. Deterministic Ownership vs. GC Pauses
            </h3>
            <p class="arch-copy">
              Idiomatic JavaScript spatial grids allocate dynamic bucket arrays and boxed
              <code>{ x, y, vx, vy }</code> heap objects, triggering periodic V8 nursery &amp; major
              garbage-collection pauses. Rust uses pre-allocated counting-sort spatial binning to pack
              each cell contiguously with <strong>zero heap allocations</strong> per frame:
            </p>
            <pre class="formula-code"><code>// O(N) counting-sort spatial bin (0 heap allocs / frame)
self.cell_counts.fill(0); // compiles to fast wasm memory.fill
// Prefix-sum cell_offsets packs each 2D cell contiguously
// inside sorted_state[cell_start * 4 .. cell_end * 4]</code></pre>
          </base-card>

          <base-card variant="outlined" padding="md">
            <h3 slot="header" class="arch-card-title orange">
              3. Cache Locality &amp; LLVM AOT Codegen
            </h3>
            <p class="arch-copy">
              Because <code>[x, y, vx, vy]</code> occupies 16 contiguous bytes, hardware prefetchers
              stream 4 particles per 64-byte L1 cache line instead of chasing scattered V8 heap
              pointers. Compiled with <code>opt-level = 3</code> and <code>lto = true</code>, LLVM
              unrolls and eliminates redundant type guards ahead of time:
            </p>
            <pre class="formula-code"><code>[profile.release]
opt-level = 3        # Aggressive loop &amp; float optimization
lto = true           # Full-crate link-time inlining
codegen-units = 1    # Maximum whole-program visibility</code></pre>
          </base-card>
        </ClientOnly>
      </div>
    </section>
  </div>
</template>

<style scoped>
.wasm-workbench {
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
  gap: 0.65rem;
}

.eyebrow {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
  text-transform: uppercase;
}

.engine-switcher {
  display: flex;
  align-items: center;
  margin-bottom: -1.1rem;
}

.engine-switcher base-tabs {
  display: block;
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
  font-size: 0.84rem;
  color: var(--brand-primary);
  background: var(--code-bg);
  padding: 0.1rem 0.36rem;
  border-radius: 4px;
  border: 1px solid var(--border-subtle);
}

.alert-banner {
  width: 100%;
}

/* Main 2-Column Layout */
.workbench-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.38fr) minmax(335px, 0.9fr);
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

/* Obsidian Panels */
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
  flex-wrap: wrap;
  gap: 0.5rem;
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

.pointer-picker {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.coord-readout,
.seed-tag {
  font-family: var(--font-mono);
  font-size: 0.71rem;
  color: var(--text-subtle);
  font-variant-numeric: tabular-nums;
}

/* Full-Bleed HiDPI Simulation Canvas */
.canvas-stage {
  width: 100%;
  aspect-ratio: 16 / 10.6;
  min-height: 380px;
  background: #090b0f;
  position: relative;
}

.sim-canvas {
  display: block;
  width: 100%;
  height: 100%;
  cursor: crosshair;
  touch-action: none;
  user-select: none;
}

.canvas-legend {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-2);
  padding: 0.55rem var(--space-3);
  background: var(--code-bg);
  border-top: 1px solid var(--border-subtle);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}

.velocity-ramp {
  display: inline-block;
  width: 44px;
  height: 8px;
  border-radius: 999px;
  background: linear-gradient(90deg, #56ccf2 0%, #34d399 48%, #f97316 86%, #fff1e0 100%);
  border: 1px solid var(--border-strong);
}

.legend-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.legend-dot.cyan {
  background: var(--brand-primary);
  box-shadow: 0 0 8px var(--brand-primary);
}

/* Transport & Frame Budget Panel */
.transport-panel {
  padding: 0.85rem var(--space-3);
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.transport-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.transport-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.budget-meter {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.budget-labels {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.budget-val {
  font-weight: 700;
}

.budget-val.cyan {
  color: var(--brand-primary);
}

.budget-val.orange {
  color: var(--brand-secondary);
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
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.metric-value.cyan {
  color: var(--brand-primary);
}

.metric-value.orange {
  color: var(--brand-secondary);
}

.metric-value.emerald {
  color: var(--status-success);
}

.metric-sub {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Right Column Controls */
.control-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.group-header,
.slider-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.86rem;
  font-weight: 500;
  color: var(--text-main);
}

.group-readout,
.slider-readout {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--brand-primary);
  padding: 0.1rem 0.45rem;
  border-radius: 4px;
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  font-variant-numeric: tabular-nums;
}

.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.slider-field {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.param-slider {
  width: 100%;
  accent-color: var(--brand-primary);
  cursor: pointer;
  margin: 0;
}

.toggles-stack {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding-top: 0.35rem;
  border-top: 1px solid var(--border-subtle);
}

/* Zero-Copy Stride Diagram */
.memory-body {
  gap: 0.65rem;
}

.struct-diagram {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.35rem;
}

.struct-cell {
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  padding: 0.42rem 0.45rem;
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  font-family: var(--font-mono);
}

.struct-cell.cyan {
  border-color: var(--brand-primary-border);
}

.struct-cell.emerald {
  border-color: rgba(52, 211, 153, 0.38);
}

.struct-cell.orange {
  border-color: var(--brand-secondary-border);
}

.byte-offset {
  font-size: 0.63rem;
  color: var(--text-subtle);
}

.struct-cell strong {
  font-size: 0.74rem;
  color: var(--text-main);
}

.memory-note {
  margin: 0;
  font-size: 0.79rem;
  line-height: 1.5;
  color: var(--text-muted);
}

.memory-note strong {
  color: var(--text-main);
}

/* Oscilloscope Canvas */
.trace-legend {
  display: inline-flex;
  align-items: center;
  gap: 0.6rem;
  font-family: var(--font-mono);
  font-size: 0.7rem;
}

.trace-key.cyan {
  color: var(--brand-primary);
}

.trace-key.orange {
  color: var(--brand-secondary);
}

.graph-stage {
  width: 100%;
  height: 175px;
  background: #0c0f15;
}

.graph-canvas {
  display: block;
  width: 100%;
  height: 100%;
}

/* Systems Architecture Cards */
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
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
}

.arch-grid base-card {
  display: block;
  height: 100%;
  min-width: 0;
}

.arch-card-title {
  margin: 0;
  font-size: 1rem;
  font-weight: 600;
  color: var(--text-main);
}

.arch-card-title.cyan {
  color: var(--brand-primary);
}

.arch-card-title.emerald {
  color: var(--status-success);
}

.arch-card-title.orange {
  color: var(--brand-secondary);
}

.arch-copy {
  margin: 0 0 var(--space-3) 0;
  font-size: 0.88rem;
  color: var(--text-muted);
  line-height: 1.6;
}

.arch-copy code {
  font-size: 0.8rem;
  color: var(--brand-primary);
  background: var(--code-bg);
  padding: 0.1rem 0.35rem;
  border-radius: 4px;
}

.formula-code {
  margin: auto 0 0 0;
  padding: 0.8rem 0.9rem;
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  font-family: var(--font-mono);
  font-size: 0.74rem;
  line-height: 1.55;
  color: var(--text-main);
  overflow-x: auto;
}

.formula-code code {
  background: transparent;
  padding: 0;
  color: inherit;
}

@media (max-width: 1060px) {
  .workbench-grid {
    grid-template-columns: 1fr;
  }

  .arch-grid {
    /* minmax(0, …), not bare 1fr (= minmax(auto, 1fr)): otherwise the track
       floors at the cards' min-content — the long <pre> lines — and the
       grid overflows narrow viewports instead of wrapping. */
    grid-template-columns: minmax(0, 1fr);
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

  .engine-switcher {
    width: 100%;
    margin-bottom: -0.75rem;
  }

  .metrics-grid {
    grid-template-columns: 1fr;
  }

  .canvas-stage {
    aspect-ratio: 1 / 1;
    min-height: 310px;
  }
}
</style>
