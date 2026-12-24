# Hello, World! (Orbital Cloud Run Edition)

> **Complexity:** `Simple`

A deadpan introductory `"Hello, World!"` service engineered to the same isolated microservice & micro-frontend standard as the rest of the monorepo.

Instead of calling `console.log("Hello, World!")`, this container combines two distinct 3D engines across the network boundary:

1. **[Sculta](https://github.com/wrong-nebula/sculta) (`sculta-3d` pure-Rust WASM B-Rep / polyhedral CAD kernel):** Runs headlessly inside the Cloud Run container to evaluate declarative `Sculta-Pipe` scripts in `strict: true` mode (`WT=ok, NM=0`), fabricating multi-part watertight glTF 2.0 `.glb` orbital beacons, 1200×900 dimensioned `.svg` engineering blueprints, and zero-GPU 4-view `.png` studio renders on the fly.
2. **Three.js Planetary WebGL Engine (`/hello-globe.js`):** Bundled as a zero-coupling ES module imported dynamically at runtime by `host-app`. Renders a 2K NASA Blue Marble Earth with terrain normal mapping, ocean specular reflections, twilight city lights, dual-shell GLSL Rayleigh/Fresnel atmospheric scattering, quaternion `slerp` + parabolic orbital camera descent, and 3D-to-2D frustum projection to pin `"Hello, World!"` directly above the visitor's coordinates.

## HTTP Endpoints (`:8080` in Docker / `:8086` on host)

- `GET /health` — Service & Sculta kernel health telemetry for `SystemHealthStrip.vue`
- `GET /locate?tz=<IANA>` — Two-tier silent coarse location (`X-AppEngine-CityLatLong` Cloud Run edge headers → coarse IP geodesy → deterministic IANA timezone centroid fallback)
- `GET /cad/beacon.glb?preset=spire|dish|monolith&fresh=1` — Streams watertight PBR glTF 2.0 `.glb` + `X-Sculta-*` topological headers
- `GET /cad/blueprint.svg?preset=...` — Dimensioned 1200×900 vector engineering blueprint
- `GET /cad/preview.png?preset=...` — Zero-GPU 4-view studio PNG render
- `GET /cad/telemetry?preset=...` — Full part-by-part manifold invariants (`verts`, `tris`, `genus`, `volume`, `watertight`) & `Sculta-Pipe` source
- `GET /hello-globe.js` & `GET /textures/*` — Self-contained Three.js ES bundle & 2K NASA planet textures

## Standalone Development

```bash
cd projects/hello-world
npm install
npm run build
PORT=8086 npm start
```
