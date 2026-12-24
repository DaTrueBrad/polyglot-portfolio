<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

useSeoMeta({
  title: 'Hello, World! (Simple Orbital Edition) — Polyglot Lab',
  description:
    'An introductory "Hello, World!" exercise — implemented via a dedicated Google Cloud Run container, Sculta pure-Rust headless B-Rep CAD fabrication, silent edge geodesy, and a Three.js orbital Earth.',
})

type CadPresetId = 'spire' | 'dish' | 'monolith'
type ServiceState = 'connecting' | 'waking' | 'online' | 'offline'
type PrecisionTier = 'acquiring' | 'coarse' | 'precise' | 'preset'

interface AnchorScreenProjection {
  x: number
  y: number
  visible: boolean
  occlusion: number
}

interface GlobeFrameTelemetry {
  anchorScreen: AnchorScreenProjection
  cameraAltitudeKm: number
  cameraDistanceR: number
  isFlying: boolean
  fps: number
}

interface HelloWorldGlobeController {
  flyTo: (opts: {
    lat: number
    lon: number
    altitudeRadius?: number
    durationMs?: number
    onComplete?: () => void
  }) => void
  loadBeaconGlb: (glbUrl: string) => Promise<{ meshes: number; triangles: number }>
  recenter: (altitudeRadius?: number) => void
  setAutoOrbit: (enabled: boolean) => void
  resize: () => void
  dispose: () => void
}

interface HelloGlobeModule {
  createHelloWorldGlobe: (opts: {
    container: HTMLElement
    baseUrl: string
    initialLat?: number
    initialLon?: number
    onFrame?: (telemetry: GlobeFrameTelemetry) => void
  }) => HelloWorldGlobeController
}

interface LocateResponse {
  greeting: string
  precision: string
  source: string
  city: string
  region: string
  country: string
  lat: number
  lon: number
  accuracyKm?: number
  accuracyLabel?: string
}

interface ScultaPartInvariant {
  verts: number
  edges: number
  faces: number
  tris: number
  watertight: boolean
  non_manifold_edges: number
  genus: number
  volume: number
  surface_area: number
}

interface CadTelemetryResponse {
  greeting: string
  preset: CadPresetId
  label: string
  tagline: string
  scultaVersion: string
  strict: boolean
  scultaElapsedMs: number
  totalCompileMs: number
  compiledAt: string
  totals: {
    parts: number
    verts: number
    faces: number
    tris: number
    watertight: boolean
    nonManifoldEdges: number
    genus: number
    volume: number
    surfaceArea: number
    glbBytes: number
    svgBytes: number
    pngBytes: number
  }
  parts: Record<string, ScultaPartInvariant>
  observationText: string
  code: string
}

interface DestinationPreset {
  key: string
  label: string
  city: string
  region: string
  country: string
  lat: number
  lon: number
}

const CAD_PRESET_OPTIONS: readonly { id: CadPresetId; shortLabel: string; badge: string }[] = [
  { id: 'spire', shortLabel: 'Mk.IV Orbital Spire', badge: '7-part GLB' },
  { id: 'dish', shortLabel: 'DSN-01 Parabolic Array', badge: 'Spur Gear + Dish' },
  { id: 'monolith', shortLabel: 'ISO-10303 Monolith', badge: 'Helical Thread' },
]

const DESTINATION_PRESETS: readonly DestinationPreset[] = [
  { key: 'tokyo', label: 'Tokyo', city: 'Tokyo', region: 'Kanto', country: 'JP', lat: 35.6762, lon: 139.6503 },
  { key: 'london', label: 'London', city: 'London', region: 'England', country: 'GB', lat: 51.5074, lon: -0.1278 },
  { key: 'reykjavik', label: 'Reykjavík', city: 'Reykjavík', region: 'Capital', country: 'IS', lat: 64.1466, lon: -21.9426 },
  { key: 'sydney', label: 'Sydney', city: 'Sydney', region: 'NSW', country: 'AU', lat: -33.8688, lon: 151.2093 },
  { key: 'null', label: 'Null Island', city: 'Null Island Buoy', region: '0°N 0°E', country: 'INTL', lat: 0, lon: 0 },
]

const INSPECTOR_TABS_JSON = JSON.stringify([
  'Sculta Headless Rust CAD Blueprint',
  'First-Principles Orbital Math & Architecture',
])

const config = useRuntimeConfig()
const serviceBase = computed(() =>
  String(config.public.helloWorldUrl || 'http://localhost:8086').replace(/\/+$/, '')
)

const viewportRef = ref<HTMLElement | null>(null)
let globeController: HelloWorldGlobeController | null = null
let isUnmounted = false

// Service & cold-start state
const serviceState = ref<ServiceState>('connecting')
const serviceError = ref<string>('')
const coldStartElapsedSec = ref<number>(0)

// Location & two-stage lock state
const precisionTier = ref<PrecisionTier>('acquiring')
const greetingText = ref<string>('Hello, World!')
const locationCity = ref<string>('Acquiring telemetry...')
const locationRegion = ref<string>('')
const locationCountry = ref<string>('')
const locationSource = ref<string>('probing-edge')
const currentLat = ref<number>(22)
const currentLon = ref<number>(-35)
const accuracyLabel = ref<string>('')

// Remember visitor's own detected home location so they can jump back after exploring presets
const visitorHome = ref<LocateResponse | null>(null)
const activeDestinationKey = ref<string>('visitor')

const hasArrivedAtTarget = ref<boolean>(false)
const gpsPromptDismissed = ref<boolean>(false)
const isRequestingGps = ref<boolean>(false)
const gpsStatusNote = ref<string>('')

// Sculta CAD state
const selectedCadPreset = ref<CadPresetId>('spire')
const cadTelemetry = ref<CadTelemetryResponse | null>(null)
const isCompilingCad = ref<boolean>(false)
const cadBustToken = ref<number>(0)

// Real-time 60fps globe telemetry
const anchorScreen = ref<AnchorScreenProjection>({
  x: 0,
  y: 0,
  visible: false,
  occlusion: 0,
})
const cameraAltitudeKm = ref<number>(13_700)
const isCameraFlying = ref<boolean>(false)
const currentFps = ref<number>(60)
const autoOrbitEnabled = ref<boolean>(false)

