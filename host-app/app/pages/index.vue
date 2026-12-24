<script setup lang="ts">
import SystemHealthStrip from '~/components/SystemHealthStrip.vue'
import { projects } from '~/data/projects.gen'

const formatIndex = (index: number) => String(index + 1).padStart(2, '0')
</script>

<template>
  <div class="home">
    <section class="hero">
      <div class="hero-content">
        <span class="eyebrow">// POLYGLOT ENGINEERING LAB</span>
        <h1>Building from the <span class="highlight">ground up.</span></h1>
        <p class="hero-subtitle">
          A hands-on workspace for independent experiments across Vue, Rust/Wasm, Go, Node, and Python — built to understand the mechanics underneath.
        </p>
        <div class="hero-actions">
          <ClientOnly>
            <NuxtLink to="/projects">
              <base-button>Explore Projects</base-button>
            </NuxtLink>
            <NuxtLink to="/about">
              <base-button variant="outline">Read Philosophy</base-button>
            </NuxtLink>
            <template #fallback>
              <NuxtLink to="/projects" class="hero-btn-fallback primary">Explore Projects</NuxtLink>
              <NuxtLink to="/about" class="hero-btn-fallback outline">Read Philosophy</NuxtLink>
            </template>
          </ClientOnly>
        </div>
      </div>

      <aside class="workspace-panel" aria-label="Workspace index">
        <div class="panel-header">
          <div class="panel-dots" aria-hidden="true">
            <span class="dot dot-orange"></span>
            <span class="dot dot-blue"></span>
            <span class="dot dot-muted"></span>
          </div>
          <span class="panel-title">workspace.index</span>
          <ClientOnly>
            <base-badge
              variant="primary"
              size="sm"
              :label="`${projects.length} active`"
            ></base-badge>
            <template #fallback>
              <span class="panel-count">{{ projects.length }} active</span>
            </template>
          </ClientOnly>
        </div>

        <ul class="panel-list">
          <li v-for="(project, index) in projects" :key="project.slug">
            <NuxtLink :to="`/projects/${project.slug}`" class="panel-row">
              <span class="row-index">{{ formatIndex(index) }}</span>
              <div class="row-main">
                <span class="row-title">{{ project.title }}</span>
                <span class="row-category">{{ project.category }}</span>
              </div>
              <span class="row-tech">{{ project.tech[0] }}</span>
            </NuxtLink>
          </li>
        </ul>

        <div class="panel-footer">
          <span class="status-dot" aria-hidden="true"></span>
          <span>host-app · multi-runtime Cloud Run mesh</span>
        </div>
      </aside>
    </section>

    <SystemHealthStrip />

    <section class="featured">
      <div class="section-header">
        <div>
          <span class="eyebrow">// ACTIVE WORKSPACES</span>
          <h2>Projects</h2>
        </div>
        <NuxtLink to="/projects" class="section-link">
          View all <span class="arrow" aria-hidden="true">&rarr;</span>
        </NuxtLink>
      </div>

      <div class="grid">
        <NuxtLink
          v-for="project in projects"
          :key="project.slug"
          :to="`/projects/${project.slug}`"
          class="card"
        >
          <div class="card-meta">
            <span class="card-category">{{ project.category }}</span>
            <span class="card-level">{{ project.level }}</span>
          </div>
          <h3>{{ project.title }}</h3>
          <p>{{ project.description }}</p>
          <div class="card-tags">
            <span v-for="tech in project.tech" :key="tech" class="tag">{{ tech }}</span>
          </div>
          <div class="card-footer">
            <span class="card-link">Inspect <span class="arrow" aria-hidden="true">&rarr;</span></span>
          </div>
        </NuxtLink>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home {
  display: flex;
  flex-direction: column;
  gap: var(--space-8);
  width: 100%;
}

.eyebrow {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
  margin-bottom: var(--space-3);
}

/* Hero */
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: var(--space-8);
  align-items: center;
  padding: 0 0 var(--space-4);
}

.hero-content {
  max-width: 600px;
}

.hero h1 {
  font-size: clamp(2.5rem, 5vw, 3.85rem);
  font-weight: 800;
  letter-spacing: -0.035em;
  line-height: 1.08;
  margin-bottom: var(--space-4);
}

.highlight {
  color: var(--brand-primary);
}

