import http from 'node:http'
import fs from 'node:fs/promises'
import net from 'node:net'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { loadSculta } from 'sculta-3d'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const DIST_DIR = path.resolve(__dirname, '../dist')
const PORT = Number(process.env.PORT || 8080)
const STARTED_AT = Date.now()

/**
 * Parametric Sculta-Pipe (wrong-nebula/sculta) B-Rep / polyhedral CAD assemblies.
 * Every assembly is evaluated with `strict: true` (watertight manifold solids,
 * zero non-manifold edges) and exported as a multi-node PBR glTF 2.0 (.glb),
 * a 1200x900 dimensioned engineering blueprint (.svg), and a 4-view zero-GPU
 * studio render (.png) — all for the sole purpose of printing "Hello, World!".
 */
const CAD_PRESETS = {
  spire: {
    id: 'spire',
    label: 'Mk.IV Orbital Greeting Spire',
    tagline: '6-bolt hex titanium plinth, dual-axis gyro gimbals & extruded 3D HELLO plaque',
    code: `# Mk.IV Orbital Greeting Spire (Sculta-Pipe, Z-up, meters)
def ring(n, r, z=0) = [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n)]

_bolt = cyl(0.10, 0.80, segs=20)
plinth = cyl(1.15, 0.24, segs=6, z0=0)
  | bevel(top_rim, 0.05)
  | cut(_bolt, at=ring(6, 0.84, 0.12))
  | mat("titanium_base", color=(0.16, 0.20, 0.27), metallic=0.88, roughness=0.28)

collar = pipe(0.66, 0.40, 0.22, segs=32, z0=0.24)
  | mat("anodized_orange", color=(0.98, 0.45, 0.09), metallic=0.65, roughness=0.32)

mast = cone(0.24, 0.07, 1.80, segs=28)
  | align_z0(0.44)
  | mat("brushed_alloy", color=(0.72, 0.78, 0.86), metallic=0.92, roughness=0.22)

gimbal_a = torus(0.62, 0.045, segs=36, rings=16)
  | rot(28, 16, 0)
  | move(0, 0, 1.75)
  | mat("gimbal_ring_a", color=(0.98, 0.45, 0.09), metallic=0.80, roughness=0.26)

gimbal_b = torus(0.46, 0.038, segs=36, rings=16)
  | rot(-34, 24, 0)
  | move(0, 0, 2.28)
  | mat("gimbal_ring_b", color=(0.34, 0.80, 0.95), metallic=0.75, roughness=0.25)

emitter = icosphere(0.22, subdiv=2, at=(0, 0, 2.28))
  | mat("plasma_core", color=(0.34, 0.80, 0.95), metallic=0.10, roughness=0.15, emissive=(0.34, 0.80, 0.95), emissive_strength=2.4)

plaque = text3d("HELLO", height=0.28, depth=0.09)
  | rot(90, 0, 0)
  | align(x, center, 0)
  | align(y, center, -0.76)
  | align_z0(0.24)
  | mat("hello_plaque", color=(0.94, 0.96, 0.99), metallic=0.35, roughness=0.30, emissive=(0.34, 0.80, 0.95), emissive_strength=0.6)`,
  },

  dish: {
    id: 'dish',
    label: 'DSN-01 Parabolic Greeting Array',
    tagline: '18-tooth involute spur azimuth gear, shelled parabolic dish & WORLD telemetry tag',
    code: `# DSN-01 Parabolic Greeting Array (Sculta-Pipe, Z-up, meters)
def corners(d, z=0) = [(-d, -d, z), (-d, d, z), (d, -d, z), (d, d, z)]

_bore = cyl(0.11, 0.80, segs=20)
pedestal = box(1.75, 1.75, 0.24, z0=0)
  | bevel(vertical, 0.22, segs=2)
  | cut(_bore, at=corners(0.62, 0.12))
  | mat("dish_pedestal", color=(0.15, 0.19, 0.26), metallic=0.86, roughness=0.30)

azimuth_gear = gear(18, module=0.09, h=0.20, bore=0.24, z0=0.24)
  | mat("spur_drive", color=(0.98, 0.45, 0.09), metallic=0.82, roughness=0.28)

pillar = cyl(0.22, 1.05, segs=28, z0=0.44)
  | mat("dish_column", color=(0.68, 0.75, 0.84), metallic=0.90, roughness=0.24)

dish_shell = cone(0.22, 0.92, 0.46, segs=36)
  | shell(0.07, open_top=true)
  | rot(-28, 0, 0)
  | move(0, -0.10, 1.55)
  | mat("parabolic_dish", color=(0.86, 0.90, 0.95), metallic=0.78, roughness=0.26)

feed_core = icosphere(0.15, subdiv=2, at=(0, 0.24, 2.08))
  | mat("telemetry_feed", color=(0.34, 0.80, 0.95), metallic=0.10, roughness=0.15, emissive=(0.34, 0.80, 0.95), emissive_strength=2.5)

world_tag = text3d("WORLD", height=0.26, depth=0.08)
  | rot(90, 0, 0)
  | align(x, center, 0)
  | align(y, center, -0.70)
  | align_z0(0.24)
  | mat("world_plaque", color=(0.94, 0.96, 0.99), metallic=0.35, roughness=0.30, emissive=(0.98, 0.45, 0.09), emissive_strength=0.5)`,
  },

  monolith: {
    id: 'monolith',
    label: 'ISO-10303 Threaded Greeting Monolith',
    tagline: '8-bolt octagonal flange, helical screw thread & obsidian HI beacon slab',
    code: `# ISO-10303 Threaded Greeting Monolith (Sculta-Pipe, Z-up, meters)
def ring(n, r, z=0) = [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n), z) for i in range(n)]

_bolt = cyl(0.09, 0.80, segs=18)
flange = cyl(1.08, 0.24, segs=8, z0=0)
  | cut(_bolt, at=ring(8, 0.80, 0.12))
  | mat("octa_flange", color=(0.16, 0.20, 0.27), metallic=0.88, roughness=0.28)

helix = thread(0.28, 0.38, 0.20, 5, segs=28)
  | align_z0(0.22)
  | mat("titanium_thread", color=(0.98, 0.45, 0.09), metallic=0.85, roughness=0.25)

slab = box(0.96, 0.34, 1.48)
  | bevel(vertical, 0.08, segs=2)
  | align_z0(1.18)
  | mat("obsidian_monolith", color=(0.10, 0.13, 0.18), metallic=0.72, roughness=0.22)

crown = torus(0.42, 0.04, segs=32, rings=14, at=(0, 0, 2.95))
  | mat("crown_ring", color=(0.68, 0.76, 0.85), metallic=0.90, roughness=0.20)

beacon = icosphere(0.18, subdiv=2, at=(0, 0, 2.95))
  | mat("beacon_eye", color=(0.34, 0.80, 0.95), metallic=0.10, roughness=0.15, emissive=(0.34, 0.80, 0.95), emissive_strength=2.4)

label = text3d("HI", height=0.42, depth=0.10)
  | rot(90, 0, 0)
  | align(x, center, 0)
  | align(y, center, -0.20)
  | move(0, 0, 1.72)
  | mat("hi_glyph", color=(0.34, 0.80, 0.95), metallic=0.30, roughness=0.25, emissive=(0.34, 0.80, 0.95), emissive_strength=1.4)`,
  },
}

