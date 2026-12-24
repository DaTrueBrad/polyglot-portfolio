# Polyglot Portfolio

> **Engineering with intent.** A live polyglot engineering playground where code meets character.

This is not a portfolio in the usual sense — a static gallery of screenshots. It is a working, multi-runtime laboratory: a collection of independent services and micro-frontends, each built from the ground up in a different language and ecosystem, deployed as isolated containers on **Google Cloud Run**, and orchestrated at runtime under one Nuxt 4 host shell.

## The Idea

Three convictions hold the monorepo together:

1. **Problem over syntax.** Code is a medium, not the point. The point is solving a concrete problem well and choosing — or learning — whatever language, memory model, or runtime fits its constraints best. A Shadow DOM Web Component library, a concurrent Go worker pool, a NumPy gradient descent engine, and a zero-copy Rust/WebAssembly physics solver are four distinct answers to four distinct engineering problems. (See the site's [About page](host-app/app/pages/about.vue).)
2. **Pedagogy over production.** Every project is built *from the ground up* before reaching for high-level abstractions — writing batch gradient descent in raw matrix math to benchmark it against Scikit-Learn, managing spatial hashing in Rust linear memory, or trapping focus and ARIA state manually inside Custom Elements. Understanding *why* an abstraction exists comes before adopting it.
3. **Cross-pollination.** The projects live in isolated containers, yet actively compose at runtime:
   - Every page in `host-app` renders UI primitives (`<base-button>`, `<base-card>`, `<base-badge>`, `<base-tabs>`, `<base-slider>`, etc.) dynamically imported at runtime from the standalone `design-system` container.
   - Interactive workbenches in the host shell stream training jobs to the Python `ml-pipeline` API, dispatch work into the Node + Go + Redis `task-queue` pod, and mount compiled `.wasm` modules directly from the `wasm-lab` container.
   - The home page's **Live Polyglot Mesh** telemetry strip (`SystemHealthStrip.vue`) probes `/health` across all four backend/MFE containers directly from the browser, measuring real round-trip latency and Cloud Run scale-from-zero wakeups in real time.

---

## Architecture at a Glance

### Repository Structure

```text
polyglot-portfolio/
├── .github/
│   └── workflows/
│       └── deploy.yml              Path-filtered GitHub Actions -> Cloud Build & Cloud Run
├── host-app/                       Nuxt 4 SSR orchestrator shell, routing & design tokens
│   ├── app/
│   │   ├── assets/css/main.css     Obsidian / Cyan / Orange CSS token contract
│   │   ├── components/
│   │   │   └── SystemHealthStrip.vue  Live client-side /health & RTT telemetry strip
│   │   ├── data/projects.gen.ts    Auto-generated typed project manifest
│   │   ├── pages/                  Home, About, & bespoke interactive project workbenches
│   │   └── plugins/
│   │       └── design-system.client.ts  Runtime cross-origin ES module MFE loader
│   ├── cloudbuild.yaml             Root-context Cloud Build spec for host-app
│   └── Dockerfile                  Multi-stage Node 22 Alpine SSR build
├── projects/
│   ├── design-system/              Vue 3 + Vite -> 18 Custom Elements served via Nginx
│   ├── ml-pipeline/                Python 3.12 + FastAPI + NumPy + Scikit-Learn API
│   ├── task-queue/                 Node/Express API + Go worker + Redis (Cloud Run multi-container)
│   │   ├── api/                    Express HTTP producer & telemetry API
│   │   ├── worker/                 Concurrent Go BRPOP worker pool
│   │   └── cloudrun-service.yaml   Knative multi-container Cloud Run service definition
│   └── wasm-lab/                   Rust -> wasm32-unknown-unknown physics engine via Nginx
├── scripts/
│   └── generate-projects.js        Scans projects/*/project.json -> host-app manifest
├── docker-compose.yml              Local multi-container development stack
└── AGENTS.md                       Engineering personas & pedagogical collaboration rules
```

### Runtime Micro-Frontend & Microservice Mesh

The host app is an **orchestrator, not a monolith**. In production, all five services run as independent Google Cloud Run deployments and compose directly in the visitor's browser:

```text
                         ┌──────────────────────────────────────────────┐
                         │               Visitor Browser                │
                         │  • Hydrates Nuxt 4 SSR HTML                  │
                         │  • Registers <base-*> Shadow DOM elements    │
                         │  • Streams Canvas / Wasm / REST interactions │
                         │  • Pings /health RTT across all 4 origins    │
                         └──────┬────────┬──────────┬──────────┬────────┘
                                │        │          │          │
          SSR HTML & Routing    │        │ ES Module│ REST     │ REST / Jobs       ES Glue + .wasm
     ┌──────────────────────────┘        │ import() │ JSON     │ & Metrics         Binary Stream
     ▼                                   ▼          ▼          ▼                         ▼
┌──────────────┐               ┌───────────────┐ ┌────────────┐ ┌──────────────────────┐ ┌──────────────┐
│   host-app   │               │ design-system │ │ml-pipeline │ │      task-queue      │ │   wasm-lab   │
│  Nuxt 4 SSR  │               │ Vue 3 CE MFE  │ │  FastAPI   │ │ Cloud Run Gen2 Pod   │ │ Rust -> Wasm │
│   Node 22    │               │  Nginx CORS   │ │NumPy/Sklearn│ │ ┌──────┐  ┌────────┐ │ │  Nginx CORS  │
└──────────────┘               └───────────────┘ └────────────┘ │ │ Node │─▶│ Redis  │ │ └──────────────┘
                                                                │ │ API  │  │Sidecar │ │
                                                                │ └──────┘  └───▲────┘ │
                                                                │           ┌───┴────┐ │
                                                                │           │   Go   │ │
                                                                │           │ Worker │ │
                                                                │           └────────┘ │
                                                                └──────────────────────┘
```

### Build-Time Discovery vs. Runtime Coupling

1. **Build-time metadata discovery:** Each project declares itself in `projects/<slug>/project.json` (`title`, `description`, `category`, `level`, `tech`). `scripts/generate-projects.js` compiles these into `host-app/app/data/projects.gen.ts` during `predev` / `prebuild` so `/projects` and navigation stay typed and automatic.
2. **Zero build-time code coupling:** `host-app` does **not** bundle `design-system` or `wasm-lab` at build time. Instead, [`host-app/app/plugins/design-system.client.ts`](host-app/app/plugins/design-system.client.ts) dynamically `import()`s the remote `design-system.js` bundle at runtime, and project pages talk directly to each service's URL via Nuxt `runtimeConfig.public`:

| Runtime Env Variable | `runtimeConfig.public` Key | Local Default | Purpose |
| :--- | :--- | :--- | :--- |
| `NUXT_PUBLIC_DESIGN_SYSTEM_URL` | `designSystemUrl` | `http://localhost:8081/design-system.js` | Cross-origin Custom Elements ES bundle (`<base-*>`) |
| `NUXT_PUBLIC_ML_API_URL` | `mlApiUrl` | `http://localhost:8082` | Python FastAPI gradient descent & Scikit-Learn API |
| `NUXT_PUBLIC_TASK_QUEUE_API_URL` | `taskQueueApiUrl` | `http://localhost:8083` | Node.js producer API inside the `task-queue` pod |
| `NUXT_PUBLIC_WASM_LAB_URL` | `wasmLabUrl` | `http://localhost:8084` | Compiled `.wasm` binary & `wasm-bindgen` JS glue |
| `NUXT_PUBLIC_CODE2AUDIO_API_URL` | `code2audioApiUrl` | `http://localhost:8085` | Code2Audio CPU control plane & Cloud Run L4 GPU Job dispatcher |
| `NUXT_PUBLIC_HELLO_WORLD_URL` | `helloWorldUrl` | `http://localhost:8086` | Orbital `"Hello, World!"` Sculta Rust CAD API & Three.js globe MFE |

Redeploying `design-system` or `wasm-lab` updates the live site immediately without rebuilding `host-app`.

---

## Containerized Services & Projects

| Service | Domain & Mechanics Demonstrated | Stack | Container Runtime | Route |
| :--- | :--- | :--- | :--- | :--- |
| **`host-app`** | SSR micro-frontend orchestration, automatic manifest discovery, CSS custom-property token inheritance across Shadow DOM boundaries, and live `/health` mesh telemetry | Nuxt 4, Vue 3, TypeScript, Nitro | Node 22 Alpine (`:8080`) | `/` · `/projects` · `/about` |
| **`design-system`** | Framework-agnostic UI architecture: 18 `Base*.ce.vue` Custom Elements with Shadow DOM encapsulation, named slots, keyboard/ARIA patterns, and CSS token theming | Vue 3 (`defineCustomElement`), TypeScript, Vite | Multi-stage Node 22 → Nginx 1.27 Alpine (`:8080`) | `/projects/design-system` |
| **`ml-pipeline`** | Mathematical intuition behind ML: from-scratch NumPy batch gradient descent (linear & logistic regression, divergence regimes) benchmarked epoch-by-epoch against Scikit-Learn | Python 3.12, FastAPI, NumPy, Scikit-Learn, Pydantic | Python 3.12 Slim + Uvicorn (`:8080`) | `/projects/ml-pipeline` |
| **`task-queue`** | Polyglot asynchronous systems: Node/Express producer (`LPUSH`) paired with a concurrent Go worker pool (`BRPOP`) sharing an in-pod Redis broker | Node.js/Express, Go, Redis 7 | Cloud Run Gen2 Multi-Container (`api` + `worker` + `redis`) | `/projects/task-queue` |
| **`wasm-lab`** | Systems programming on the web: spatial-hashed 2D flocking & gravity physics compiled to WebAssembly, sharing zero-copy linear memory with HTML5 Canvas vs. pure JS | Rust, WebAssembly (`wasm32-unknown-unknown`), `wasm-bindgen` | Multi-stage Rust 1.85 (`wasm-pack`) → Nginx 1.27 Alpine (`:8080`) | `/projects/wasm-lab` |
| **`code2audio`** | Scale-to-zero GPU batch orchestration: Docling PDF parsing, Gemini API code/table/diagram narration, Kokoro-82M dual-voice neural TTS, and FFmpeg `.m4b` packaging behind a passphrase-gated CPU control plane | Python 3.11/3.12, FastAPI, Gemini API, Docling, Kokoro-82M, FFmpeg | CPU Control Plane (`code2audio-api`) + Cloud Run NVIDIA L4 GPU Job (`code2audio-worker`) | `/projects/code2audio` |
| **`hello-world`** | Satirical `"Simple"` stdout exercise: silent Cloud Run edge geodesy, live headless pure-Rust B-Rep solid modeling (`Sculta`) streaming watertight `.glb` beacons & `.svg` blueprints, and a Three.js atmospheric Earth with quaternion orbital `slerp` | Three.js, Sculta (`sculta-3d` Rust/WASM CAD), GLSL, Node.js | Multi-stage Node 22 Alpine (`:8080`) | `/projects/hello-world` |

---

## Local Development

**Prerequisites:** Docker Desktop (with Docker Compose v2) and Node.js 22+ LTS (for standalone host iteration).

### Option A: Run with Docker Compose (Recommended)

From the repository root, build and boot the containerized stack:

```bash
docker compose up --build
```

Local port mappings:
- **Host App Shell:** `http://localhost:3000`
- **Design System MFE:** `http://localhost:8081/design-system.js` (`http://localhost:8081/health`)
- **ML Pipeline API:** `http://localhost:8082` (`http://localhost:8082/health`, OpenAPI docs at `/docs`)
- **Task Queue API:** `http://localhost:8083` (`http://localhost:8083/health` — or run standalone via `projects/task-queue/docker-compose.yml`)
- **Rust/Wasm Lab:** `http://localhost:8084` (`http://localhost:8084/health`)

### Option B: Iterative Standalone Development

You can work on individual services natively while pointing `host-app` at any mix of local or remote endpoints:

```bash
# 1. Serve or build the Design System Web Components
cd projects/design-system
npm install
npm run build

# 2. Run the Nuxt 4 host shell (auto-runs scripts/generate-projects.js via predev)
cd ../../host-app
npm install
npm run dev          # -> http://localhost:3000
```

To run the polyglot task queue (`api` + `worker` + `redis`) in isolation:

```bash
cd projects/task-queue
docker compose up --build
```

---

## Google Cloud Run Deployment & Path-Filtered CI/CD

All five services run on **Google Cloud Run** (`us-central1`) backed by **Artifact Registry** (`us-central1-docker.pkg.dev/$PROJECT_ID/portfolio/*`) and **Cloud Build**.

### Cloud Run Highlights

- **Scale-to-zero economics:** Idle containers scale down to `0` instances automatically. Both the project workbenches and the home page's `SystemHealthStrip.vue` detect cold-start latency (`> 650 ms`), transitioning cleanly through a `Waking...` state with a 10-second wake window while Cloud Run provisions a container.
- **Multi-container Task Queue pod:** `projects/task-queue/cloudrun-service.yaml` uses Cloud Run's Gen2 multi-container specification (`run.googleapis.com/container-dependencies`) to co-locate the Express ingress container (`:8080`), the Go worker sidecar, and an ephemeral `redis:7-alpine` sidecar over `127.0.0.1:6379`.
- **Root-context Host Build:** Because `host-app` runs `scripts/generate-projects.js` across `projects/*/project.json` during `npm run build`, it builds from the monorepo root using [`host-app/cloudbuild.yaml`](host-app/cloudbuild.yaml).

### Automated CI/CD (`.github/workflows/deploy.yml`)

Pushing to `main` triggers [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) (which also supports manual `workflow_dispatch` targeting `auto`, `all`, or any single service):

1. **Keyless GCP Authentication:** Uses `google-github-actions/auth@v2` with **Workload Identity Federation** (`GCP_WORKLOAD_IDENTITY_PROVIDER` and `GCP_SERVICE_ACCOUNT` repository secrets) — zero long-lived JSON service-account keys. Full one-time `gcloud` setup commands are documented at the top of [`deploy.yml`](.github/workflows/deploy.yml).
2. **Path-Filtered Builds (`dorny/paths-filter@v3`):** Only services touched by a commit are rebuilt and redeployed:
   - `projects/design-system/**` → builds & deploys `design-system`
   - `projects/ml-pipeline/**` → builds & deploys `ml-pipeline`
   - `projects/task-queue/**` → builds `task-queue-api` & `task-queue-worker`, stamps immutable commit-SHA tags into `cloudrun-service.yaml`, and updates `task-queue`
   - `projects/wasm-lab/**` → builds & deploys `wasm-lab`
   - `host-app/**`, `scripts/generate-projects.js`, or `projects/*/project.json` → builds `host-app` via `host-app/cloudbuild.yaml`
3. **Dynamic Service URL Wiring:** Whenever `host-app` deploys, it waits for any active backend deployments to finish, queries live URLs via `gcloud run services describe <service> --format='value(status.url)'`, and automatically injects `NUXT_PUBLIC_DESIGN_SYSTEM_URL`, `NUXT_PUBLIC_ML_API_URL`, `NUXT_PUBLIC_TASK_QUEUE_API_URL`, and `NUXT_PUBLIC_WASM_LAB_URL`.

---

## Adding a New Project

1. Create `projects/<your-slug>/` with its source code and `Dockerfile` (listening on `$PORT`, default `8080`, with a CORS-enabled `GET /health` endpoint).
2. Add `projects/<your-slug>/project.json`:

   ```json
   {
     "title": "My Systems Experiment",
     "description": "What concrete problem it solves from first principles.",
     "category": "Systems Engineering",
     "level": "Intermediate",
     "tech": ["Rust", "WebAssembly", "Docker"]
   }
   ```

3. Run `npm run dev` in `host-app` (or `node scripts/generate-projects.js`). The project automatically appears in the home workspace index and `/projects`. Add a dedicated interactive workbench under `host-app/app/pages/projects/<your-slug>.vue` when ready, and add a matching path filter in `.github/workflows/deploy.yml`.

---

## Guiding Principles

- **Medium-agnostic:** No identity tied to a single language; every runtime is another brush in the toolkit.
- **Intentional engineering:** Every dependency and container boundary should serve the problem — clearly and maintainably — not the résumé.
- **Understand the "why" first:** Build the manual version to expose the trade-offs, *then* adopt the abstraction.
- **Continuous translation:** Turning complex requirements into reliable interfaces, data flows, and failure boundaries is the actual job. The syntax is secondary.

---

*Built with curiosity & caffeine — deployed across five runtimes.*
