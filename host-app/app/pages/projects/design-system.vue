<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, computed } from 'vue';

/**
 * Design System Explorer
 * 
 * This page serves as the documentation and live preview for our 
 * framework-agnostic design system.
 */

const components = [
  { 
    name: 'BaseAccordion', 
    tag: 'base-accordion', 
    principles: ['ARIA Expanded', 'Aria Controls', 'Animation States'],
    usage: '<base-accordion title="How does it work?">It uses Custom Elements!</base-accordion>'
  },
  { 
    name: 'BaseAvatar', 
    tag: 'base-avatar', 
    principles: ['Fallback Initials', 'Broken Image Handling', 'Circular Clipping'],
    usage: '<base-avatar name="John Doe" size="md"></base-avatar>'
  },
  { 
    name: 'BaseButton', 
    tag: 'base-button', 
    principles: ['Shadow DOM Encapsulation', 'Hover/Active States', 'Accessibility'],
    usage: '<base-button variant="primary">Click Me</base-button>'
  },
  { 
    name: 'BaseCard', 
    tag: 'base-card', 
    principles: ['Native Slot Architecture', 'Layout Hierarchy'],
    usage: '<base-card><h3 slot="header">Header</h3>Body Content</base-card>'
  },
  { 
    name: 'BaseChip', 
    tag: 'base-chip', 
    principles: ['Interactive States', 'ARIA Role Button', 'Removable Pattern'],
    usage: '<base-chip label="Vue.js" active clickable></base-chip>'
  },
  { 
    name: 'BaseInput', 
    tag: 'base-input', 
    principles: ['Input State Management', 'Native Event Bubbling', 'ARIA Accessibility'],
    usage: '<base-input label="Professional Label" hint="Keep it short" placeholder="Type something..."></base-input>'
  },
  { 
    name: 'BaseModal', 
    tag: 'base-modal', 
    principles: ['Focus Trapping', 'Keyboard Support (ESC)', 'ARIA Dialog'],
    usage: '<base-modal :show="isOpen" title="Welcome" @close="isOpen = false">Modal Content</base-modal>'
  },
  { 
    name: 'BaseProgress', 
    tag: 'base-progress', 
    principles: ['ARIA Role Progressbar', 'Dynamic Sizing', 'Visual Percentage'],
    usage: '<base-progress :value="60" label="Project Completion" show-value></base-progress>'
  },
  { 
    name: 'BaseTabs', 
    tag: 'base-tabs', 
    principles: ['W3C Tab Pattern', 'Keyboard Navigation', 'ARIA Selected'],
    usage: '<base-tabs :tabs=\'["Tab 1", "Tab 2"]\'>\n  <div slot="tab-0">Content 1</div>\n  <div slot="tab-1">Content 2</div>\n</base-tabs>'
  },
  { 
    name: 'BaseToast', 
    tag: 'base-toast', 
    principles: ['ARIA Live Status', 'Animated Transitions', 'Variant Styles'],
    usage: '<base-toast message="Success!" type="success" :show="true"></base-toast>'
  },
  { 
    name: 'BaseTooltip', 
    tag: 'base-tooltip', 
    principles: ['ARIA Describedby', 'Positioning Logic', 'Focus/Hover Triggers'],
    usage: '<base-tooltip text="Helpful info" position="top">\n  <span>Hover me</span>\n</base-tooltip>'
  }
]

const activeComponent = ref(components[0])
const isInitializing = ref(true)

// Demo states
const isModalOpen = ref(false)
const isToastVisible = ref(false)
const inputError = ref('')
const inputValue = ref('')
const progressValue = ref(45)
let progressInterval: any = null

const showToast = () => {
  isToastVisible.value = true
  setTimeout(() => {
    isToastVisible.value = false
  }, 3000)
}

const validateInput = (e: any) => {
  inputValue.value = e.target.value
  inputError.value = inputValue.value.length < 3 ? 'Too short!' : ''
}

// Sync active component with URL hash
watch(activeComponent, (newVal) => {
  if (newVal && !isInitializing.value) {
    window.location.hash = newVal.tag
  }
})

onMounted(() => {
  const hash = window.location.hash.replace('#', '')
  if (hash) {
    const found = components.find(c => c.tag === hash)
    if (found) activeComponent.value = found
  }
  
  // Animate progress bar demo
  progressInterval = setInterval(() => {
    progressValue.value = (progressValue.value + 5) % 105
  }, 2000)

  // A tiny delay to ensure everything is rendered before showing
  setTimeout(() => {
    isInitializing.value = false
  }, 100)
})

