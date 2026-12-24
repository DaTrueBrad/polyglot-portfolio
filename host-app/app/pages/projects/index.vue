<script setup lang="ts">
import { projects } from '~/data/projects.gen'

const levels = ['All', 'Simple', 'Intermediate', 'Advanced'] as const
type LevelFilter = typeof levels[number]

const search = ref('')
const selectedLevel = ref<LevelFilter>('All')

const filteredProjects = computed(() => {
  const query = search.value.trim().toLowerCase()

  return projects.filter(p => {
    const matchesSearch =
      !query ||
      p.title.toLowerCase().includes(query) ||
      p.category.toLowerCase().includes(query) ||
      p.description.toLowerCase().includes(query) ||
      p.tech.some(t => t.toLowerCase().includes(query))

    const matchesLevel = selectedLevel.value === 'All' || p.level === selectedLevel.value
    return matchesSearch && matchesLevel
  })
})

const resetFilters = () => {
  search.value = ''
  selectedLevel.value = 'All'
}
</script>

<template>
  <div class="projects-page">
    <header class="header-section">
      <div class="header-top">
        <span class="eyebrow">// INDEX</span>
        <span class="result-count">
          {{ filteredProjects.length }} / {{ projects.length }}
          {{ projects.length === 1 ? 'project' : 'projects' }}
        </span>
      </div>
      <h1>Projects</h1>
      <p class="subtitle">
        Technical demos and architectural experiments, graded by complexity.
      </p>
    </header>

    <div class="controls">
      <div class="search-bar">
        <svg
          class="search-icon"
          viewBox="0 0 20 20"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M9 15a6 6 0 1 0 0-12 6 6 0 0 0 0 12Zm8 2-4.35-4.35"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        <input
          v-model="search"
          type="text"
          aria-label="Search projects, categories, or technologies"
          placeholder="Search projects, categories, or stack..."
        />
        <button
          v-if="search"
          type="button"
          class="clear-btn"
          aria-label="Clear search"
          @click="search = ''"
        >
          &times;
        </button>
      </div>

      <div class="filter-group" role="group" aria-label="Filter by complexity level">
        <button
          v-for="level in levels"
          :key="level"
          type="button"
          :class="['filter-pill', { active: selectedLevel === level }]"
          :aria-pressed="selectedLevel === level"
          @click="selectedLevel = level"
        >
          {{ level }}
        </button>
      </div>
    </div>

    <div v-if="filteredProjects.length > 0" class="projects-grid">
      <NuxtLink
        v-for="project in filteredProjects"
        :key="project.slug"
        :to="`/projects/${project.slug}`"
        class="project-card"
      >
        <div class="card-meta">
          <span class="category">{{ project.category }}</span>
          <span :class="['level-badge', project.level.toLowerCase()]">
            {{ project.level }}
          </span>
        </div>

        <h2 class="card-title">{{ project.title }}</h2>
        <p class="card-description">{{ project.description }}</p>

        <div class="card-footer">
          <div class="tech-stack">
            <span v-for="tech in project.tech" :key="tech" class="tech-tag">
              {{ tech }}
            </span>
          </div>
          <span class="card-arrow" aria-hidden="true">&rarr;</span>
        </div>
      </NuxtLink>
    </div>

    <div v-else class="no-results">
      <p class="no-results-label">// EMPTY QUERY</p>
      <p class="no-results-text">No projects match your current search or level filter.</p>
      <button type="button" class="reset-btn" @click="resetFilters">
        Reset filters
      </button>
    </div>
  </div>
</template>

<style scoped>
.projects-page {
  width: 100%;
}

.header-section {
  margin-bottom: var(--space-8);
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--border-subtle);
}

.header-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-bottom: var(--space-2);
}

.eyebrow {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
}

.result-count {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--text-subtle);
  font-variant-numeric: tabular-nums;
}

.header-section h1 {
  margin: 0 0 var(--space-2) 0;
  font-size: clamp(2rem, 3.6vw, 2.75rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--text-main);
}

.subtitle {
  margin: 0;
  max-width: 60ch;
  font-size: 1rem;
  color: var(--text-muted);
}

.controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-bottom: var(--space-6);
  flex-wrap: wrap;
}

.search-bar {
  position: relative;
  flex: 1;
  min-width: 260px;
  max-width: 480px;
}

.search-icon {
  position: absolute;
  left: 0.875rem;
  top: 50%;
  transform: translateY(-50%);
  width: 1rem;
  height: 1rem;
  color: var(--text-subtle);
  pointer-events: none;
}

