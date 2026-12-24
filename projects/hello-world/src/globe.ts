import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

export interface AnchorScreenProjection {
  x: number
  y: number
  visible: boolean
  occlusion: number
}

export interface GlobeFrameTelemetry {
  anchorScreen: AnchorScreenProjection
  cameraAltitudeKm: number
  cameraDistanceR: number
  isFlying: boolean
  fps: number
}

export interface CreateGlobeOptions {
  container: HTMLElement
  baseUrl: string
  initialLat?: number
  initialLon?: number
  onFrame?: (telemetry: GlobeFrameTelemetry) => void
}

export interface FlyToOptions {
  lat: number
  lon: number
  altitudeRadius?: number
  durationMs?: number
  onComplete?: () => void
}

export interface BeaconLoadStats {
  meshes: number
  triangles: number
}

export interface HelloWorldGlobeController {
  flyTo: (opts: FlyToOptions) => void
  loadBeaconGlb: (glbUrl: string) => Promise<BeaconLoadStats>
  recenter: (altitudeRadius?: number) => void
  setAutoOrbit: (enabled: boolean) => void
  resize: () => void
  dispose: () => void
}

const EARTH_RADIUS = 1.0
const EARTH_MEAN_RADIUS_KM = 6371
const DEG_TO_RAD = Math.PI / 180
const UP_AXIS = new THREE.Vector3(0, 1, 0)

/**
 * First-principles Spherical -> Cartesian conversion aligned strictly with
 * Three.js SphereGeometry equirectangular UV mapping:
 *   u = (lon + 180) / 360  -> phi_three = pi + lonRad
 *   v = (lat + 90) / 180   -> theta_three = pi/2 - latRad
 *
 * Substituting into SphereGeometry's vertex equation yields:
 *   x =  R * cos(lat) * cos(lon)
 *   y =  R * sin(lat)
 *   z = -R * cos(lat) * sin(lon)
 */
export function latLonToVector3(latDeg: number, lonDeg: number, radius = EARTH_RADIUS): THREE.Vector3 {
  const lat = latDeg * DEG_TO_RAD
  const lon = lonDeg * DEG_TO_RAD
  const cosLat = Math.cos(lat)
  return new THREE.Vector3(
    radius * cosLat * Math.cos(lon),
    radius * Math.sin(lat),
    -radius * cosLat * Math.sin(lon)
  )
}

function easeInOutCubic(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2
}

/**
 * Computes a flattering solar illumination direction offset ~38 deg east and
 * ~18 deg north of a target's surface normal so the visitor's region always
 * lands in crisp, terrain-sculpting daylight while keeping Earth's twilight
 * terminator and night city lights visible toward the limb.
 */
function computeFlatteringSunDirection(latDeg: number, lonDeg: number): THREE.Vector3 {
  const sunLat = THREE.MathUtils.clamp(latDeg + 16, -68, 68)
  const sunLon = lonDeg + 38
  return latLonToVector3(sunLat, sunLon, 1.0).normalize()
}