const formattedCoords = computed(() => {
  const latHem = currentLat.value >= 0 ? 'N' : 'S'
  const lonHem = currentLon.value >= 0 ? 'E' : 'W'
  const decimals = precisionTier.value === 'precise' ? 4 : 2
  return `${Math.abs(currentLat.value).toFixed(decimals)}° ${latHem}, ${Math.abs(currentLon.value).toFixed(decimals)}° ${lonHem}`
})

const formattedPlace = computed(() => {
  const parts = [locationCity.value, locationRegion.value, locationCountry.value].filter(Boolean)
  return parts.join(', ')
})

const showPrecisionPrompt = computed(
  () =>
    hasArrivedAtTarget.value &&
    precisionTier.value === 'coarse' &&
    activeDestinationKey.value === 'visitor' &&
    !gpsPromptDismissed.value
)

const blueprintSvgUrl = computed(
  () => `${serviceBase.value}/cad/blueprint.svg?preset=${selectedCadPreset.value}&v=${cadBustToken.value}`
)

const studioPngUrl = computed(
  () => `${serviceBase.value}/cad/preview.png?preset=${selectedCadPreset.value}&v=${cadBustToken.value}`
)

const cadPartsList = computed(() => {
  if (!cadTelemetry.value?.parts) return []
  return Object.entries(cadTelemetry.value.parts).map(([name, inv]) => ({
    name,
    ...inv,
  }))
})

const serviceStatusBadge = computed<{
  variant: 'success' | 'warning' | 'error' | 'neutral'
  label: string
  pulse: 'true' | 'false'
}>(() => {
  if (serviceState.value === 'online') {
    return {
      variant: 'success',
      label: `Cloud Run Online · Sculta v${cadTelemetry.value?.scultaVersion || '0.4.7'}`,
      pulse: 'true',
    }
  }
  if (serviceState.value === 'waking') {
    return {
      variant: 'warning',
      label: `Waking Cold Container (${coldStartElapsedSec.value.toFixed(1)}s)...`,
      pulse: 'true',
    }
  }
  if (serviceState.value === 'offline') {
    return {
      variant: 'error',
      label: 'Container Offline',
      pulse: 'false',
    }
  }
  return {
    variant: 'neutral',
    label: 'Connecting to Orbital Container...',
    pulse: 'false',
  }
})

const infoBoxStyle = computed(() => ({
  left: `${anchorScreen.value.x}px`,
  top: `${anchorScreen.value.y}px`,
  opacity: hasArrivedAtTarget.value || !isCameraFlying.value
    ? String(Number(anchorScreen.value.occlusion.toFixed(3)))
    : String(Number((anchorScreen.value.occlusion * 0.88).toFixed(3))),
}))

async function fetchCadAndMountBeacon(preset: CadPresetId, forceFresh = false) {
  isCompilingCad.value = true
  try {
    const freshParam = forceFresh ? '&fresh=1' : ''
    if (forceFresh) {
      cadBustToken.value += 1
    }
    const bustParam = `&v=${cadBustToken.value}`

    const telemetryPromise = fetch(
      `${serviceBase.value}/cad/telemetry?preset=${preset}${freshParam}${bustParam}`
    ).then(async (res) => {
      if (!res.ok) throw new Error(`CAD telemetry HTTP ${res.status}`)
      return (await res.json()) as CadTelemetryResponse
    })

    const glbUrl = `${serviceBase.value}/cad/beacon.glb?preset=${preset}${freshParam}${bustParam}`
    const [telemetry] = await Promise.all([
      telemetryPromise,
      globeController ? globeController.loadBeaconGlb(glbUrl) : Promise.resolve({ meshes: 0, triangles: 0 }),
    ])

    if (!isUnmounted) {
      cadTelemetry.value = telemetry
    }
  } catch (err) {
    console.error('[hello-world] Sculta CAD load error:', err)
  } finally {
    if (!isUnmounted) {
      isCompilingCad.value = false
    }
  }
}

async function selectCadPreset(preset: CadPresetId, forceFresh = false) {
  if (isCompilingCad.value && preset === selectedCadPreset.value && !forceFresh) return
  selectedCadPreset.value = preset
  await fetchCadAndMountBeacon(preset, forceFresh)
}

let locationReqId = 0

async function resolveCityFromCoords(lat: number, lon: number): Promise<{
  city: string
  region: string
  country: string
} | null> {
  // Round to ~110 m so exact street coordinates never leave the device for geocoding.
  const roundedLat = lat.toFixed(3)
  const roundedLon = lon.toFixed(3)
  const url =
    `https://api.bigdatacloud.net/data/reverse-geocode-client` +
    `?latitude=${encodeURIComponent(roundedLat)}&longitude=${encodeURIComponent(roundedLon)}&localityLanguage=en`

  try {
    const resp = await fetch(url, {
      signal: AbortSignal.timeout(4500),
      headers: { Accept: 'application/json' },
    })
    if (!resp.ok) return null
    const json = (await resp.json()) as {
      city?: string
      locality?: string
      principalSubdivision?: string
      principalSubdivisionCode?: string
      countryCode?: string
      countryName?: string
    }

    const city = String(json.city || json.locality || '').trim()
    const rawSubCode = String(json.principalSubdivisionCode || '').trim()
    const region = rawSubCode.includes('-')
      ? rawSubCode.split('-').pop() || ''
      : String(json.principalSubdivision || '').trim()
    const country = String(json.countryCode || json.countryName || '').trim()

    if (!city && !region && !country) return null
    return {
      city: city || 'GPS Coordinates',
      region,
      country,
    }
  } catch {
    return null
  }
}

