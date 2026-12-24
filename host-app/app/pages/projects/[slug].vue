<script setup lang="ts">
import { projects } from '~/data/projects.gen'

const route = useRoute()
const slug = computed(() => String(route.params.slug ?? ''))

const matchedProject = computed(() =>
  projects.find(p => p.slug === slug.value)
)

const fallbackTitle = computed(() =>
  slug.value
    .split('-')
    .filter(Boolean)
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
)

const project = computed(() => {
  if (matchedProject.value) {
    return {
      ...matchedProject.value,
      isRegistered: true,
      type: matchedProject.value.slug === 'ml-pipeline' ? 'iframe' : 'web-component'
    }
  }

  return {
    slug: slug.value,
    title: fallbackTitle.value || 'Project Sandbox',
    description: `Unregistered route for "${slug.value}". Add metadata to the project registry to bind a live micro-frontend mount.`,
    category: 'Unregistered',
    level: 'Planned',
    tech: [] as readonly string[],
    isRegistered: false,
    type: slug.value === 'ml-pipeline' ? 'iframe' : 'web-component'
  }
})
</script>

<template>
  <div class="project-view">
    <header class="project-header">
      <div class="header-meta">
        <span class="category">{{ project.category }}</span>
        <span :class="['level-badge', project.level.toLowerCase()]">
          {{ project.level }}
        </span>
      </div>

      <h1>{{ project.title }}</h1>
      <p class="description">{{ project.description }}</p>

      <div v-if="project.tech.length > 0" class="tech-stack">
        <span v-for="tech in project.tech" :key="tech" class="tech-tag">
          {{ tech }}
        </span>
      </div>
    </header>

    <section class="project-container" aria-label="Micro-frontend mount target">
      <div class="mount-toolbar">
        <div class="toolbar-left">
          <span class="mount-eyebrow">// MFE MOUNT</span>
          <span class="mount-mode">
            {{ project.type === 'iframe' ? 'IFRAME' : 'WEB COMPONENT' }}
          </span>
        </div>
        <div class="toolbar-right">
          <span class="status-dot" aria-hidden="true"></span>
          <span class="status-label">Placeholder &middot; Roadmap</span>
        </div>
      </div>

      <div class="mount-canvas">
        <div v-if="project.type === 'iframe'" class="iframe-wrapper">
          <p class="placeholder-text">
            Isolated micro-frontend runtime will mount inside this iframe boundary.
          </p>
          <div class="mock-browser">
            <div class="mock-nav">
              <div class="window-dots" aria-hidden="true">
                <span></span>
                <span></span>
                <span></span>
              </div>
              <span class="mock-url">https://portfolio.dev/projects/{{ slug }}</span>
            </div>
            <div class="mock-content">
              <span class="mock-comment">// remote entrypoint reserved</span>
              <span class="mock-target">[ PROJECT INTERFACE :: {{ slug.toUpperCase() }} ]</span>
            </div>
          </div>
        </div>

        <div v-else class="web-component-wrapper">
          <p class="placeholder-text">
            Encapsulated custom element will be mounted directly inside the host DOM.
          </p>
          <div class="mock-component">
            <span class="mock-comment">// custom element mount slot</span>
            <code>&lt;{{ slug }}-demo /&gt;</code>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.project-view {
  width: 100%;
}

.project-header {
  margin-bottom: var(--space-8);
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--border-color);
}

.header-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin-bottom: var(--space-2);
}

.category {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--brand-secondary);
}

.level-badge {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  padding: 0.18rem 0.55rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
  background: var(--bg-tertiary);
  color: var(--text-muted);
}

.level-badge.simple {
  background: rgba(52, 211, 153, 0.12);
  color: var(--status-success);
  border-color: rgba(52, 211, 153, 0.35);
}

.level-badge.beginner {
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
  border-color: var(--brand-primary-border);
}

.level-badge.intermediate {
  background: var(--brand-secondary-soft);
  color: var(--brand-secondary);
  border-color: var(--brand-secondary-border);
}

.level-badge.advanced {
  background: rgba(248, 113, 113, 0.12);
  color: var(--status-error);
  border-color: rgba(248, 113, 113, 0.35);
}

.project-header h1 {
  margin: 0 0 var(--space-2) 0;
  font-size: clamp(1.9rem, 3.5vw, 2.6rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--text-main);
}

.description {
  margin: 0;
  max-width: 65ch;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.tech-stack {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-top: var(--space-4);
}

.tech-tag {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  padding: 0.22rem 0.6rem;
  background: var(--bg-secondary);
  color: var(--text-muted);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
}

.project-container {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  overflow: hidden;
}

.mount-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  flex-wrap: wrap;
  padding: 0.7rem var(--space-4);
  background: var(--code-bg);
  border-bottom: 1px solid var(--border-color);
  font-family: var(--font-mono);
  font-size: 0.75rem;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.mount-eyebrow {
  color: var(--brand-secondary);
  font-weight: 600;
  letter-spacing: 0.06em;
}

.mount-mode {
  padding: 0.14rem 0.5rem;
  border-radius: var(--radius-sm);
  background: var(--brand-primary-soft);
  border: 1px solid var(--brand-primary-border);
  color: var(--brand-primary);
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.05em;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--brand-secondary);
}

.status-label {
  color: var(--text-subtle);
}

.mount-canvas {
  min-height: 440px;
  padding: var(--space-8) var(--space-6);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-secondary);
  background-image: radial-gradient(var(--border-strong) 1px, transparent 1px);
  background-size: 22px 22px;
}

.iframe-wrapper,
.web-component-wrapper {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.placeholder-text {
  margin: 0 0 var(--space-6) 0;
  padding: 0.4rem 0.9rem;
  background: var(--bg-primary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  font-size: 0.88rem;
  text-align: center;
}

.mock-browser {
  width: 100%;
  max-width: 720px;
  background: var(--code-bg);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-md);
  overflow: hidden;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.35);
}

.mock-nav {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0.65rem var(--space-3);
  background: var(--bg-elevated);
  border-bottom: 1px solid var(--border-color);
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--text-muted);
}

.window-dots {
  display: inline-flex;
  gap: 0.35rem;
  flex-shrink: 0;
}

.window-dots span {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--border-strong);
}

.mock-url {
  flex: 1;
  padding: 0.25rem 0.65rem;
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  color: var(--text-subtle);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mock-content {
  height: 240px;
  padding: var(--space-6);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  border: 1px dashed var(--border-color);
  margin: var(--space-4);
  border-radius: var(--radius-sm);
  background: var(--bg-primary);
  text-align: center;
}

.mock-comment {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--brand-secondary);
}

.mock-target {
  font-family: var(--font-mono);
  font-size: 0.95rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  color: var(--brand-primary);
}

.mock-component {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-6) var(--space-8);
  background: var(--code-bg);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-md);
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.35);
}

.mock-component code {
  font-family: var(--font-mono);
  font-size: clamp(1rem, 2.2vw, 1.25rem);
  font-weight: 600;
  color: var(--brand-primary);
}

@media (max-width: 640px) {
  .mount-canvas {
    padding: var(--space-6) var(--space-3);
    min-height: 360px;
  }

  .mock-component {
    width: 100%;
    padding: var(--space-6) var(--space-4);
  }
}
</style>