onUnmounted(() => {
  if (progressInterval) clearInterval(progressInterval)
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
          :class="['nav-item', { active: activeComponent?.name === comp.name }]"
          @click="activeComponent = comp"
        >
          {{ comp.name }}
        </button>
      </nav>
    </aside>

    <main class="main-content" v-if="activeComponent">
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
          <ClientOnly>
            <!-- Dynamically rendering the custom elements -->
            <div v-if="activeComponent.tag === 'base-accordion'" class="demo-stack full-width">
              <base-accordion title="What are Custom Elements?">
                Custom elements provide a way for authors to build their own fully-featured DOM elements.
              </base-accordion>
              <base-accordion title="Is this accessible?">
                Yes! It uses ARIA attributes like aria-expanded and aria-controls to ensure screen readers can navigate it correctly.
              </base-accordion>
            </div>

            <div v-if="activeComponent.tag === 'base-avatar'" class="demo-stack">
              <base-avatar name="Brady Bott" size="lg"></base-avatar>
              <base-avatar name="Vue JS" size="md"></base-avatar>
              <base-avatar name="John Doe" size="sm"></base-avatar>
            </div>

            <div v-if="activeComponent.tag === 'base-button'" class="demo-stack">
              <base-button>Primary</base-button>
              <base-button variant="outline">Outline</base-button>
              <base-button variant="ghost">Ghost</base-button>
              <base-button disabled>Disabled</base-button>
            </div>

            <div v-if="activeComponent.tag === 'base-card'" class="demo-stack">
              <base-card>
                <h3 slot="header">Architecture Card</h3>
                <p>This content is injected via a native Web Component slot.</p>
                <small slot="footer">Last updated: Today</small>
              </base-card>
            </div>

            <div v-if="activeComponent.tag === 'base-chip'" class="demo-stack">
              <base-chip label="Static Tag"></base-chip>
              <base-chip label="Clickable" clickable="true"></base-chip>
              <base-chip label="Active" active="true" clickable="true"></base-chip>
              <base-chip label="Removable" removable="true"></base-chip>
            </div>

            <div v-if="activeComponent.tag === 'base-input'" class="demo-stack full-width">
              <base-input 
                label="Interactive Validation" 
                placeholder="Type more than 3 chars..."
                :error="inputError"
                hint="Try typing something short to see the error state"
                @input="validateInput"
              ></base-input>
            </div>

            <div v-if="activeComponent.tag === 'base-modal'" class="demo-stack">
              <base-button @click="isModalOpen = true">Open Modal</base-button>
              <base-modal 
                :show="isModalOpen" 
                title="Design System Modal" 
                @close="isModalOpen = false"
              >
                <p>This modal is a Vue Custom Element with focus trapping and ESC key support.</p>
                <div slot="footer">
                  <base-button variant="ghost" @click="isModalOpen = false">Cancel</base-button>
                  <base-button @click="isModalOpen = false">Confirm</base-button>
                </div>
              </base-modal>
            </div>

            <div v-if="activeComponent.tag === 'base-progress'" class="demo-stack full-width">
              <base-progress 
                label="Overall System Health" 
                :value="progressValue" 
                show-value
              ></base-progress>
              <base-progress 
                label="Primary Skills" 
                :value="85" 
                show-value
              ></base-progress>
            </div>

            <div v-if="activeComponent.tag === 'base-tabs'" class="demo-stack full-width">
              <base-tabs :tabs='["Overview", "Features", "Code"]'>
                <div slot="tab-0">
                  <p>Our design system is built with Vue Custom Elements for maximum portability.</p>
                </div>
                <div slot="tab-1">
                  <ul>
                    <li>Shadow DOM encapsulation</li>
                    <li>ARIA compliant</li>
                    <li>CSS Variable driven</li>
                  </ul>
                </div>
                <div slot="tab-2">
                  <code>&lt;base-tabs&gt;...&lt;/base-tabs&gt;</code>
                </div>
              </base-tabs>
            </div>

            <div v-if="activeComponent.tag === 'base-toast'" class="demo-stack">
              <base-button @click="showToast">Trigger Success Toast</base-button>
              <base-toast 
                message="Project successfully updated!" 
                type="success" 
                :show="isToastVisible"
                @close="isToastVisible = false"
              ></base-toast>
            </div>

            <div v-if="activeComponent.tag === 'base-tooltip'" class="demo-stack">
              <base-tooltip text="Click to send email" position="top">
                <base-button variant="outline">Contact Me</base-button>
              </base-tooltip>
              <base-tooltip text="This is a bottom tooltip" position="bottom">
                <span style="color: var(--brand-primary); cursor: help;">Help Info</span>
              </base-tooltip>
            </div>
          </ClientOnly>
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

.full-width {
  width: 100%;
  flex-direction: column;
  align-items: stretch;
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
  white-space: pre-wrap;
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