function requestPrecisionGpsLock() {
  if (typeof navigator === 'undefined' || !navigator.geolocation) {
    gpsStatusNote.value = 'Browser Geolocation API unavailable — holding coarse lock.'
    gpsPromptDismissed.value = true
    return
  }

  isRequestingGps.value = true
  gpsStatusNote.value = ''

  navigator.geolocation.getCurrentPosition(
    async (pos) => {
      if (isUnmounted) return
      const reqId = ++locationReqId
      isRequestingGps.value = false
      const lat = Number(pos.coords.latitude.toFixed(5))
      const lon = Number(pos.coords.longitude.toFixed(5))
      const accMeters = Math.max(5, Math.round(pos.coords.accuracy || 25))
      const accText = `±${accMeters} m`

      // Immediately clear the stale coarse city so a carrier-gateway guess (e.g. Sacramento)
      // never lingers over refined GPS coordinates.
      activeDestinationKey.value = 'visitor'
      currentLat.value = lat
      currentLon.value = lon
      precisionTier.value = 'precise'
      locationSource.value = 'browser-gps-fix'
      accuracyLabel.value = accText
      locationCity.value = 'Resolving location...'
      locationRegion.value = ''
      locationCountry.value = ''
      gpsStatusNote.value = ''

      visitorHome.value = {
        greeting: greetingText.value,
        precision: 'precise',
        source: 'browser-gps-fix',
        city: 'GPS Fix',
        region: '',
        country: '',
        lat,
        lon,
        accuracyLabel: accText,
      }

      globeController?.flyTo({
        lat,
        lon,
        altitudeRadius: 1.32,
        durationMs: 1750,
        onComplete: () => {
          hasArrivedAtTarget.value = true
        },
      })

      const place = await resolveCityFromCoords(lat, lon)
      if (isUnmounted) return

      const resolvedCity = place?.city || 'Precise GPS Fix'
      const resolvedRegion = place?.region || ''
      const resolvedCountry = place?.country || ''

      // Always keep the saved visitorHome accurate even if the user switched waypoints mid-lookup.
      if (
        visitorHome.value?.source === 'browser-gps-fix' &&
        visitorHome.value.lat === lat &&
        visitorHome.value.lon === lon
      ) {
        visitorHome.value = {
          ...visitorHome.value,
          city: resolvedCity,
          region: resolvedRegion,
          country: resolvedCountry,
        }
      }

      // Only update the active HUD card if the user hasn't navigated elsewhere.
      if (reqId === locationReqId && activeDestinationKey.value === 'visitor') {
        locationCity.value = resolvedCity
        locationRegion.value = resolvedRegion
        locationCountry.value = resolvedCountry
      }
    },
    (err) => {
      if (isUnmounted) return
      isRequestingGps.value = false
      gpsPromptDismissed.value = true
      gpsStatusNote.value =
        err.code === err.PERMISSION_DENIED
          ? 'GPS permission declined — maintaining silent coarse lock.'
          : 'GPS signal unavailable — maintaining silent coarse lock.'
    },
    {
      enableHighAccuracy: true,
      timeout: 10_000,
      maximumAge: 60_000,
    }
  )
}

function flyToVisitorLocation() {
  if (!visitorHome.value) return
  locationReqId += 1
  activeDestinationKey.value = 'visitor'
  autoOrbitEnabled.value = false
  hasArrivedAtTarget.value = false

  const home = visitorHome.value
  const isPrecise = home.precision === 'precise'
  currentLat.value = home.lat
  currentLon.value = home.lon
  locationCity.value = home.city
  locationRegion.value = home.region
  locationCountry.value = home.country
  locationSource.value = home.source
  precisionTier.value = isPrecise ? 'precise' : 'coarse'
  accuracyLabel.value =
    home.accuracyLabel || (home.accuracyKm ? `±${home.accuracyKm} km` : 'Regional')

  globeController?.flyTo({
    lat: home.lat,
    lon: home.lon,
    altitudeRadius: isPrecise ? 1.32 : 1.56,
    durationMs: 2000,
    onComplete: () => {
      hasArrivedAtTarget.value = true
    },
  })
}

function flyToPreset(dest: DestinationPreset) {
  locationReqId += 1
  activeDestinationKey.value = dest.key
  autoOrbitEnabled.value = false
  hasArrivedAtTarget.value = false

  currentLat.value = dest.lat
  currentLon.value = dest.lon
  locationCity.value = dest.city
  locationRegion.value = dest.region
  locationCountry.value = dest.country
  locationSource.value = 'orbital-waypoint'
  precisionTier.value = 'preset'
  accuracyLabel.value = 'Waypoint'

  globeController?.flyTo({
    lat: dest.lat,
    lon: dest.lon,
    altitudeRadius: 1.56,
    durationMs: 2200,
    onComplete: () => {
      hasArrivedAtTarget.value = true
    },
  })
}

function handleRecenter() {
  autoOrbitEnabled.value = false
  const targetAlt = precisionTier.value === 'precise' ? 1.32 : 1.56
  globeController?.recenter(targetAlt)
}

function toggleAutoOrbit() {
  autoOrbitEnabled.value = !autoOrbitEnabled.value
  globeController?.setAutoOrbit(autoOrbitEnabled.value)
}

async function bootOrbitalWorkbench() {
  serviceState.value = 'connecting'
  serviceError.value = ''
  coldStartElapsedSec.value = 0

  const startedAt = performance.now()
  const coldTimer = setTimeout(() => {
    if (!isUnmounted && serviceState.value === 'connecting') {
      serviceState.value = 'waking'
    }
  }, 650)

  const ticker = setInterval(() => {
    if (!isUnmounted && serviceState.value === 'waking') {
      coldStartElapsedSec.value = Number(((performance.now() - startedAt) / 1000).toFixed(1))
    }
  }, 200)

  try {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''

    // Load remote Three.js globe ES bundle & silent coarse location concurrently
    const [globeMod, locateRes] = await Promise.all([
      import(/* @vite-ignore */ `${serviceBase.value}/hello-globe.js`) as Promise<HelloGlobeModule>,
      fetch(`${serviceBase.value}/locate?tz=${encodeURIComponent(tz)}`).then(async (r) => {
        if (!r.ok) throw new Error(`Locate HTTP ${r.status}`)
        return (await r.json()) as LocateResponse
      }),
    ])

    if (isUnmounted) return

    serviceState.value = 'online'
    visitorHome.value = locateRes
    greetingText.value = locateRes.greeting || 'Hello, World!'
    locationCity.value = locateRes.city
    locationRegion.value = locateRes.region
    locationCountry.value = locateRes.country
    locationSource.value = locateRes.source
    currentLat.value = locateRes.lat
    currentLon.value = locateRes.lon
    precisionTier.value = 'coarse'
    accuracyLabel.value = locateRes.accuracyKm ? `±${locateRes.accuracyKm} km` : 'Regional'

    await nextTick()
    if (!viewportRef.value || isUnmounted) return

    globeController = globeMod.createHelloWorldGlobe({
      container: viewportRef.value,
      baseUrl: serviceBase.value,
      initialLat: 20,
      initialLon: locateRes.lon - 52,
      onFrame: (frame) => {
        anchorScreen.value = frame.anchorScreen
        cameraAltitudeKm.value = frame.cameraAltitudeKm
        isCameraFlying.value = frame.isFlying
        currentFps.value = frame.fps
      },
    })

    // Stream watertight Sculta B-Rep .glb beacon & initiate orbital descent
    await fetchCadAndMountBeacon(selectedCadPreset.value, false)

    if (isUnmounted) return
    globeController.flyTo({
      lat: locateRes.lat,
      lon: locateRes.lon,
      altitudeRadius: 1.56,
      durationMs: 2450,
      onComplete: () => {
        if (!isUnmounted) {
          hasArrivedAtTarget.value = true
        }
      },
    })
  } catch (err) {
    if (isUnmounted) return
    serviceState.value = 'offline'
    serviceError.value =
      err instanceof Error
        ? err.message
        : 'Could not reach the hello-world Cloud Run container.'
  } finally {
    clearTimeout(coldTimer)
    clearInterval(ticker)
  }
}