/**
 * Deterministic offline fallback table mapping IANA timezones to regional
 * coordinates so silent location acquisition works even in air-gapped networks.
 */
const TIMEZONE_CENTROIDS = {
  'America/Denver': { city: 'Salt Lake City', region: 'UT', country: 'US', lat: 40.7608, lon: -111.891 },
  'America/Boise': { city: 'Boise', region: 'ID', country: 'US', lat: 43.615, lon: -116.2023 },
  'America/Phoenix': { city: 'Phoenix', region: 'AZ', country: 'US', lat: 33.4484, lon: -112.074 },
  'America/Los_Angeles': { city: 'San Francisco', region: 'CA', country: 'US', lat: 37.7749, lon: -122.4194 },
  'America/Vancouver': { city: 'Vancouver', region: 'BC', country: 'CA', lat: 49.2827, lon: -123.1207 },
  'America/Anchorage': { city: 'Anchorage', region: 'AK', country: 'US', lat: 61.2181, lon: -149.9003 },
  'Pacific/Honolulu': { city: 'Honolulu', region: 'HI', country: 'US', lat: 21.3069, lon: -157.8583 },
  'America/Chicago': { city: 'Chicago', region: 'IL', country: 'US', lat: 41.8781, lon: -87.6298 },
  'America/Mexico_City': { city: 'Mexico City', region: 'CDMX', country: 'MX', lat: 19.4326, lon: -99.1332 },
  'America/New_York': { city: 'New York', region: 'NY', country: 'US', lat: 40.7128, lon: -74.006 },
  'America/Toronto': { city: 'Toronto', region: 'ON', country: 'CA', lat: 43.6532, lon: -79.3832 },
  'America/Sao_Paulo': { city: 'São Paulo', region: 'SP', country: 'BR', lat: -23.5505, lon: -46.6333 },
  'America/Argentina/Buenos_Aires': { city: 'Buenos Aires', region: 'BA', country: 'AR', lat: -34.6037, lon: -58.3816 },
  'America/Bogota': { city: 'Bogotá', region: 'DC', country: 'CO', lat: 4.711, lon: -74.0721 },
  'Europe/London': { city: 'London', region: 'ENG', country: 'GB', lat: 51.5074, lon: -0.1278 },
  'Europe/Dublin': { city: 'Dublin', region: 'L', country: 'IE', lat: 53.3498, lon: -6.2603 },
  'Europe/Paris': { city: 'Paris', region: 'IDF', country: 'FR', lat: 48.8566, lon: 2.3522 },
  'Europe/Berlin': { city: 'Berlin', region: 'BE', country: 'DE', lat: 52.52, lon: 13.405 },
  'Europe/Amsterdam': { city: 'Amsterdam', region: 'NH', country: 'NL', lat: 52.3676, lon: 4.9041 },
  'Europe/Madrid': { city: 'Madrid', region: 'MD', country: 'ES', lat: 40.4168, lon: -3.7038 },
  'Europe/Rome': { city: 'Rome', region: 'LAZ', country: 'IT', lat: 41.9028, lon: 12.4964 },
  'Europe/Zurich': { city: 'Zürich', region: 'ZH', country: 'CH', lat: 47.3769, lon: 8.5417 },
  'Europe/Stockholm': { city: 'Stockholm', region: 'AB', country: 'SE', lat: 59.3293, lon: 18.0686 },
  'Europe/Warsaw': { city: 'Warsaw', region: 'MZ', country: 'PL', lat: 52.2297, lon: 21.0122 },
  'Asia/Tokyo': { city: 'Tokyo', region: '13', country: 'JP', lat: 35.6762, lon: 139.6503 },
  'Asia/Seoul': { city: 'Seoul', region: '11', country: 'KR', lat: 37.5665, lon: 126.978 },
  'Asia/Shanghai': { city: 'Shanghai', region: 'SH', country: 'CN', lat: 31.2304, lon: 121.4737 },
  'Asia/Hong_Kong': { city: 'Hong Kong', region: 'HK', country: 'HK', lat: 22.3193, lon: 114.1694 },
  'Asia/Taipei': { city: 'Taipei', region: 'TPE', country: 'TW', lat: 25.033, lon: 121.5654 },
  'Asia/Singapore': { city: 'Singapore', region: 'SG', country: 'SG', lat: 1.3521, lon: 103.8198 },
  'Asia/Kolkata': { city: 'Bengaluru', region: 'KA', country: 'IN', lat: 12.9716, lon: 77.5946 },
  'Asia/Dubai': { city: 'Dubai', region: 'DU', country: 'AE', lat: 25.2048, lon: 55.2708 },
  'Australia/Sydney': { city: 'Sydney', region: 'NSW', country: 'AU', lat: -33.8688, lon: 151.2093 },
  'Australia/Melbourne': { city: 'Melbourne', region: 'VIC', country: 'AU', lat: -37.8136, lon: 144.9631 },
  'Pacific/Auckland': { city: 'Auckland', region: 'AUK', country: 'NZ', lat: -36.8485, lon: 174.7633 },
}