export function createHelloWorldGlobe(options: CreateGlobeOptions): HelloWorldGlobeController {
  const { container, onFrame } = options
  const cleanBase = options.baseUrl.replace(/\/+$/, '')

  const width = Math.max(container.clientWidth, 320)
  const height = Math.max(container.clientHeight, 320)

  const scene = new THREE.Scene()

  const camera = new THREE.PerspectiveCamera(38, width / height, 0.01, 140)
  // Begin in high geosynchronous-style orbit over the Atlantic / Americas
  const startDir = latLonToVector3(options.initialLat ?? 22, options.initialLon ?? -35, 1).normalize()
  camera.position.copy(startDir.multiplyScalar(3.15))
  camera.lookAt(0, 0, 0)

  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance',
  })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
  renderer.setSize(width, height)
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.16
  renderer.domElement.style.display = 'block'
  renderer.domElement.style.width = '100%'
  renderer.domElement.style.height = '100%'

  container.innerHTML = ''
  container.appendChild(renderer.domElement)

  const BASE_ROTATE_SPEED = 0.55
  const BASE_ZOOM_SPEED = 0.78
  const REF_ALTITUDE = 3.15 - EARTH_RADIUS

  const controls = new OrbitControls(camera, renderer.domElement)
  controls.enablePan = false
  controls.enableDamping = true
  controls.dampingFactor = 0.065
  controls.rotateSpeed = BASE_ROTATE_SPEED
  controls.zoomSpeed = BASE_ZOOM_SPEED
  controls.minDistance = 1.16
  controls.maxDistance = 5.2
  controls.autoRotate = true
  controls.autoRotateSpeed = 0.45
  controls.target.set(0, 0, 0)

  // Scale angular drag & pinch/wheel speed with surface altitude (d - R) so
  // dragging feels anchored to the terrain instead of twitching when zoomed in.
  function syncControlsSensitivity(camDist: number) {
    const altitude = Math.max(0.08, camDist - EARTH_RADIUS)
    const zoomRatio = altitude / REF_ALTITUDE
    controls.rotateSpeed = THREE.MathUtils.clamp(BASE_ROTATE_SPEED * zoomRatio, 0.04, 0.72)
    controls.zoomSpeed = THREE.MathUtils.clamp(BASE_ZOOM_SPEED * Math.pow(zoomRatio, 0.35), 0.32, 0.95)
  }

  syncControlsSensitivity(camera.position.length())

  // Lighting rig: directional solar key light + soft space fill + hemisphere bounce
  const targetSunDir = computeFlatteringSunDirection(24, -40)
  const currentSunDir = targetSunDir.clone()

  const sunLight = new THREE.DirectionalLight(0xfff7ed, 2.55)
  sunLight.position.copy(currentSunDir).multiplyScalar(12)
  scene.add(sunLight)

  const hemiLight = new THREE.HemisphereLight(0x7dd3fc, 0x090d16, 0.55)
  scene.add(hemiLight)

  const rimFillLight = new THREE.DirectionalLight(0x38bdf8, 0.35)
  rimFillLight.position.set(-6, -3, -8)
  scene.add(rimFillLight)

  // 1. Deep-space starfield (inverse-CDF uniform spherical distribution)
  const starCount = 2600
  const starPositions = new Float32Array(starCount * 3)
  const starColors = new Float32Array(starCount * 3)
  for (let i = 0; i < starCount; i++) {
    const u = Math.random()
    const v = Math.random()
    const theta = 2 * Math.PI * u
    const cosPhi = 2 * v - 1
    const sinPhi = Math.sqrt(Math.max(0, 1 - cosPhi * cosPhi))
    const r = 24 + Math.random() * 28

    starPositions[i * 3] = r * sinPhi * Math.cos(theta)
    starPositions[i * 3 + 1] = r * cosPhi
    starPositions[i * 3 + 2] = r * sinPhi * Math.sin(theta)

    const tint = Math.random()
    const brightness = 0.55 + Math.random() * 0.45
    if (tint < 0.25) {
      // Cool O/B blue-white star
      starColors[i * 3] = 0.72 * brightness
      starColors[i * 3 + 1] = 0.88 * brightness
      starColors[i * 3 + 2] = 1.0 * brightness
    } else if (tint < 0.8) {
      // Crisp white star
      starColors[i * 3] = 0.96 * brightness
      starColors[i * 3 + 1] = 0.97 * brightness
      starColors[i * 3 + 2] = 1.0 * brightness
    } else {
      // Warm G/K gold star
      starColors[i * 3] = 1.0 * brightness
      starColors[i * 3 + 1] = 0.86 * brightness
      starColors[i * 3 + 2] = 0.68 * brightness
    }
  }
  const starGeo = new THREE.BufferGeometry()
  starGeo.setAttribute('position', new THREE.BufferAttribute(starPositions, 3))
  starGeo.setAttribute('color', new THREE.BufferAttribute(starColors, 3))
  const starMat = new THREE.PointsMaterial({
    size: 0.085,
    vertexColors: true,
    transparent: true,
    opacity: 0.88,
    depthWrite: false,
  })
  const starField = new THREE.Points(starGeo, starMat)
  scene.add(starField)

  // 2. Photorealistic Multi-Layer Earth
  const earthGroup = new THREE.Group()
  scene.add(earthGroup)

  const maxAniso = renderer.capabilities.getMaxAnisotropy()
  const texLoader = new THREE.TextureLoader()
  texLoader.setCrossOrigin('anonymous')

  const loadTex = (path: string, srgb = false): THREE.Texture => {
    const tex = texLoader.load(`${cleanBase}${path}`)
    tex.anisotropy = maxAniso
    if (srgb) {
      tex.colorSpace = THREE.SRGBColorSpace
    }
    return tex
  }

  const dayMap = loadTex('/textures/earth_atmos_2048.jpg', true)
  const normalMap = loadTex('/textures/earth_normal_2048.jpg', false)
  const specularMap = loadTex('/textures/earth_specular_2048.jpg', false)
  const cloudsMap = loadTex('/textures/earth_clouds_1024.png', true)
  const nightLightsMap = loadTex('/textures/earth_lights_2048.png', true)

  const earthGeo = new THREE.SphereGeometry(EARTH_RADIUS, 96, 96)
  const earthMat = new THREE.MeshPhongMaterial({
    map: dayMap,
    normalMap,
    normalScale: new THREE.Vector2(0.95, 0.95),
    specularMap,
    specular: new THREE.Color(0x3b6b96),
    shininess: 24,
  })
  const earthMesh = new THREE.Mesh(earthGeo, earthMat)
  earthGroup.add(earthMesh)

  // Night-side city lights shader shell (glows strictly on Earth's dark hemisphere)
  const nightLightsGeo = new THREE.SphereGeometry(EARTH_RADIUS * 1.0012, 96, 96)
  const nightLightsMat = new THREE.ShaderMaterial({
    uniforms: {
      uLightsMap: { value: nightLightsMap },
      uSunDir: { value: currentSunDir.clone() },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      varying vec3 vWorldNormal;
      void main() {
        vUv = uv;
        vWorldNormal = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uLightsMap;
      uniform vec3 uSunDir;
      varying vec2 vUv;
      varying vec3 vWorldNormal;
      void main() {
        float ndotl = dot(normalize(vWorldNormal), normalize(uSunDir));
        float nightMask = 1.0 - smoothstep(-0.22, 0.14, ndotl);
        vec3 sampleCol = texture2D(uLightsMap, vUv).rgb;
        vec3 warmCity = sampleCol * vec3(1.05, 0.82, 0.48) * 1.25 * nightMask;
        float lum = max(warmCity.r, max(warmCity.g, warmCity.b));
        gl_FragColor = vec4(warmCity, clamp(lum, 0.0, 0.92));
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  })
  const nightLightsMesh = new THREE.Mesh(nightLightsGeo, nightLightsMat)
  earthGroup.add(nightLightsMesh)

  // Drifting tropospheric cloud deck
  const cloudsGeo = new THREE.SphereGeometry(EARTH_RADIUS * 1.011, 80, 80)
  const cloudsMat = new THREE.MeshLambertMaterial({
    map: cloudsMap,
    transparent: true,
    opacity: 0.36,
    depthWrite: false,
  })
  const cloudsMesh = new THREE.Mesh(cloudsGeo, cloudsMat)
  earthGroup.add(cloudsMesh)

  // Inner Rayleigh Fresnel atmospheric scattering shell
  const innerAtmoGeo = new THREE.SphereGeometry(EARTH_RADIUS * 1.022, 80, 80)
  const innerAtmoMat = new THREE.ShaderMaterial({
    uniforms: {
      uSunDir: { value: currentSunDir.clone() },
      uColorDay: { value: new THREE.Color(0x56ccf2) },
      uColorTwilight: { value: new THREE.Color(0x2563eb) },
    },
    vertexShader: /* glsl */ `
      varying vec3 vViewNormal;
      varying vec3 vViewPos;
      varying vec3 vWorldNormal;
      void main() {
        vViewNormal = normalize(normalMatrix * normal);
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mvPos.xyz;
        vWorldNormal = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uSunDir;
      uniform vec3 uColorDay;
      uniform vec3 uColorTwilight;
      varying vec3 vViewNormal;
      varying vec3 vViewPos;
      varying vec3 vWorldNormal;
      void main() {
        vec3 viewDir = normalize(vViewPos);
        float fresnel = pow(1.0 - clamp(dot(normalize(vViewNormal), viewDir), 0.0, 1.0), 3.4);
        float sunFactor = smoothstep(-0.35, 0.65, dot(normalize(vWorldNormal), normalize(uSunDir)));
        vec3 col = mix(uColorTwilight, uColorDay, sunFactor);
        float alpha = fresnel * (0.18 + 0.58 * sunFactor);
        gl_FragColor = vec4(col, alpha);
      }
    `,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  })
  const innerAtmoMesh = new THREE.Mesh(innerAtmoGeo, innerAtmoMat)
  earthGroup.add(innerAtmoMesh)

  // Outer orbital atmospheric halo (BackSide limb corona)
  const outerAtmoGeo = new THREE.SphereGeometry(EARTH_RADIUS * 1.135, 72, 72)
  const outerAtmoMat = new THREE.ShaderMaterial({
    uniforms: {
      uSunDir: { value: currentSunDir.clone() },
    },
    vertexShader: /* glsl */ `
      varying vec3 vViewNormal;
      varying vec3 vViewPos;
      varying vec3 vWorldNormal;
      void main() {
        vViewNormal = normalize(normalMatrix * normal);
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mvPos.xyz;
        vWorldNormal = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uSunDir;
      varying vec3 vViewNormal;
      varying vec3 vViewPos;
      varying vec3 vWorldNormal;
      void main() {
        vec3 viewDir = normalize(vViewPos);
        float rim = pow(clamp(0.68 - dot(normalize(vViewNormal), viewDir), 0.0, 1.0), 2.8);
        float sunWeight = 0.28 + 0.72 * smoothstep(-0.4, 0.55, dot(normalize(vWorldNormal), normalize(uSunDir)));
        vec3 sky = vec3(0.28, 0.72, 0.98) * rim * sunWeight;
        gl_FragColor = vec4(sky, rim * 0.55 * sunWeight);
      }
    `,
    side: THREE.BackSide,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  })
  const outerAtmoMesh = new THREE.Mesh(outerAtmoGeo, outerAtmoMat)
  earthGroup.add(outerAtmoMesh)

  // 3. Planetary Surface Target Anchor & Sculta B-Rep CAD Beacon Mount
  let targetLat = options.initialLat ?? 0
  let targetLon = options.initialLon ?? 0
  let hasTargetLock = false

  const anchorRoot = new THREE.Group()
  anchorRoot.visible = false
  earthGroup.add(anchorRoot)

  // Local key light dedicated to illuminating Sculta's metallic PBR CAD beacon
  const beaconSpot = new THREE.PointLight(0x7dd3fc, 0.9, 0.65)
  beaconSpot.position.set(0.08, 0.16, 0.08)
  anchorRoot.add(beaconSpot)

  // Tangent-plane pulsing radar lock rings (local XZ plane, +Y is surface normal)
  const innerRingGeo = new THREE.RingGeometry(0.011, 0.015, 48)
  innerRingGeo.rotateX(-Math.PI / 2)
  const innerRingMat = new THREE.MeshBasicMaterial({
    color: 0x56ccf2,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.92,
    depthWrite: false,
  })
  const innerRingMesh = new THREE.Mesh(innerRingGeo, innerRingMat)
  innerRingMesh.position.y = 0.001
  anchorRoot.add(innerRingMesh)

  const pulseRingGeo = new THREE.RingGeometry(0.016, 0.021, 48)
  pulseRingGeo.rotateX(-Math.PI / 2)
  const pulseRingMat = new THREE.MeshBasicMaterial({
    color: 0xf97316,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.75,
    depthWrite: false,
  })
  const pulseRingMesh = new THREE.Mesh(pulseRingGeo, pulseRingMat)
  pulseRingMesh.position.y = 0.0012
  anchorRoot.add(pulseRingMesh)

  // Vertical orbital uplink beam
  const beamHeight = 0.14
  const beamGeo = new THREE.CylinderGeometry(0.0008, 0.0022, beamHeight, 12, 1, true)
  beamGeo.translate(0, beamHeight / 2, 0)
  const beamMat = new THREE.MeshBasicMaterial({
    color: 0x56ccf2,
    transparent: true,
    opacity: 0.34,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  })
  const beamMesh = new THREE.Mesh(beamGeo, beamMat)
  anchorRoot.add(beamMesh)

  // Container for the dynamically loaded Sculta .glb assembly
  const cadModelHolder = new THREE.Group()
  anchorRoot.add(cadModelHolder)
  let beaconTipLocalY = 0.072

  const gltfLoader = new GLTFLoader()
  let activeBeaconLoadId = 0

  function disposeObject3D(root: THREE.Object3D) {
    root.traverse((obj) => {
      const mesh = obj as THREE.Mesh
      if (mesh.geometry) {
        mesh.geometry.dispose()
      }
      if (mesh.material) {
        const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
        for (const m of mats) {
          m.dispose()
        }
      }
    })
  }

  function placeAnchorOnSurface(lat: number, lon: number) {
    targetLat = lat
    targetLon = lon
    hasTargetLock = true

    const surfacePos = latLonToVector3(lat, lon, EARTH_RADIUS * 1.0015)
    const normal = surfacePos.clone().normalize()

    anchorRoot.position.copy(surfacePos)
    anchorRoot.quaternion.setFromUnitVectors(UP_AXIS, normal)
    anchorRoot.visible = true
  }

  async function loadBeaconGlb(glbUrl: string): Promise<BeaconLoadStats> {
    const loadId = ++activeBeaconLoadId
    const gltf = await gltfLoader.loadAsync(glbUrl)

    if (loadId !== activeBeaconLoadId || isDisposed) {
      disposeObject3D(gltf.scene)
      return { meshes: 0, triangles: 0 }
    }

    // Clear previous Sculta assembly cleanly
    while (cadModelHolder.children.length > 0) {
      const old = cadModelHolder.children[0]!
      cadModelHolder.remove(old)
      disposeObject3D(old)
    }

    const model = gltf.scene
    let meshes = 0
    let triangles = 0

    model.traverse((node) => {
      const mesh = node as THREE.Mesh
      if (mesh.isMesh && mesh.geometry) {
        meshes += 1
        const idx = mesh.geometry.index
        const pos = mesh.geometry.attributes.position
        if (idx) {
          triangles += Math.floor(idx.count / 3)
        } else if (pos) {
          triangles += Math.floor(pos.count / 3)
        }
      }
    })

    // Normalize Sculta's metric CAD bounding box onto planetary orbital scale
    const bbox = new THREE.Box3().setFromObject(model)
    const size = new THREE.Vector3()
    const center = new THREE.Vector3()
    bbox.getSize(size)
    bbox.getCenter(center)

    const maxDim = Math.max(size.x, size.y, size.z, 0.001)
    const desiredHeight = 0.064 // ~400 km visual height so CAD details read crisply at zoom
    const scale = desiredHeight / maxDim

    model.scale.setScalar(scale)
    // Rest bottom of plinth cleanly at local y = 0 on Earth's tangent plane
    model.position.set(
      -center.x * scale,
      -bbox.min.y * scale + 0.0012,
      -center.z * scale
    )

    beaconTipLocalY = size.y * scale + 0.012
    cadModelHolder.add(model)

    return { meshes, triangles }
  }

  // 4. First-Principles Spherical Slerp Orbital Camera Flight
  interface ActiveFlight {
    qStart: THREE.Quaternion
    qEnd: THREE.Quaternion
    baseDir: THREE.Vector3
    rStart: number
    rEnd: number
    cruiseBoost: number
    startTime: number
    durationMs: number
    onComplete?: () => void
  }

  let activeFlight: ActiveFlight | null = null

  function flyTo(opts: FlyToOptions) {
    const { lat, lon, altitudeRadius = 1.62, durationMs = 2300, onComplete } = opts

    placeAnchorOnSurface(lat, lon)
    targetSunDir.copy(computeFlatteringSunDirection(lat, lon))

    controls.autoRotate = false

    const currentPos = camera.position.clone()
    const rStart = Math.max(currentPos.length(), 1.16)
    const rEnd = THREE.MathUtils.clamp(altitudeRadius, 1.18, 4.8)

    const dirStart = currentPos.clone().normalize()
    // Offset camera slightly southward by ~4 deg so the 3D beacon & floating
    // "Hello, World!" card sit cleanly framed in the viewport center
    const framedLat = THREE.MathUtils.clamp(lat - 3.5, -86, 86)
    const dirEnd = latLonToVector3(framedLat, lon, 1).normalize()

    const qStart = new THREE.Quaternion() // identity around dirStart
    const qEnd = new THREE.Quaternion().setFromUnitVectors(dirStart, dirEnd)

    // Great-circle angular separation (0..pi): add parabolic orbital climb
    // on long trans-continental flights so we never graze the atmosphere
    const omega = Math.acos(THREE.MathUtils.clamp(dirStart.dot(dirEnd), -1, 1))
    const cruiseBoost = (omega / Math.PI) * 0.68

    activeFlight = {
      qStart,
      qEnd,
      baseDir: dirStart,
      rStart,
      rEnd,
      cruiseBoost,
      startTime: performance.now(),
      durationMs: Math.max(400, durationMs),
      onComplete,
    }
  }

  function recenter(altitudeRadius = 1.56) {
    if (!hasTargetLock) return
    flyTo({
      lat: targetLat,
      lon: targetLon,
      altitudeRadius,
      durationMs: 1400,
    })
  }

  function setAutoOrbit(enabled: boolean) {
    controls.autoRotate = enabled
  }

  // 5. Render Loop & Real-Time 3D -> 2D Screen Projection
  let rafId = 0
  let isDisposed = false
  let lastTime = performance.now()
  let fpsAccumulator = 0
  let fpsFrames = 0
  let currentFps = 60

  const tmpQuat = new THREE.Quaternion()
  const tmpTipWorld = new THREE.Vector3()
  const tmpNormalWorld = new THREE.Vector3()
  const tmpCamToAnchor = new THREE.Vector3()
  const tmpProjected = new THREE.Vector3()

  function animate(now: number) {
    if (isDisposed) return
    rafId = requestAnimationFrame(animate)

    const dt = Math.min((now - lastTime) / 1000, 0.1)
    lastTime = now

    fpsAccumulator += dt
    fpsFrames += 1
    if (fpsAccumulator >= 0.5) {
      currentFps = Math.round(fpsFrames / fpsAccumulator)
      fpsAccumulator = 0
      fpsFrames = 0
    }

    // Smoothly track flattering sun illumination toward target hemisphere
    currentSunDir.lerp(targetSunDir, 1 - Math.exp(-dt * 2.4)).normalize()
    sunLight.position.copy(currentSunDir).multiplyScalar(12)
    nightLightsMat.uniforms.uSunDir!.value.copy(currentSunDir)
    innerAtmoMat.uniforms.uSunDir!.value.copy(currentSunDir)
    outerAtmoMat.uniforms.uSunDir!.value.copy(currentSunDir)

    // Gentle cloud drift & subtle starfield parallax
    cloudsMesh.rotation.y += dt * 0.009
    starField.rotation.y += dt * 0.0012

    // Animate target radar lock pulse & gentle Sculta CAD beacon rotation
    if (hasTargetLock && anchorRoot.visible) {
      const pulsePhase = (now * 0.0011) % 1
      const scale = 1 + pulsePhase * 2.35
      pulseRingMesh.scale.setScalar(scale)
      pulseRingMat.opacity = (1 - pulsePhase) * 0.78

      // Face the Sculta CAD beacon smoothly toward the camera azimuth around surface normal
      cadModelHolder.rotation.y = Math.sin(now * 0.0007) * 0.35
    }

    // Update orbital camera flight or user OrbitControls
    if (activeFlight) {
      const rawT = Math.min(1, (now - activeFlight.startTime) / activeFlight.durationMs)
      const eased = easeInOutCubic(rawT)

      tmpQuat.slerpQuaternions(activeFlight.qStart, activeFlight.qEnd, eased)
      const dir = activeFlight.baseDir.clone().applyQuaternion(tmpQuat).normalize()

      const baseRadius = THREE.MathUtils.lerp(activeFlight.rStart, activeFlight.rEnd, eased)
      const arcClimb = Math.sin(Math.PI * eased) * activeFlight.cruiseBoost
      camera.position.copy(dir.multiplyScalar(baseRadius + arcClimb))
      camera.lookAt(0, 0, 0)
      controls.target.set(0, 0, 0)

      if (rawT >= 1) {
        const doneCb = activeFlight.onComplete
        activeFlight = null
        syncControlsSensitivity(camera.position.length())
        controls.update()
        doneCb?.()
      }
    } else {
      syncControlsSensitivity(camera.position.length())
      controls.update()
    }

    renderer.render(scene, camera)

    // Project 3D beacon apex into 2D container pixels + horizon dot-product occlusion
    if (onFrame) {
      const camDist = camera.position.length()
      const altitudeKm = Math.max(80, Math.round((camDist - EARTH_RADIUS) * EARTH_MEAN_RADIUS_KM))

      let anchorScreen: AnchorScreenProjection = {
        x: 0,
        y: 0,
        visible: false,
        occlusion: 0,
      }

      if (hasTargetLock && anchorRoot.visible) {
        tmpTipWorld.set(0, beaconTipLocalY, 0)
        anchorRoot.localToWorld(tmpTipWorld)

        tmpNormalWorld.copy(anchorRoot.position).normalize()
        tmpCamToAnchor.copy(camera.position).sub(anchorRoot.position).normalize()

        // Horizon check: is the surface normal pointing toward the camera?
        const facingDot = tmpNormalWorld.dot(tmpCamToAnchor)
        const occlusion = THREE.MathUtils.smoothstep(facingDot, -0.04, 0.16)

        tmpProjected.copy(tmpTipWorld).project(camera)
        const inFrustum = tmpProjected.z >= -1 && tmpProjected.z <= 1

        const canvasW = renderer.domElement.clientWidth || width
        const canvasH = renderer.domElement.clientHeight || height

        const screenX = (tmpProjected.x * 0.5 + 0.5) * canvasW
        const screenY = (-tmpProjected.y * 0.5 + 0.5) * canvasH

        anchorScreen = {
          x: screenX,
          y: screenY,
          visible: inFrustum && occlusion > 0.05,
          occlusion,
        }
      }

      onFrame({
        anchorScreen,
        cameraAltitudeKm: altitudeKm,
        cameraDistanceR: Number(camDist.toFixed(3)),
        isFlying: activeFlight !== null,
        fps: currentFps,
      })
    }
  }

  rafId = requestAnimationFrame(animate)

  function resize() {
    if (isDisposed) return
    const w = Math.max(container.clientWidth, 100)
    const h = Math.max(container.clientHeight, 100)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
  }

  const resizeObserver =
    typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => resize()) : null
  resizeObserver?.observe(container)

  function dispose() {
    if (isDisposed) return
    isDisposed = true
    cancelAnimationFrame(rafId)
    resizeObserver?.disconnect()
    controls.dispose()

    disposeObject3D(scene)
    dayMap.dispose()
    normalMap.dispose()
    specularMap.dispose()
    cloudsMap.dispose()
    nightLightsMap.dispose()
    renderer.dispose()

    if (renderer.domElement.parentNode === container) {
      container.removeChild(renderer.domElement)
    }
  }

  return {
    flyTo,
    loadBeaconGlb,
    recenter,
    setAutoOrbit,
    resize,
    dispose,
  }
}