onMounted(() => {
  bootOrbitalWorkbench()
})

onBeforeUnmount(() => {
  isUnmounted = true
  globeController?.dispose()
  globeController = null
})
</script>

<template>
  <div class="hello-world-page">
    <!-- Deadpan "Simple" Project Header -->
    <header class="workbench-header">
      <div class="header-top-row">
        <div class="meta-badges">
          <span class="simple-pill">Simple</span>
          <span class="domain-eyebrow">// INTRODUCTORY STDOUT EXERCISE</span>
        </div>

        <ClientOnly>
          <base-badge
            :variant="serviceStatusBadge.variant"
            size="sm"
            dot="true"
            :pulse="serviceStatusBadge.pulse"
            :label="serviceStatusBadge.label"
          ></base-badge>
        </ClientOnly>
      </div>

      <div class="title-row">
        <div>
          <h1>Hello, World!</h1>
          <p class="lead">
            A gentle beginner-level program that outputs the string <code>"Hello, World!"</code> &mdash;
            orchestrated across an isolated Google Cloud Run container, a headless pure-Rust B-Rep CAD
            kernel (<a href="https://github.com/wrong-nebula/sculta" target="_blank" rel="noopener">Sculta</a>)
            machining a watertight 3D orbital beacon on the fly, silent edge geodesy, and a real-time
            Three.js atmospheric globe.
          </p>
        </div>
      </div>
    </header>

    <!-- Hero 3D Planetary Orbital Viewport -->
    <section class="globe-shell" aria-label="3D Orbital Hello World Globe">
      <!-- Top Telemetry HUD Bar -->
      <div class="globe-toolbar">
        <div class="toolbar-cluster">
          <span class="hud-tag">// ORBITAL VIEWPORT</span>
          <span class="hud-stat">
            ALT <strong>{{ cameraAltitudeKm.toLocaleString() }} km</strong>
          </span>
          <span class="hud-sep" aria-hidden="true">&middot;</span>
          <span class="hud-stat">
            <strong>{{ currentFps }}</strong> FPS
          </span>
          <span v-if="cadTelemetry" class="hud-sep" aria-hidden="true">&middot;</span>
          <span v-if="cadTelemetry" class="hud-stat hud-ok">
            SCULTA WT={{ cadTelemetry.totals.watertight ? 'OK' : 'ERR' }} &middot;
            {{ cadTelemetry.totals.tris.toLocaleString() }} TRIS ({{ cadTelemetry.scultaElapsedMs }} ms)
          </span>
        </div>

        <div class="toolbar-actions">
          <button
            type="button"
            class="hud-btn"
            :disabled="serviceState !== 'online'"
            @click="handleRecenter"
          >
            ◎ Re-Center
          </button>
          <button
            type="button"
            :class="['hud-btn', { active: autoOrbitEnabled }]"
            :disabled="serviceState !== 'online'"
            @click="toggleAutoOrbit"
          >
            {{ autoOrbitEnabled ? '⏸ Stop Orbit' : '↻ Free Orbit' }}
          </button>
        </div>
      </div>

      <!-- Main WebGL Canvas Stage + Projected 2D Info Box -->
      <div class="globe-stage">
        <div ref="viewportRef" class="webgl-mount"></div>

        <!-- Cold-Start / Offline Overlay -->
        <div v-if="serviceState !== 'online'" class="stage-overlay">
          <template v-if="serviceState === 'offline'">
            <p class="overlay-eyebrow">// ORBITAL UPLINK OFFLINE</p>
            <p class="overlay-title">Could not reach <code>{{ serviceBase }}</code></p>
            <p class="overlay-copy">
              Start the container locally with <code>cd projects/hello-world &amp;&amp; npm start</code>
              (or <code>docker compose up hello-world</code>) on port <code>8086</code>.
            </p>
            <ClientOnly>
              <base-button size="sm" @click="bootOrbitalWorkbench">Retry Uplink</base-button>
            </ClientOnly>
          </template>
          <template v-else>
            <div class="orbital-spinner" aria-hidden="true"></div>
            <p class="overlay-eyebrow">
              {{ serviceState === 'waking' ? '// WAKING COLD CLOUD RUN CONTAINER' : '// INITIALIZING ORBITAL TELEMETRY' }}
            </p>
            <p class="overlay-title">
              {{
                serviceState === 'waking'
                  ? `Spinning up Sculta Rust/WASM CAD kernel (${coldStartElapsedSec.toFixed(1)}s)...`
                  : 'Loading 2K NASA textures & Sculta B-Rep beacon...'
              }}
            </p>
          </template>
        </div>

        <!-- 3D-to-2D Projected Info Box Pinned Directly Above Visitor's Location -->
        <div
          v-if="serviceState === 'online' && anchorScreen.visible"
          class="projected-hello-anchor"
          :style="infoBoxStyle"
          role="status"
          aria-live="polite"
        >
          <ClientOnly>
            <base-card variant="glass" padding="sm" class="hello-glass-card">
              <div class="hello-box-inner">
                <div class="hello-meta-line">
                  <span :class="['lock-dot', precisionTier]"></span>
                  <span class="lock-tier">
                    {{
                      precisionTier === 'precise'
                        ? 'PRECISION GPS LOCK'
                        : precisionTier === 'preset'
                          ? 'WAYPOINT LOCK'
                          : 'SILENT COARSE LOCK'
                    }}
                  </span>
                  <span v-if="accuracyLabel" class="lock-acc">{{ accuracyLabel }}</span>
                </div>

                <div class="hello-greeting">{{ greetingText }}</div>

                <div class="hello-coords-line">
                  <span class="place-name">{{ formattedPlace }}</span>
                  <span class="coord-readout">{{ formattedCoords }}</span>
                </div>

                <!-- Stage 2: Subtle Precision GPS Prompt After Coarse Zoom Lands -->
                <div v-if="showPrecisionPrompt" class="precision-prompt">
                  <button
                    type="button"
                    class="gps-upgrade-btn"
                    :disabled="isRequestingGps"
                    @click="requestPrecisionGpsLock"
                  >
                    <span class="gps-reticle" aria-hidden="true">◎</span>
                    <span>{{ isRequestingGps ? 'Acquiring GPS satellites...' : 'Refine to exact GPS location' }}</span>
                  </button>
                  <button
                    type="button"
                    class="gps-dismiss-btn"
                    title="Keep coarse regional location"
                    aria-label="Dismiss precision GPS prompt"
                    @click="gpsPromptDismissed = true"
                  >
                    &times;
                  </button>
                </div>

                <p v-else-if="gpsStatusNote" class="gps-note">{{ gpsStatusNote }}</p>
              </div>
            </base-card>

            <template #fallback>
              <div class="hello-fallback-card">
                <div class="hello-greeting">{{ greetingText }}</div>
              </div>
            </template>
          </ClientOnly>

          <!-- Crisp pointer stem connecting info card to the 3D Sculta beacon apex -->
          <div class="anchor-leader" aria-hidden="true">
            <span class="leader-line"></span>
            <span class="leader-pip"></span>
          </div>
        </div>

        <!-- Bottom Corner Hint -->
        <div v-if="serviceState === 'online'" class="stage-corner-note">
          Drag to orbit &middot; Scroll to zoom into Sculta 3D CAD beacon
        </div>
      </div>

      <!-- Bottom Control Strip: Sculta CAD Hardware Switcher & Waypoints -->
      <div class="globe-footer-bar">
        <div class="footer-group">
          <span class="footer-label">Sculta 3D Beacon (.glb):</span>
          <div class="pill-row">
            <button
              v-for="opt in CAD_PRESET_OPTIONS"
              :key="opt.id"
              type="button"
              :class="['choice-pill', { active: selectedCadPreset === opt.id }]"
              :disabled="serviceState !== 'online' || isCompilingCad"
              @click="selectCadPreset(opt.id, false)"
            >
              <span>{{ opt.shortLabel }}</span>
              <span class="pill-sub">{{ opt.badge }}</span>
            </button>
            <button
              type="button"
              class="choice-pill recompile-pill"
              :disabled="serviceState !== 'online' || isCompilingCad"
              title="Force a fresh strict B-Rep evaluation inside Sculta on Cloud Run"
              @click="selectCadPreset(selectedCadPreset, true)"
            >
              {{ isCompilingCad ? 'Machining...' : '⚡ Re-Machine Live' }}
            </button>
          </div>
        </div>

        <div class="footer-group">
          <span class="footer-label">Test Flight:</span>
          <div class="pill-row">
            <button
              v-if="visitorHome"
              type="button"
              :class="['choice-pill', { active: activeDestinationKey === 'visitor' }]"
              :disabled="serviceState !== 'online'"
              @click="flyToVisitorLocation"
            >
              {{ visitorHome.precision === 'precise' ? 'My Location' : 'My Region' }} ({{ visitorHome.city }})
            </button>
            <button
              v-for="dest in DESTINATION_PRESETS"
              :key="dest.key"
              type="button"
              :class="['choice-pill', { active: activeDestinationKey === dest.key }]"
              :disabled="serviceState !== 'online'"
              @click="flyToPreset(dest)"
            >
              {{ dest.label }}
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- Engineering Inspector: Live Sculta CAD Blueprints & First-Principles Geodesy -->
    <section class="inspector-section" aria-label="Sculta CAD Blueprint and Orbital Math">
      <ClientOnly>
        <base-tabs :tabs="INSPECTOR_TABS_JSON">
          <!-- TAB 0: SCULTA HEADLESS RUST CAD ENGINE -->
          <div slot="tab-0" class="tab-content-grid">
            <div class="cad-visuals-col">
              <div class="artifact-panel">
                <div class="artifact-header">
                  <span class="artifact-eyebrow">// SCULTA VECTOR BLUEPRINT (1200&times;900 SVG)</span>
                  <span v-if="cadTelemetry" class="artifact-meta">
                    {{ (cadTelemetry.totals.svgBytes / 1024).toFixed(0) }} KB &middot; Auto-dimensioned
                  </span>
                </div>
                <div class="blueprint-frame">
                  <img
                    v-if="serviceState === 'online'"
                    :src="blueprintSvgUrl"
                    :alt="`Sculta dimensioned SVG engineering blueprint for ${cadTelemetry?.label || 'orbital beacon'}`"
                    class="blueprint-img"
                  />
                </div>
              </div>

              <div class="artifact-panel">
                <div class="artifact-header">
                  <span class="artifact-eyebrow">// ZERO-GPU 4-VIEW STUDIO RENDER (PNG)</span>
                  <span class="artifact-meta">CPU SSAO-lite + silhouettes</span>
                </div>
                <div class="studio-frame">
                  <img
                    v-if="serviceState === 'online'"
                    :src="studioPngUrl"
                    :alt="`Sculta 4-view quad studio PNG preview for ${cadTelemetry?.label || 'orbital beacon'}`"
                    class="studio-img"
                  />
                </div>
              </div>
            </div>

            <div class="cad-code-col">
              <div v-if="cadTelemetry" class="invariants-grid">
                <div class="inv-card">
                  <span class="inv-label">Manifold Check</span>
                  <strong class="inv-value ok">
                    {{ cadTelemetry.totals.watertight ? 'WT=OK · NM=0' : 'NON-MANIFOLD' }}
                  </strong>
                  <span class="inv-sub">Strict CSG rollback active</span>
                </div>
                <div class="inv-card">
                  <span class="inv-label">Sculta Eval Time</span>
                  <strong class="inv-value">{{ cadTelemetry.scultaElapsedMs }} ms</strong>
                  <span class="inv-sub">{{ (cadTelemetry.totals.glbBytes / 1024).toFixed(1) }} KB PBR .glb</span>
                </div>
                <div class="inv-card">
                  <span class="inv-label">Mesh Topology</span>
                  <strong class="inv-value">{{ cadTelemetry.totals.tris.toLocaleString() }} tris</strong>
                  <span class="inv-sub">
                    {{ cadTelemetry.totals.verts.toLocaleString() }} verts &middot;
                    genus &Sigma;g={{ cadTelemetry.totals.genus }}
                  </span>
                </div>
                <div class="inv-card">
                  <span class="inv-label">Solid Volume</span>
                  <strong class="inv-value">{{ cadTelemetry.totals.volume }} m&sup3;</strong>
                  <span class="inv-sub">{{ cadTelemetry.totals.parts }} named CAD solids</span>
                </div>
              </div>

              <div v-if="cadPartsList.length > 0" class="parts-table-wrap">
                <table class="parts-table">
                  <thead>
                    <tr>
                      <th>Part Node</th>
                      <th>Tris</th>
                      <th>Genus (g)</th>
                      <th>Volume</th>
                      <th>Watertight</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="part in cadPartsList" :key="part.name">
                      <td class="part-name">{{ part.name }}</td>
                      <td>{{ part.tris }}</td>
                      <td>{{ part.genus }}</td>
                      <td>{{ part.volume.toFixed(3) }}</td>
                      <td class="part-wt">{{ part.watertight ? '✓ OK' : '✗' }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div class="code-panel">
                <div class="artifact-header">
                  <span class="artifact-eyebrow">// LIVE SCULTA-PIPE SOURCE ({{ cadTelemetry?.label || 'spire.sculta' }})</span>
                  <span class="artifact-meta">Pure-Rust B-Rep Kernel &rarr; glTF 2.0</span>
                </div>
                <pre class="sculta-pre"><code>{{ cadTelemetry?.code || '# Connecting to Sculta kernel...' }}</code></pre>
              </div>
            </div>
          </div>

          <!-- TAB 1: FIRST-PRINCIPLES MATH & OVER-ENGINEERING SATIRE -->
          <div slot="tab-1" class="math-tab">
            <div class="comparison-banner">
              <div class="comp-box">
                <span class="comp-eyebrow">// TEXTBOOK IMPLEMENTATION</span>
                <h3><code>console.log("Hello, World!")</code></h3>
                <p>1 line of code &middot; 0 containers &middot; 0 triangles &middot; ~0.002 ms execution.</p>
              </div>
              <div class="comp-box highlight">
                <span class="comp-eyebrow">// THIS "SIMPLE" PORTFOLIO EDITION</span>
                <h3>Dedicated Cloud Run Pod + Sculta Rust CAD + WebGL</h3>
                <p>
                  6-service Cloud Run mesh &middot; watertight boolean CSG hardware fabrication &middot;
                  2K NASA Blue Marble normal/specular maps &middot; GLSL Rayleigh atmosphere &middot;
                  quaternion orbital slerp &middot; live 3D frustum projection.
                </p>
              </div>
            </div>

            <div class="math-cards">
              <div class="math-card">
                <span class="math-index">01 // SPHERICAL GEODESY</span>
                <h4>UV-Aligned Spherical &rarr; Cartesian</h4>
                <p>
                  Three.js <code>SphereGeometry</code> maps equirectangular UVs with Prime Meridian
                  (<code>lon = 0&deg;</code>) along <code>+X</code> and <code>-90&deg;W</code> along
                  <code>+Z</code>. Aligning geographic coordinates <code>(&phi;, &lambda;)</code>
                  without a 90&deg; Pacific offset requires:
                </p>
                <pre class="math-pre"><code>x =  R * cos(&phi;) * cos(&lambda;)
y =  R * sin(&phi;)
z = -R * cos(&phi;) * sin(&lambda;)</code></pre>
              </div>

              <div class="math-card">
                <span class="math-index">02 // ORBITAL TRAJECTORY</span>
                <h4>Quaternion Slerp + Parabolic Cruise</h4>
                <p>
                  Linearly interpolating 3D camera coordinates across Earth tunnels straight through
                  the planetary core. Instead, we slerp unit direction quaternions and add a sine
                  altitude arc proportional to great-circle angle <code>&Omega;</code>:
                </p>
                <pre class="math-pre"><code>u(t) = slerp(u0, u1, ease(t))
r(t) = lerp(r0, r1, ease(t)) + sin(&pi; * ease(t)) * (&Omega; / &pi;) * h</code></pre>
              </div>

              <div class="math-card">
                <span class="math-index">03 // HUD PROJECTION &amp; OCCLUSION</span>
                <h4>Frustum NDC Mapping + Horizon Dot Product</h4>
                <p>
                  Every frame, the 3D apex of Sculta's <code>.glb</code> beacon is projected through
                  <code>camera.projectionMatrix</code> into DOM pixels, while surface-normal dot
                  product hides the card smoothly when Earth's curvature occludes your city:
                </p>
                <pre class="math-pre"><code>ndc = worldTip.clone().project(camera)
visible = dot(surfaceNormal, normalize(camPos - anchor)) &gt; 0</code></pre>
              </div>
            </div>
          </div>
        </base-tabs>
      </ClientOnly>
    </section>
  </div>
</template>

<style scoped>
.hello-world-page {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  width: 100%;
  min-width: 0;
}

.workbench-header {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.header-top-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  flex-wrap: wrap;
}

.meta-badges {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-wrap: wrap;
}

.simple-pill {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  padding: 0.2rem 0.62rem;
  border-radius: var(--radius-sm);
  background: rgba(52, 211, 153, 0.14);
  color: var(--status-success);
  border: 1px solid rgba(52, 211, 153, 0.38);
}

.domain-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
}

