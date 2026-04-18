<script setup lang="ts">
/**
 * Design System Explorer
 * 
 * This page serves as the documentation and live preview for our 
 * framework-agnostic design system.
 */

const components = [
  { 
    name: 'BaseButton', 
    tag: 'base-button', 
    principles: ['Shadow DOM Encapsulation', 'Hover/Active States', 'Accessibility'],
    usage: '<base-button variant="primary">Click Me</base-button>'
  },
  { 
    name: 'BaseInput', 
    tag: 'base-input', 
    principles: ['Input State Management', 'Native Event Bubbling'],
    usage: '<base-input label="Username" placeholder="Enter name..."></base-input>'
  },
  { 
    name: 'BaseCard', 
    tag: 'base-card', 
    principles: ['Native Slot Architecture', 'Layout Hierarchy'],
    usage: '<base-card>\n  <h3 slot="header">Header</h3>\n  Body Content\n</base-card>'
  }
]

const activeComponent = ref(components[0])
const isInitializing = ref(true)

// Sync active component with URL hash
watch(activeComponent, (newVal) => {
  if (!isInitializing.value) {
    window.location.hash = newVal.tag
  }
})

onMounted(() => {
  const hash = window.location.hash.replace('#', '')
  if (hash) {
    const found = components.find(c => c.tag === hash)
    if (found) activeComponent.value = found
  }
  
  // A tiny delay to ensure everything is rendered before showing
  setTimeout(() => {
    isInitializing.value = false
  }, 100)
})
</script>

<template>
  <div v-if="isInitializing" class="explorer-loading">
     <div class="loader"></div>
     <p>Initialing Component Explorer...</p>
  </div>
  <div v-else class="explorer">
    <aside class="sidebar">
      <div class="sidebar-header">
        <h3>Components</h3>
      </div>
      <nav class="component-nav">
        <button 
          v-for="comp in components" 
          :key="comp.name"
          :class="['nav-item', { active: activeComponent.name === comp.name }]"
          @click="activeComponent = comp"
        >
          {{ comp.name }}
        </button>
      </nav>
    </aside>

    <main class="main-content">
      <section class="intro">
        <h1>{{ activeComponent.name }}</h1>
        <div class="tag-cloud">
          <span v-for="p in activeComponent.principles" :key="p" class="principle-tag">
            {{ p }}
          </span>
        </div>
      </section>

      <section class="preview-box">
        <div class="preview-header">Live Preview</div>
        <div class="preview-area">
          <!-- Dynamically rendering the custom elements -->
          <div v-if="activeComponent.tag === 'base-button'" class="demo-stack">
            <base-button>Primary</base-button>
            <base-button variant="outline">Outline</base-button>
            <base-button variant="ghost">Ghost</base-button>
            <base-button disabled>Disabled</base-button>
          </div>

          <div v-if="activeComponent.tag === 'base-input'" class="demo-stack">
            <base-input label="Professional Label" placeholder="Type something..."></base-input>
          </div>

          <div v-if="activeComponent.tag === 'base-card'" class="demo-stack">
            <base-card>
              <h3 slot="header">Architecture Card</h3>
              <p>This content is injected via a native Web Component slot.</p>
              <small slot="footer">Last updated: Today</small>
            </base-card>
          </div>
        </div>
      </section>

      <section class="usage">
        <div class="preview-header">Usage</div>
        <pre class="code-block"><code>{{ activeComponent.usage }}</code></pre>
      </section>

      <section class="principles-deep-dive">
        <h2>Engineering Principles</h2>
        <div class="principles-grid">
           <div class="principle-card">
              <h4>Encapsulation</h4>
              <p>Every component uses the <strong>Shadow DOM</strong> to ensure that its internal styles never leak out and external styles never leak in.</p>
           </div>
           <div class="principle-card">
              <h4>Interoperability</h4>
              <p>Because these are registered as native <strong>Custom Elements</strong>, they can be used in any framework or plain HTML.</p>
           </div>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.explorer-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 50vh;
  color: var(--text-muted);
}

.loader {
  width: 48px;
  height: 48px;
  border: 5px solid var(--bg-secondary);
  border-bottom-color: var(--brand-primary);
  border-radius: 50%;
  display: inline-block;
  box-sizing: border-box;
  animation: rotation 1s linear infinite;
  margin-bottom: var(--space-4);
}

@keyframes rotation {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.explorer {
  display: grid;
  grid-template-columns: 250px 1fr;
  gap: var(--space-8);
  min-height: 70vh;
}

.sidebar {
  border-right: 1px solid var(--border-color);
  padding-right: var(--space-4);
}

.sidebar-header h3 {
  font-size: 0.8rem;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--text-muted);
  margin-bottom: var(--space-4);
}

.nav-item {
  display: block;
  width: 100%;
  text-align: left;
  background: none;
  border: none;
  color: var(--text-muted);
  padding: var(--space-2) var(--space-3);
  border-radius: 6px;
  cursor: pointer;
  font-weight: 500;
  transition: all var(--transition-fast);
  margin-bottom: var(--space-1);
}

.nav-item:hover, .nav-item.active {
  color: var(--brand-primary);
  background: rgba(0, 220, 130, 0.05);
}

.nav-item.active {
  font-weight: 700;
  border-left: 3px solid var(--brand-primary);
  border-radius: 0 6px 6px 0;
}

.intro h1 {
  font-size: 3rem;
  margin-bottom: var(--space-2);
}

.tag-cloud {
  display: flex;
  gap: var(--space-2);
  margin-bottom: var(--space-8);
}

.principle-tag {
  background: var(--bg-secondary);
  color: var(--brand-secondary);
  font-size: 0.75rem;
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-weight: 600;
  border: 1px solid var(--border-color);
}

.preview-box {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: var(--space-8);
}

.preview-header {
  background: rgba(255,255,255,0.03);
  padding: var(--space-2) var(--space-4);
  font-size: 0.75rem;
  text-transform: uppercase;
  font-weight: 700;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border-color);
}

.preview-area {
  padding: var(--space-8);
  display: flex;
  justify-content: center;
}

.demo-stack {
  display: flex;
  gap: var(--space-4);
  align-items: center;
  flex-wrap: wrap;
}

.usage {
  margin-bottom: var(--space-8);
}

.code-block {
  background: #000;
  padding: var(--space-4);
  border-radius: 8px;
  color: var(--brand-primary);
  font-family: monospace;
  overflow-x: auto;
}

.principles-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-4);
  margin-top: var(--space-4);
}

.principle-card {
  background: var(--bg-secondary);
  padding: var(--space-4);
  border-radius: 8px;
  border-left: 4px solid var(--brand-primary);
}

.principle-card h4 {
  margin-bottom: var(--space-2);
  color: var(--text-main);
}

.principle-card p {
  font-size: 0.9rem;
  color: var(--text-muted);
}

@media (max-width: 768px) {
  .explorer {
    grid-template-columns: 1fr;
  }
  .sidebar {
    border-right: none;
    border-bottom: 1px solid var(--border-color);
    padding-bottom: var(--space-4);
  }
}
</style>