const MIME_TYPES = {
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.glb': 'model/gltf-binary',
}

const DEFAULT_CORS_ORIGINS = [
  'https://host-app-924816119236.us-central1.run.app',
  'http://localhost:3000',
  'http://127.0.0.1:3000',
]

const ALLOWED_CORS_ORIGINS = new Set(
  (process.env.CORS_ORIGINS || '')
    .split(',')
    .map(o => o.trim().replace(/\/+$/, ''))
    .filter(Boolean)
)
if (ALLOWED_CORS_ORIGINS.size === 0) {
  for (const origin of DEFAULT_CORS_ORIGINS) {
    ALLOWED_CORS_ORIGINS.add(origin)
  }
}

function buildCorsHeaders(req) {
  const headers = {
    'Access-Control-Allow-Methods': 'GET, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Accept',
    'Access-Control-Expose-Headers':
      'X-Sculta-Exec-Ms, X-Sculta-Watertight, X-Sculta-NonManifold, X-Sculta-Verts, X-Sculta-Tris, X-Sculta-Genus',
    'X-Content-Type-Options': 'nosniff',
  }
  const origin = typeof req?.headers?.origin === 'string' ? req.headers.origin.replace(/\/+$/, '') : ''
  if (ALLOWED_CORS_ORIGINS.has('*')) {
    headers['Access-Control-Allow-Origin'] = '*'
  } else if (origin && ALLOWED_CORS_ORIGINS.has(origin)) {
    headers['Access-Control-Allow-Origin'] = origin
    headers['Vary'] = 'Origin'
  }
  return headers
}