.title-row h1 {
  font-size: clamp(2rem, 3.8vw, 2.8rem);
  font-weight: 800;
  letter-spacing: -0.03em;
  margin: 0 0 var(--space-2) 0;
}

.lead {
  margin: 0;
  max-width: 78ch;
  font-size: 1rem;
  line-height: 1.65;
  color: var(--text-muted);
}

.lead code {
  font-size: 0.9rem;
  padding: 0.12rem 0.4rem;
  border-radius: 4px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  color: var(--brand-primary);
  overflow-wrap: anywhere;
}

/* Orbital Globe Shell */
.globe-shell {
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: #05070b;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
}

.globe-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  flex-wrap: wrap;
  padding: 0.65rem 1rem;
  background: rgba(12, 15, 21, 0.92);
  border-bottom: 1px solid var(--border-color);
  font-family: var(--font-mono);
  font-size: 0.75rem;
}

.toolbar-cluster {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.hud-tag {
  color: var(--brand-secondary);
  font-weight: 600;
  letter-spacing: 0.06em;
}

.hud-stat {
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.hud-stat strong {
  color: var(--text-main);
  font-weight: 600;
}

.hud-stat.hud-ok {
  color: var(--status-success);
}

.hud-sep {
  color: var(--border-strong);
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.hud-btn {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  font-weight: 600;
  padding: 0.3rem 0.68rem;
  border-radius: var(--radius-sm);
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  color: var(--text-muted);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.hud-btn:hover:not(:disabled) {
  color: var(--brand-primary);
  border-color: var(--brand-primary-border);
  background: var(--brand-primary-soft);
}

.hud-btn.active {
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
  background: var(--brand-secondary-soft);
}

.hud-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

/* Main 3D Stage */
.globe-stage {
  position: relative;
  width: 100%;
  height: clamp(460px, 62vh, 640px);
  background:
    radial-gradient(circle at 50% 48%, rgba(28, 64, 110, 0.22) 0%, rgba(5, 7, 11, 0.98) 68%);
  overflow: hidden;
  user-select: none;
}

.webgl-mount {
  width: 100%;
  height: 100%;
  cursor: grab;
}

.webgl-mount:active {
  cursor: grabbing;
}

.stage-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.65rem;
  padding: var(--space-6);
  background: rgba(5, 7, 11, 0.84);
  backdrop-filter: blur(8px);
  text-align: center;
  z-index: 15;
}

.orbital-spinner {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: 2px solid rgba(86, 204, 242, 0.2);
  border-top-color: var(--brand-primary);
  border-right-color: var(--brand-secondary);
  animation: orbit-spin 0.95s linear infinite;
  margin-bottom: 0.35rem;
}

@keyframes orbit-spin {
  to {
    transform: rotate(360deg);
  }
}

.overlay-eyebrow {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
}

.overlay-title {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 600;
  color: var(--text-main);
}

.overlay-copy {
  margin: 0 0 0.5rem 0;
  max-width: 52ch;
  font-size: 0.88rem;
  color: var(--text-muted);
}

/* Projected Floating "Hello, World!" Info Card */
.projected-hello-anchor {
  position: absolute;
  transform: translate(-50%, -100%);
  z-index: 10;
  pointer-events: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  will-change: left, top, opacity;
}

.hello-glass-card {
  pointer-events: auto;
  min-width: 245px;
  max-width: 320px;
  --card-bg: rgba(11, 16, 24, 0.78);
  filter: drop-shadow(0 16px 34px rgba(0, 0, 0, 0.65));
}

.hello-fallback-card {
  pointer-events: auto;
  padding: 0.75rem 1rem;
  border-radius: 14px;
  background: rgba(11, 16, 24, 0.86);
  border: 1px solid var(--brand-primary-border);
}

.hello-box-inner {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.hello-meta-line {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-family: var(--font-mono);
  font-size: 0.66rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}

.lock-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--brand-primary);
  box-shadow: 0 0 8px var(--brand-primary);
  flex-shrink: 0;
}

.lock-dot.precise {
  background: var(--status-success);
  box-shadow: 0 0 9px var(--status-success);
}

.lock-dot.preset {
  background: var(--brand-secondary);
  box-shadow: 0 0 8px var(--brand-secondary);
}

.lock-tier {
  color: var(--brand-primary);
}

.lock-acc {
  margin-left: auto;
  color: var(--text-subtle);
}

.hello-greeting {
  font-size: 1.48rem;
  font-weight: 800;
  letter-spacing: -0.025em;
  line-height: 1.15;
  color: #ffffff;
  text-shadow: 0 0 22px rgba(86, 204, 242, 0.38);
  padding: 0.1rem 0;
}

.hello-coords-line {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.65rem;
  flex-wrap: wrap;
  font-family: var(--font-mono);
  font-size: 0.71rem;
  padding-top: 0.25rem;
  border-top: 1px solid rgba(255, 255, 255, 0.09);
}

.place-name {
  color: var(--text-main);
  font-weight: 600;
}

.coord-readout {
  color: var(--brand-secondary);
  font-variant-numeric: tabular-nums;
}

/* Stage 2 Precision GPS Prompt inside Info Card */
.precision-prompt {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  margin-top: 0.32rem;
  padding-top: 0.38rem;
  border-top: 1px dashed rgba(86, 204, 242, 0.24);
}

.gps-upgrade-btn {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
  padding: 0.32rem 0.55rem;
  border-radius: 6px;
  background: rgba(86, 204, 242, 0.14);
  border: 1px solid rgba(86, 204, 242, 0.38);
  color: var(--brand-primary);
  font-family: var(--font-mono);
  font-size: 0.69rem;
  font-weight: 600;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.gps-upgrade-btn:hover:not(:disabled) {
  background: rgba(249, 115, 22, 0.18);
  border-color: rgba(249, 115, 22, 0.5);
  color: var(--brand-secondary);
}

.gps-upgrade-btn:disabled {
  opacity: 0.6;
  cursor: wait;
}

.gps-dismiss-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 5px;
  background: transparent;
  border: 1px solid transparent;
  color: var(--text-subtle);
  font-size: 0.95rem;
  line-height: 1;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.gps-dismiss-btn:hover {
  color: var(--text-main);
  background: rgba(255, 255, 255, 0.08);
}

.gps-note {
  margin: 0.2rem 0 0 0;
  font-family: var(--font-mono);
  font-size: 0.66rem;
  color: var(--text-subtle);
}

.anchor-leader {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.leader-line {
  width: 1.5px;
  height: 18px;
  background: linear-gradient(to bottom, rgba(86, 204, 242, 0.85), rgba(249, 115, 22, 0.9));
}

.leader-pip {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--brand-secondary);
  box-shadow: 0 0 10px var(--brand-secondary);
}

.stage-corner-note {
  position: absolute;
  right: 0.9rem;
  bottom: 0.75rem;
  padding: 0.24rem 0.6rem;
  border-radius: 999px;
  background: rgba(9, 11, 15, 0.72);
  border: 1px solid rgba(255, 255, 255, 0.08);
  font-family: var(--font-mono);
  font-size: 0.68rem;
  color: var(--text-subtle);
  pointer-events: none;
}

/* Footer Controls Strip */
.globe-footer-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  flex-wrap: wrap;
  padding: 0.75rem 1rem;
  background: var(--bg-secondary);
  border-top: 1px solid var(--border-color);
}

.footer-group {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  flex-wrap: wrap;
}

.footer-label {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-subtle);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.pill-row {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.choice-pill {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.38rem;
  max-width: 100%;
  padding: 0.32rem 0.65rem;
  border-radius: var(--radius-sm);
  background: var(--bg-tertiary);
  border: 1px solid var(--border-color);
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 500;
  text-align: left;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.choice-pill:hover:not(:disabled) {
  color: var(--text-main);
  border-color: var(--border-strong);
}

.choice-pill.active {
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
  border-color: var(--brand-primary-border);
  font-weight: 600;
}

.choice-pill.recompile-pill {
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
  background: var(--brand-secondary-soft);
}

.choice-pill.recompile-pill:hover:not(:disabled) {
  border-color: var(--brand-secondary);
}

.choice-pill:disabled {
  opacity: 0.48;
  cursor: not-allowed;
}

.pill-sub {
  font-size: 0.64rem;
  opacity: 0.72;
}

/* Engineering Inspector Section */
.inspector-section {
  min-width: 0;
  padding-top: var(--space-2);
}

.tab-content-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: var(--space-4);
  align-items: start;
  min-width: 0;
}

.cad-visuals-col,
.cad-code-col {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}

.artifact-panel,
.code-panel {
  min-width: 0;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.artifact-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  flex-wrap: wrap;
  padding: 0.6rem 0.9rem;
  background: var(--code-bg);
  border-bottom: 1px solid var(--border-subtle);
  font-family: var(--font-mono);
  font-size: 0.72rem;
}

.artifact-eyebrow {
  color: var(--brand-secondary);
  font-weight: 600;
  letter-spacing: 0.05em;
  overflow-wrap: anywhere;
}

.artifact-meta {
  color: var(--text-subtle);
}

.blueprint-frame,
.studio-frame {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.75rem;
  background: #0a0e14;
  min-height: 220px;
}

.blueprint-img {
  width: 100%;
  height: auto;
  border-radius: var(--radius-sm);
  background: #ffffff;
}

.studio-img {
  max-width: 100%;
  max-height: 290px;
  width: auto;
  height: auto;
  border-radius: var(--radius-sm);
}

.invariants-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  min-width: 0;
}

.inv-card {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
  padding: 0.8rem 0.95rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
}

.inv-label {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-subtle);
}

.inv-value {
  font-family: var(--font-mono);
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
}

.inv-value.ok {
  color: var(--status-success);
}

.inv-sub {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  color: var(--text-muted);
}

.parts-table-wrap {
  min-width: 0;
  max-width: 100%;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.parts-table {
  width: 100%;
  border-collapse: collapse;
  font-family: var(--font-mono);
  font-size: 0.75rem;
}

.parts-table th,
.parts-table td {
  padding: 0.5rem 0.75rem;
  text-align: left;
  border-bottom: 1px solid var(--border-subtle);
}

.parts-table th {
  background: var(--code-bg);
  color: var(--text-subtle);
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.parts-table tbody tr:last-child td {
  border-bottom: none;
}

.part-name {
  color: var(--brand-primary);
  font-weight: 600;
}

.part-wt {
  color: var(--status-success);
}

.sculta-pre {
  margin: 0;
  padding: 0.95rem 1rem;
  max-width: 100%;
  max-height: 360px;
  overflow: auto;
  -webkit-overflow-scrolling: touch;
  background: var(--code-bg);
  color: #dbe6f5;
  font-size: 0.76rem;
  line-height: 1.55;
}

/* Tab 1: Math & Satire */
.math-tab {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}

.comparison-banner {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
  min-width: 0;
}

.comp-box {
  min-width: 0;
  padding: var(--space-4);
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
}

.comp-box.highlight {
  border-color: var(--brand-primary-border);
  background: linear-gradient(135deg, rgba(86, 204, 242, 0.08), rgba(249, 115, 22, 0.06));
}

.comp-eyebrow {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--brand-secondary);
  margin-bottom: 0.35rem;
}

.comp-box h3 {
  font-size: 1.08rem;
  margin: 0 0 0.4rem 0;
  overflow-wrap: anywhere;
}

.comp-box p {
  margin: 0;
  font-size: 0.88rem;
  color: var(--text-muted);
  line-height: 1.55;
}

.math-cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
  min-width: 0;
}

.math-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: var(--space-4);
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
}

