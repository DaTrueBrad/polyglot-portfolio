// AUTOMATICALLY GENERATED FILE - DO NOT EDIT MANUALLY
export const projects = [
  {
    "slug": "code2audio",
    "title": "Code2Audio",
    "description": "Staged PDF-to-audiobook pipeline using Docling, Gemini API narration, Kokoro-82M neural TTS, and scale-to-zero Cloud Run L4 GPU Jobs.",
    "category": "AI & Cloud Systems",
    "level": "Advanced",
    "tech": [
      "Python",
      "FastAPI",
      "Gemini API",
      "Kokoro-82M",
      "Cloud Run GPU",
      "FFmpeg"
    ]
  },
  {
    "slug": "design-system",
    "title": "Design System",
    "description": "Framework-agnostic UI library built with Vue 3 and Custom Elements.",
    "category": "Frontend",
    "level": "Intermediate",
    "tech": [
      "Vue 3",
      "TypeScript",
      "Vite",
      "Web Components"
    ]
  },
  {
    "slug": "hello-world",
    "title": "Hello, World!",
    "description": "A dead-simple introductory 'Hello, World!' program — backed by its own Cloud Run microservice, Sculta headless Rust B-Rep CAD fabrication, silent edge geodesy, and a Three.js orbital Earth.",
    "category": "Cloud & 3D Systems",
    "level": "Simple",
    "tech": [
      "Three.js",
      "Sculta (Rust CAD)",
      "WebGL",
      "Node.js",
      "Docker"
    ]
  },
  {
    "slug": "ml-pipeline",
    "title": "ML Pipeline",
    "description": "Interactive gradient descent visualizer & Python FastAPI engine comparing from-scratch NumPy math against Scikit-Learn.",
    "category": "Data Science",
    "level": "Advanced",
    "tech": [
      "Python",
      "FastAPI",
      "NumPy",
      "Scikit-Learn",
      "Docker"
    ]
  },
  {
    "slug": "task-queue",
    "title": "Distributed Task Queue",
    "description": "A polyglot background processing system using Node.js, Go, and Redis to handle asynchronous tasks at scale.",
    "category": "Systems Engineering",
    "level": "Intermediate",
    "tech": [
      "Go",
      "Node.js",
      "Redis",
      "Docker"
    ]
  },
  {
    "slug": "wasm-lab",
    "title": "Rust/Wasm Physics Lab",
    "description": "Real-time 2D spatial-hashed flocking & gravity simulation sharing zero-copy WebAssembly linear memory with HTML5 Canvas, benchmarked live against pure JavaScript.",
    "category": "Systems Engineering",
    "level": "Advanced",
    "tech": [
      "Rust",
      "WebAssembly",
      "wasm-bindgen",
      "Nginx",
      "Docker"
    ]
  }
] as const;

export type Project = typeof projects[number];