const FRESH_CAD_COOLDOWN_MS = 30_000
const MAX_IP_GEO_CACHE_ENTRIES = 1000
let scultaEnginePromise = null
const compiledCadCache = new Map()
const lastFreshCompileByPreset = new Map()
const ipGeoCache = new Map()

function getScultaEngine() {
  if (!scultaEnginePromise) {
    scultaEnginePromise = loadSculta()
  }
  return scultaEnginePromise
}

async function compileCadPreset(presetKey, forceFresh = false) {
  const preset = CAD_PRESETS[presetKey] ?? CAD_PRESETS.spire
  if (compiledCadCache.has(preset.id)) {
    if (!forceFresh) {
      return compiledCadCache.get(preset.id)
    }
    const allowFresh = process.env.ALLOW_FRESH_CAD === '1'
    const lastFresh = lastFreshCompileByPreset.get(preset.id) || 0
    if (!allowFresh && Date.now() - lastFresh < FRESH_CAD_COOLDOWN_MS) {
      return compiledCadCache.get(preset.id)
    }
    lastFreshCompileByPreset.set(preset.id, Date.now())
  }

  const engine = await getScultaEngine()
  const session = engine.createSession()
  const wallStart = performance.now()

  try {
    const obs = session.eval(preset.code, { strict: true })
    if (!obs.ok) {
      throw new Error(`Sculta strict verification failed: ${obs.text}`)
    }

    const glb = Buffer.from(session.exportSceneBytes())
    const svg = session.exportSceneSvg()
    const png = Buffer.from(session.exportScenePngBytes(512))
    const elapsedMs = Number((performance.now() - wallStart).toFixed(2))

    const partNames = Object.keys(obs.parts || {})
    let totalVerts = 0
    let totalFaces = 0
    let totalTris = 0
    let totalGenus = 0
    let totalVolume = 0
    let totalArea = 0
    let allWatertight = true
    let totalNonManifold = 0

    for (const name of partNames) {
      const inv = obs.parts[name]
      totalVerts += inv.verts || 0
      totalFaces += inv.faces || 0
      totalTris += inv.tris || 0
      totalGenus += Math.max(0, inv.genus || 0)
      totalVolume += inv.volume || 0
      totalArea += inv.surface_area || 0
      if (!inv.watertight) allWatertight = false
      totalNonManifold += inv.non_manifold_edges || 0
    }

    const artifact = {
      id: preset.id,
      label: preset.label,
      tagline: preset.tagline,
      code: preset.code,
      scultaElapsedMs: Number((obs.elapsed_ms || elapsedMs).toFixed(2)),
      totalCompileMs: elapsedMs,
      compiledAt: new Date().toISOString(),
      glb,
      svg,
      png,
      totals: {
        parts: partNames.length,
        verts: totalVerts,
        faces: totalFaces,
        tris: totalTris,
        watertight: allWatertight,
        nonManifoldEdges: totalNonManifold,
        genus: totalGenus,
        volume: Number(totalVolume.toFixed(4)),
        surfaceArea: Number(totalArea.toFixed(4)),
        glbBytes: glb.byteLength,
        svgBytes: Buffer.byteLength(svg, 'utf-8'),
        pngBytes: png.byteLength,
      },
      parts: obs.parts,
      observationText: obs.text,
    }

    compiledCadCache.set(preset.id, artifact)
    return artifact
  } finally {
    session.free()
  }
}

