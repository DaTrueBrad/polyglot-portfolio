<script setup lang="ts">
import { projects } from '~/data/projects.gen'

const search = ref('')
const selectedLevel = ref('All')

const filteredProjects = computed(() => {
  return projects.filter(p => {
    const matchesSearch = p.title.toLowerCase().includes(search.value.toLowerCase()) ||
                         p.category.toLowerCase().includes(search.value.toLowerCase())
    const matchesLevel = selectedLevel.value === 'All' || p.level === selectedLevel.value
    return matchesSearch && matchesLevel
  })
})
</script>

<template>
  <div class="projects-page">
    <div class="header-section">
      <h1>Projects</h1>
      <p>A collection of my technical demos, graded by complexity.</p>
    </div>

    <div class="controls">
      <div class="search-bar">
        <input v-model="search" type="text" placeholder="Search projects or categories..." />
      </div>
      <div class="filter-group">
        <label>Level:</label>
        <select v-model="selectedLevel">
          <option>All</option>
          <option>Beginner</option>
          <option>Intermediate</option>
          <option>Advanced</option>
        </select>
      </div>
    </div>

    <div class="projects-grid">
      <NuxtLink 
        v-for="project in filteredProjects" 
        :key="project.slug"
        :to="`/projects/${project.slug}`"
        class="project-card"
      >
        <div class="card-meta">
          <span class="category">{{ project.category }}</span>
          <span :class="['level-badge', project.level.toLowerCase()]">{{ project.level }}</span>
        </div>
        <h3>{{ project.title }}</h3>
        <p>{{ project.description }}</p>
        <div class="tech-stack">
          <span v-for="tech in project.tech" :key="tech" class="tech-tag">{{ tech }}</span>
        </div>
      </NuxtLink>
    </div>

    <div v-if="filteredProjects.length === 0" class="no-results">
      No projects found matching your criteria.
    </div>
  </div>
</template>

<style scoped>
.projects-page {
  max-width: 1200px;
  margin: 0 auto;
}

.header-section {
  margin-bottom: var(--space-8);
}

.controls {
  display: flex;
  gap: var(--space-4);
  margin-bottom: var(--space-8);
  align-items: flex-end;
  flex-wrap: wrap;
}

.search-bar {
  flex: 1;
  min-width: 300px;
}

.search-bar input {
  width: 100%;
  padding: 0.75rem 1rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  color: var(--text-main);
  outline: none;
}

.search-bar input:focus {
  border-color: var(--brand-primary);
}

.filter-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.filter-group label {
  font-size: 0.8rem;
  color: var(--text-muted);
  text-transform: uppercase;
  font-weight: bold;
}

.filter-group select {
  padding: 0.75rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  color: var(--text-main);
  cursor: pointer;
}

.projects-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: var(--space-6);
}

.project-card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  padding: var(--space-6);
  border-radius: 16px;
  text-decoration: none;
  color: inherit;
  transition: all var(--transition-smooth);
  display: flex;
  flex-direction: column;
}

.project-card:hover {
  transform: translateY(-5px);
  border-color: var(--brand-primary);
  box-shadow: 0 10px 30px rgba(0,0,0,0.2);
}

.card-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-3);
}

.category {
  font-size: 0.75rem;
  text-transform: uppercase;
  color: var(--text-muted);
  font-weight: bold;
}

.level-badge {
  font-size: 0.7rem;
  padding: 0.2rem 0.6rem;
  border-radius: 4px;
  font-weight: 800;
  text-transform: uppercase;
}

.level-badge.beginner { background: #22c55e; color: #052e16; }
.level-badge.intermediate { background: #eab308; color: #422006; }
.level-badge.advanced { background: #ef4444; color: #450a0a; }

.project-card h3 {
  margin: 0 0 var(--space-2) 0;
  font-size: 1.5rem;
}

.project-card p {
  color: var(--text-muted);
  font-size: 0.95rem;
  flex-grow: 1;
  margin-bottom: var(--space-4);
}

.tech-stack {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.tech-tag {
  font-size: 0.75rem;
  background: rgba(255,255,255,0.05);
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  color: var(--text-muted);
  border: 1px solid var(--border-color);
}

.no-results {
  text-align: center;
  padding: var(--space-8);
  color: var(--text-muted);
}
</style>
