<script setup lang="ts">
const route = useRoute()
const slug = route.params.slug as string

// This is where we would fetch project metadata
// and decide HOW to render it (Iframe, Web Component, or Wasm)
const project = {
  title: slug.split('-').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' '),
  description: `This is a demo of the ${slug} project.`,
  type: slug === 'ml-pipeline' ? 'iframe' : 'web-component' // Example logic
}
</script>

<template>
  <div class="project-view">
    <div class="project-header">
      <NuxtLink to="/projects" class="back-link">&larr; Back to Projects</NuxtLink>
      <h1>{{ project.title }}</h1>
      <p>{{ project.description }}</p>
    </div>

    <div class="project-container">
      <!-- MFE Mounting Point -->
      <div v-if="project.type === 'iframe'" class="iframe-wrapper">
        <p class="placeholder-text">Project content would be loaded here via iframe...</p>
        <div class="mock-browser">
          <div class="mock-nav">https://portfolio.dev/projects/{{ slug }}</div>
          <div class="mock-content">
             [ PROJECT INTERFACE FOR {{ slug.toUpperCase() }} ]
          </div>
        </div>
      </div>
      
      <div v-else class="web-component-wrapper">
        <p class="placeholder-text">Project content would be mounted here as a Web Component...</p>
        <div class="mock-component">
           &lt;{{ slug }}-demo /&gt;
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.project-view {
  max-width: 1000px;
  margin: 0 auto;
}

.project-header {
  margin-bottom: 2rem;
  border-bottom: 1px solid #eee;
  padding-bottom: 1rem;
}

.back-link {
  color: #666;
  text-decoration: none;
  font-size: 0.9rem;
  display: block;
  margin-bottom: 1rem;
}

.project-container {
  background: #f9f9f9;
  border-radius: 12px;
  min-height: 500px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 2px dashed #ddd;
}

.placeholder-text {
  color: #999;
  font-style: italic;
  margin-bottom: 2rem;
}

.mock-browser {
  width: 80%;
  border: 1px solid #ccc;
  border-radius: 6px;
  overflow: hidden;
  background: white;
}

.mock-nav {
  background: #eee;
  padding: 0.5rem;
  font-size: 0.8rem;
  font-family: monospace;
  border-bottom: 1px solid #ccc;
}

.mock-content {
  height: 200px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  color: #00dc82;
}

.mock-component {
  background: #222;
  color: #00dc82;
  padding: 2rem;
  border-radius: 8px;
  font-family: monospace;
  font-size: 1.2rem;
}
</style>