function isPrivateOrLocalIp(ip) {
  if (!ip) return true
  const cleaned = ip.replace(/^::ffff:/i, '').trim().toLowerCase()
  if (cleaned === 'localhost' || cleaned === '::1' || cleaned === '::') return true
  const ipVersion = net.isIP(cleaned)
  if (ipVersion === 0) return true
  if (ipVersion === 4) {
    const octets = cleaned.split('.').map(Number)
    const [a, b] = octets
    return (
      a === 0 ||
      a === 10 ||
      a === 127 ||
      (a === 169 && b === 254) ||
      (a === 172 && b >= 16 && b <= 31) ||
      (a === 192 && b === 168) ||
      (a === 100 && b >= 64 && b <= 127)
    )
  }
  return (
    cleaned.startsWith('fc') ||
    cleaned.startsWith('fd') ||
    cleaned.startsWith('fe8') ||
    cleaned.startsWith('fe9') ||
    cleaned.startsWith('fea') ||
    cleaned.startsWith('feb')
  )
}

function setIpGeoCache(key, value) {
  if (ipGeoCache.has(key)) {
    ipGeoCache.delete(key)
  } else if (ipGeoCache.size >= MAX_IP_GEO_CACHE_ENTRIES) {
    const oldestKey = ipGeoCache.keys().next().value
    if (oldestKey !== undefined) {
      ipGeoCache.delete(oldestKey)
    }
  }
  ipGeoCache.set(key, value)
}

async function resolveSilentCoarseLocation(req, urlObj) {
  // 1. Google Cloud Run / App Engine edge geolocation headers (0 ms, zero network)
  const gcpLatLong = String(req.headers['x-appengine-citylatlong'] || '').trim()
  if (gcpLatLong.includes(',')) {
    const [latStr, lonStr] = gcpLatLong.split(',')
    const lat = Number(latStr)
    const lon = Number(lonStr)
    if (Number.isFinite(lat) && Number.isFinite(lon) && (lat !== 0 || lon !== 0)) {
      const rawCity = String(req.headers['x-appengine-city'] || '').trim()
      const city = rawCity
        ? rawCity.replace(/\b\w/g, c => c.toUpperCase())
        : 'Edge Gateway'
      const region = String(req.headers['x-appengine-region'] || '').toUpperCase()
      const country = String(req.headers['x-appengine-country'] || '').toUpperCase()

      return {
        greeting: 'Hello, World!',
        precision: 'coarse',
        source: 'cloud-run-edge-headers',
        city,
        region,
        country,
        lat: Number(lat.toFixed(4)),
        lon: Number(lon.toFixed(4)),
        accuracyKm: 25,
      }
    }
  }

  // 2. Coarse IP Geodesy (read rightmost proxy-appended IP on Cloud Run GFE)
  const xffParts = String(req.headers['x-forwarded-for'] || '')
    .split(',')
    .map(p => p.trim())
    .filter(Boolean)
  const remoteIp = xffParts[xffParts.length - 1] || req.socket?.remoteAddress || ''
  const normalizedIp = remoteIp.replace(/^::ffff:/i, '').trim()
  const cacheKey = isPrivateOrLocalIp(normalizedIp) ? '__egress__' : normalizedIp

  const cached = ipGeoCache.get(cacheKey)
  if (cached && Date.now() - cached.ts < 15 * 60 * 1000) {
    return cached.data
  }

  try {
    const endpoint =
      cacheKey === '__egress__'
        ? 'https://ipwho.is/'
        : `https://ipwho.is/${encodeURIComponent(cacheKey)}`
    const resp = await fetch(endpoint, {
      signal: AbortSignal.timeout(1600),
      headers: { Accept: 'application/json' },
    })
    if (resp.ok) {
      const json = await resp.json()
      if (json && json.success !== false && Number.isFinite(json.latitude) && Number.isFinite(json.longitude)) {
        const result = {
          greeting: 'Hello, World!',
          precision: 'coarse',
          source: 'silent-ip-geodesy',
          city: String(json.city || 'Regional Node'),
          region: String(json.region_code || json.region || ''),
          country: String(json.country_code || json.country || ''),
          lat: Number(Number(json.latitude).toFixed(4)),
          lon: Number(Number(json.longitude).toFixed(4)),
          accuracyKm: 30,
        }
        setIpGeoCache(cacheKey, { ts: Date.now(), data: result })
        return result
      }
    }
  } catch {
    // Fall through cleanly to deterministic IANA timezone centroid
  }

  // 3. Deterministic IANA Timezone Centroid Fallback (offline-safe)
  const tz = String(urlObj.searchParams.get('tz') || '').trim()
  if (tz && TIMEZONE_CENTROIDS[tz]) {
    const hit = TIMEZONE_CENTROIDS[tz]
    return {
      greeting: 'Hello, World!',
      precision: 'coarse',
      source: 'iana-timezone-centroid',
      city: hit.city,
      region: hit.region,
      country: hit.country,
      lat: hit.lat,
      lon: hit.lon,
      accuracyKm: 85,
    }
  }

  // 4. Ultimate fallback: Null Island Orbital Buoy
  return {
    greeting: 'Hello, World!',
    precision: 'coarse',
    source: 'null-island-buoy',
    city: 'Null Island Station',
    region: 'Gulf of Guinea',
    country: 'INTL',
    lat: 0,
    lon: 0,
    accuracyKm: 120,
  }
}