.search-bar input {
  width: 100%;
  padding: 0.65rem 2.25rem 0.65rem 2.5rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  color: var(--text-main);
  font-family: var(--font-sans);
  font-size: 0.92rem;
  outline: none;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast), background-color var(--transition-fast);
}

.search-bar input::placeholder {
  color: var(--text-subtle);
}

.search-bar input:hover {
  border-color: var(--border-strong);
}

.search-bar input:focus {
  border-color: var(--brand-primary);
  box-shadow: 0 0 0 3px var(--brand-primary-soft);
}

.clear-btn {
  position: absolute;
  right: 0.5rem;
  top: 50%;
  transform: translateY(-50%);
  width: 1.5rem;
  height: 1.5rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--text-subtle);
  font-size: 1.1rem;
  line-height: 1;
  cursor: pointer;
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.clear-btn:hover {
  color: var(--text-main);
  background: var(--bg-tertiary);
}

.filter-group {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.25rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  flex-wrap: wrap;
}

.filter-pill {
  padding: 0.4rem 0.85rem;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  font-family: var(--font-sans);
  font-size: 0.82rem;
  font-weight: 500;
  cursor: pointer;
  transition: color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast);
}

.filter-pill:hover {
  color: var(--text-main);
  background: var(--bg-tertiary);
}

.filter-pill.active {
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
  border-color: var(--brand-primary-border);
  font-weight: 600;
}

.projects-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: var(--space-4);
}

.project-card {
  display: flex;
  flex-direction: column;
  padding: var(--space-6);
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  text-decoration: none;
  color: inherit;
  transition: border-color var(--transition-smooth), transform var(--transition-smooth), box-shadow var(--transition-smooth), background-color var(--transition-smooth);
}

.project-card:hover {
  transform: translateY(-2px);
  border-color: var(--brand-primary);
  background: var(--bg-elevated);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
}

.project-card:focus-visible {
  outline: none;
  border-color: var(--brand-primary);
  box-shadow: 0 0 0 3px var(--brand-primary-soft);
}

.card-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-2);
  margin-bottom: var(--space-4);
}

.category {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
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
  border: 1px solid transparent;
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

.card-title {
  margin: 0 0 var(--space-2) 0;
  font-size: 1.3rem;
  font-weight: 600;
  letter-spacing: -0.015em;
  color: var(--text-main);
  transition: color var(--transition-fast);
}

.project-card:hover .card-title {
  color: var(--brand-primary);
}

.card-description {
  margin: 0 0 var(--space-6) 0;
  font-size: 0.92rem;
  line-height: 1.55;
  color: var(--text-muted);
  flex-grow: 1;
}

.card-footer {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-3);
  padding-top: var(--space-3);
  border-top: 1px solid var(--border-subtle);
}

.tech-stack {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
}

.tech-tag {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  padding: 0.2rem 0.5rem;
  background: var(--bg-tertiary);
  color: var(--text-muted);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
}

.card-arrow {
  font-family: var(--font-mono);
  font-size: 0.95rem;
  color: var(--text-subtle);
  flex-shrink: 0;
  transition: color var(--transition-fast), transform var(--transition-fast);
}

.project-card:hover .card-arrow {
  color: var(--brand-primary);
  transform: translateX(3px);
}

.no-results {
  padding: var(--space-12) var(--space-6);
  text-align: center;
  background: var(--bg-secondary);
  border: 1px dashed var(--border-strong);
  border-radius: var(--radius-lg);
}

.no-results-label {
  margin: 0 0 var(--space-2) 0;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
}

.no-results-text {
  margin: 0 0 var(--space-4) 0;
  color: var(--text-muted);
}

.reset-btn {
  padding: 0.5rem 1rem;
  background: var(--brand-primary-soft);
  border: 1px solid var(--brand-primary-border);
  border-radius: var(--radius-sm);
  color: var(--brand-primary);
  font-family: var(--font-mono);
  font-size: 0.8rem;
  cursor: pointer;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.reset-btn:hover {
  border-color: var(--brand-primary);
}

@media (max-width: 640px) {
  .controls {
    align-items: stretch;
  }

  .search-bar {
    max-width: none;
  }

  .filter-group {
    width: 100%;
    justify-content: space-between;
  }

  .filter-pill {
    flex: 1;
    text-align: center;
    padding: 0.4rem 0.5rem;
  }
}
</style>
