// AUTOMATICALLY GENERATED FILE - DO NOT EDIT MANUALLY
export const projects = [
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
    "slug": "ml-pipeline",
    "title": "ML Pipeline",
    "description": "Real-time data processing and predictive modeling with Python.",
    "category": "Data Science",
    "level": "Advanced",
    "tech": [
      "Python",
      "FastAPI",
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
  }
] as const;

export type Project = typeof projects[number];