function sendJson(req, res, statusCode, payload, extraHeaders = {}) {
  const body = Buffer.from(JSON.stringify(payload))
  res.writeHead(statusCode, {
    ...buildCorsHeaders(req),
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': body.byteLength,
    'Cache-Control': 'no-store',
    ...extraHeaders,
  })
  res.end(body)
}

async function serveStaticFile(req, res, urlPathname) {
  let decodedPath
  try {
    decodedPath = decodeURIComponent(urlPathname)
  } catch {
    sendJson(req, res, 400, { error: 'Malformed path encoding' })
    return
  }
  const safeRel = path.normalize(decodedPath).replace(/^(\.\.(\/|\\|$))+/, '')
  const resolved = path.resolve(DIST_DIR, `.${safeRel}`)
  if (resolved !== DIST_DIR && !resolved.startsWith(DIST_DIR + path.sep)) {
    sendJson(req, res, 403, { error: 'Forbidden path' })
    return
  }

  try {
    const stat = await fs.stat(resolved)
    if (!stat.isFile()) {
      sendJson(req, res, 404, { error: 'Not found' })
      return
    }
    const ext = path.extname(resolved).toLowerCase()
    const contentType = MIME_TYPES[ext] || 'application/octet-stream'
    const bytes = await fs.readFile(resolved)

    res.writeHead(200, {
      ...buildCorsHeaders(req),
      'Content-Type': contentType,
      'Content-Length': bytes.byteLength,
      'Cache-Control': ext === '.js' ? 'no-cache' : 'public, max-age=86400',
    })
    res.end(bytes)
  } catch {
    sendJson(req, res, 404, { error: 'Asset not found' })
  }
}