.math-index {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  color: var(--brand-primary);
  margin-bottom: 0.35rem;
}

.math-card h4 {
  font-size: 1.02rem;
  margin: 0 0 0.5rem 0;
}

.math-card p {
  font-size: 0.87rem;
  color: var(--text-muted);
  line-height: 1.55;
  margin: 0 0 0.85rem 0;
  flex-grow: 1;
  overflow-wrap: break-word;
}

.math-pre {
  margin: 0;
  padding: 0.65rem 0.8rem;
  width: 100%;
  max-width: 100%;
  border-radius: var(--radius-sm);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  color: var(--brand-primary);
  font-size: 0.75rem;
  line-height: 1.5;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

@media (max-width: 960px) {
  .tab-content-grid,
  .comparison-banner,
  .math-cards {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 640px) {
  .hello-world-page {
    gap: var(--space-4);
  }

  .globe-toolbar {
    padding: 0.6rem 0.75rem;
  }

  .toolbar-actions {
    width: 100%;
  }

  .hud-btn {
    flex: 1;
    text-align: center;
  }

  .globe-stage {
    height: 360px;
  }

  .stage-overlay {
    padding: var(--space-4);
  }

  .stage-corner-note {
    left: 0.75rem;
    right: 0.75rem;
    text-align: center;
    font-size: 0.64rem;
  }

  .globe-footer-bar {
    flex-direction: column;
    align-items: stretch;
    gap: 0.85rem;
    padding: 0.75rem;
  }

  .footer-group {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.45rem;
  }

  .invariants-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .comp-box,
  .math-card {
    padding: var(--space-3);
  }

  .math-pre {
    font-size: 0.7rem;
    padding: 0.55rem 0.65rem;
  }

  .sculta-pre {
    font-size: 0.7rem;
    padding: 0.75rem;
  }

  .hello-glass-card {
    min-width: 215px;
    max-width: 268px;
  }

  .hello-greeting {
    font-size: 1.25rem;
  }
}
</style>