.hero-subtitle {
  font-size: 1.15rem;
  line-height: 1.65;
  color: var(--text-muted);
  margin-bottom: var(--space-6);
  max-width: 52ch;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.hero-btn-fallback {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.75rem 1.5rem;
  font-size: 1rem;
  font-weight: 700;
  border-radius: 8px;
  border: 2px solid transparent;
}

.hero-btn-fallback.primary {
  background-color: var(--brand-primary);
  color: var(--text-inverse);
}

.hero-btn-fallback.outline {
  border-color: var(--brand-primary);
  color: var(--brand-primary);
}

/* Workspace Index Panel */
.workspace-panel {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow: hidden;
  box-shadow: 0 24px 48px -24px rgba(0, 0, 0, 0.6);
}

.panel-header {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0.75rem 1rem;
  background: var(--bg-elevated);
  border-bottom: 1px solid var(--border-subtle);
}

.panel-dots {
  display: flex;
  align-items: center;
  gap: 6px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.dot-orange {
  background: var(--brand-secondary);
}

.dot-blue {
  background: var(--brand-primary);
}

.dot-muted {
  background: var(--border-strong);
}

.panel-title {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--text-muted);
  letter-spacing: 0.02em;
}

.panel-header base-badge {
  margin-left: auto;
  --badge-font-family: var(--font-mono);
}

.panel-count {
  margin-left: auto;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
  border: 1px solid var(--brand-primary-border);
  padding: 0.15rem 0.5rem;
  border-radius: 999px;
}

.panel-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.panel-list li + li {
  border-top: 1px solid var(--border-subtle);
}

.panel-row {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 1rem;
  color: inherit;
  transition: background-color var(--transition-fast);
}

.panel-row:hover {
  background: var(--bg-tertiary);
  color: inherit;
}

.row-index {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--brand-secondary);
  min-width: 1.5rem;
}

.row-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.row-title {
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-main);
  transition: color var(--transition-fast);
}

.panel-row:hover .row-title {
  color: var(--brand-primary);
}

.row-category {
  font-size: 0.78rem;
  color: var(--text-subtle);
}

.row-tech {
  margin-left: auto;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-muted);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  padding: 0.2rem 0.5rem;
  border-radius: var(--radius-sm);
  white-space: nowrap;
}

.panel-footer {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.65rem 1rem;
  background: var(--code-bg);
  border-top: 1px solid var(--border-subtle);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-subtle);
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--brand-primary);
}

/* Featured Projects */
.featured {
  padding-top: var(--space-6);
  border-top: 1px solid var(--border-subtle);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.section-header .eyebrow {
  margin-bottom: var(--space-1);
}

.section-header h2 {
  font-size: 1.85rem;
  font-weight: 700;
  margin: 0;
}

.section-link {
  font-family: var(--font-mono);
  font-size: 0.85rem;
  color: var(--brand-primary);
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  white-space: nowrap;
}

.section-link:hover {
  color: var(--brand-primary-hover);
}

.arrow {
  display: inline-block;
  transition: transform var(--transition-fast);
}

.section-link:hover .arrow,
.card:hover .card-link .arrow {
  transform: translateX(4px);
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: var(--space-4);
}

.card {
  display: flex;
  flex-direction: column;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: var(--space-4);
  color: inherit;
  transition: border-color var(--transition-smooth), background-color var(--transition-smooth), transform var(--transition-smooth);
}

.card:hover {
  border-color: var(--brand-primary-border);
  background: var(--bg-elevated);
  transform: translateY(-2px);
  color: inherit;
}

.card-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}

.card-category {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--brand-secondary);
}

.card-level {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-subtle);
}

.card h3 {
  font-size: 1.3rem;
  font-weight: 700;
  margin-bottom: var(--space-2);
  transition: color var(--transition-fast);
}

.card:hover h3 {
  color: var(--text-main);
}

.card p {
  font-size: 0.94rem;
  line-height: 1.55;
  color: var(--text-muted);
  margin-bottom: var(--space-4);
  flex-grow: 1;
}

.card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-bottom: var(--space-4);
}

.tag {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-muted);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  padding: 0.2rem 0.5rem;
  border-radius: var(--radius-sm);
}

.card-footer {
  padding-top: var(--space-3);
  border-top: 1px solid var(--border-subtle);
}

.card-link {
  font-family: var(--font-mono);
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--brand-primary);
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

@media (max-width: 900px) {
  .hero {
    grid-template-columns: 1fr;
    gap: var(--space-6);
    padding-top: var(--space-3);
  }

  .hero-content {
    max-width: none;
  }
}

@media (max-width: 640px) {
  .home {
    gap: var(--space-8);
  }

  .section-header {
    align-items: center;
  }

  .row-tech {
    display: none;
  }
}
</style>