const server = http.createServer(async (req, res) => {
  const corsHeaders = buildCorsHeaders(req)
  if (req.method === 'OPTIONS') {
    res.writeHead(204, corsHeaders)
    res.end()
    return
  }

  const urlObj = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`)
  const pathname = urlObj.pathname

  try {
    if (pathname === '/health') {
      sendJson(req, res, 200, {
        status: 'ok',
        service: 'hello-world',
        level: 'Simple',
        payload: 'Hello, World!',
        cadEngine: 'sculta-3d (pure-Rust WASM B-Rep kernel)',
        scultaVersion: '0.4.7',
        presetsCached: compiledCadCache.size,
        uptimeSeconds: Math.round((Date.now() - STARTED_AT) / 1000),
      })
      return
    }

    if (pathname === '/locate') {
      const loc = await resolveSilentCoarseLocation(req, urlObj)
      sendJson(req, res, 200, loc)
      return
    }

    if (pathname === '/cad/presets') {
      sendJson(req, res, 200, {
        presets: Object.values(CAD_PRESETS).map(p => ({
          id: p.id,
          label: p.label,
          tagline: p.tagline,
        })),
      })
      return
    }

    if (
      pathname === '/cad/beacon.glb' ||
      pathname === '/cad/blueprint.svg' ||
      pathname === '/cad/preview.png' ||
      pathname === '/cad/telemetry'
    ) {
      const presetKey = urlObj.searchParams.get('preset') || 'spire'
      const fresh = urlObj.searchParams.get('fresh') === '1'
      const artifact = await compileCadPreset(presetKey, fresh)

      const scultaHeaders = {
        'X-Sculta-Exec-Ms': String(artifact.scultaElapsedMs),
        'X-Sculta-Watertight': String(artifact.totals.watertight),
        'X-Sculta-NonManifold': String(artifact.totals.nonManifoldEdges),
        'X-Sculta-Verts': String(artifact.totals.verts),
        'X-Sculta-Tris': String(artifact.totals.tris),
        'X-Sculta-Genus': String(artifact.totals.genus),
      }

      if (pathname === '/cad/beacon.glb') {
        res.writeHead(200, {
          ...corsHeaders,
          ...scultaHeaders,
          'Content-Type': 'model/gltf-binary',
          'Content-Length': artifact.glb.byteLength,
          'Cache-Control': fresh ? 'no-store' : 'public, max-age=300',
        })
        res.end(artifact.glb)
        return
      }

      if (pathname === '/cad/blueprint.svg') {
        const svgBuf = Buffer.from(artifact.svg, 'utf-8')
        res.writeHead(200, {
          ...corsHeaders,
          ...scultaHeaders,
          'Content-Type': 'image/svg+xml; charset=utf-8',
          'Content-Length': svgBuf.byteLength,
          'Cache-Control': fresh ? 'no-store' : 'public, max-age=300',
        })
        res.end(svgBuf)
        return
      }

      if (pathname === '/cad/preview.png') {
        res.writeHead(200, {
          ...corsHeaders,
          ...scultaHeaders,
          'Content-Type': 'image/png',
          'Content-Length': artifact.png.byteLength,
          'Cache-Control': fresh ? 'no-store' : 'public, max-age=300',
        })
        res.end(artifact.png)
        return
      }

      sendJson(
        req,
        res,
        200,
        {
          greeting: 'Hello, World!',
          preset: artifact.id,
          label: artifact.label,
          tagline: artifact.tagline,
          scultaVersion: '0.4.7',
          strict: true,
          scultaElapsedMs: artifact.scultaElapsedMs,
          totalCompileMs: artifact.totalCompileMs,
          compiledAt: artifact.compiledAt,
          totals: artifact.totals,
          parts: artifact.parts,
          observationText: artifact.observationText,
          code: artifact.code,
        },
        scultaHeaders
      )
      return
    }

    // Serve compiled Three.js globe bundle (/hello-globe.js) and NASA 2K textures (/textures/*)
    await serveStaticFile(req, res, pathname)
  } catch (err) {
    console.error('[hello-world] request error:', err)
    sendJson(req, res, 500, {
      error: 'Internal orbital fault',
    })
  }
})

// Pre-warm Sculta WASM kernel & CAD beacon presets on boot for instant Cloud Run wakeups
;(async () => {
  try {
    for (const key of Object.keys(CAD_PRESETS)) {
      await compileCadPreset(key, false)
    }
    console.log(`[hello-world] Pre-compiled ${compiledCadCache.size} watertight Sculta B-Rep CAD assemblies.`)
  } catch (err) {
    console.error('[hello-world] Sculta pre-warm warning:', err)
  }

  server.listen(PORT, '0.0.0.0', () => {
    console.log(`[hello-world] Orbital 'Hello, World!' service listening on http://0.0.0.0:${PORT}`)
  })
})()
