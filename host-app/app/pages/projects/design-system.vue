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
    name: 'BaseAlert', 
    tag: 'base-alert', 
    principles: ['ARIA Alert/Status', 'Dismissible Transitions', 'Named Action Slots'],
    usage: '<base-alert variant="success" title="Deployment Complete" message="Your build is live." dismissible></base-alert>'
  },
  { 
    name: 'BaseAvatar', 
    tag: 'base-avatar', 
    principles: ['Fallback Initials', 'Broken Image Handling', 'Circular Clipping'],
    usage: '<base-avatar name="John Doe" size="md"></base-avatar>'
  },
  { 
    name: 'BaseBadge', 
    tag: 'base-badge', 
    principles: ['Shadow Parts', 'Reduced-Motion Pulse', 'Tabular Numerals'],
    usage: '<base-badge variant="success" dot pulse>Live</base-badge>'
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
    principles: ['Glassmorphism', 'Slotchange Collapse', 'Interactive Lift & Glow'],
    usage: '<base-card variant="glass" interactive>\n  <h3 slot="header">Glass Card</h3>\n  <p>Body Content</p>\n  <small slot="footer">Updated today</small>\n</base-card>'
  },
  { 
    name: 'BaseCheckbox', 
    tag: 'base-checkbox', 
    principles: ['Indeterminate Mixed State', 'Composed Change Event', 'SVG Draw Animation'],
    usage: '<base-checkbox label="Enable analytics" description="Anonymous usage metrics only." checked></base-checkbox>'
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
    name: 'BaseSelect', 
    tag: 'base-select', 
    principles: ['WAI-ARIA Combobox', 'Shadow DOM Outside-Click', 'JSON or Array Options'],
    usage: '<base-select label="Language" options=\'[{"label":"Rust","value":"rust"},{"label":"TypeScript","value":"ts"}]\'></base-select>'
  },
  { 
    name: 'BaseSkeleton', 
    tag: 'base-skeleton', 
    principles: ['ARIA Busy Status', 'GPU Shimmer Wave', 'Reduced Motion Support'],
    usage: '<base-skeleton variant="text" lines="3" label="Loading article"></base-skeleton>'
  },
  { 
    name: 'BaseSlider', 
    tag: 'base-slider', 
    principles: ['Shadow DOM Range Track', 'Composed Input/Change Events', 'Tabular Value Readout'],
    usage: '<base-slider label="Learning Rate (η)" :value="0.25" min="0.01" max="1.6" step="0.01" decimals="2"></base-slider>'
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
    name: 'BaseToggle', 
    tag: 'base-toggle', 
    principles: ['ARIA Switch Role', 'Composed Change Event', 'Smooth Sliding Thumb'],
    usage: '<base-toggle label="Dark Mode" description="Use high-contrast slate palette." checked></base-toggle>'
  },
  { 
    name: 'BaseTooltip', 
    tag: 'base-tooltip', 
    principles: ['ARIA Describedby', 'Positioning Logic', 'Focus/Hover Triggers'],
    usage: '<base-tooltip text="Helpful info" position="top">\n  <span>Hover me</span>\n</base-tooltip>'
  }
]

const activeComponent = ref(components[0])

// Demo states
const isModalOpen = ref(false)
const isToastVisible = ref(false)
const inputError = ref('')
const inputValue = ref('')
const progressValue = ref(45)
const selectedLang = ref('rust')
const selectOptions = [
  { label: 'Rust', value: 'rust' },
  { label: 'TypeScript', value: 'ts' },
  { label: 'Python', value: 'py' },
  { label: 'Go', value: 'go' },
  { label: 'Assembly (Legacy)', value: 'asm', disabled: true }
]
const toggleEnabled = ref(true)
const checkboxChecked = ref(true)
const alertOpen = ref(true)
const sliderLrValue = ref(0.25)
const sliderHiddenUnits = ref(8)
let progressInterval: any = null

const onSliderLrInput = (e: Event) => {
  const detail = (e as CustomEvent<{ value: number }>).detail
  if (detail && typeof detail.value === 'number') sliderLrValue.value = detail.value
}

const onSliderUnitsInput = (e: Event) => {
  const detail = (e as CustomEvent<{ value: number }>).detail
  if (detail && typeof detail.value === 'number') sliderHiddenUnits.value = detail.value
}

const onSelectChange = (e: Event) => {
  const detail = (e as CustomEvent<{ value: string }>).detail
  if (detail) selectedLang.value = detail.value
}

const onToggleChange = (e: Event) => {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) toggleEnabled.value = detail.checked
}

const onCheckboxChange = (e: Event) => {
  const detail = (e as CustomEvent<{ checked: boolean }>).detail
  if (detail) checkboxChecked.value = detail.checked
}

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
  if (newVal && typeof window !== 'undefined') {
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
})

onUnmounted(() => {
  if (progressInterval) clearInterval(progressInterval)
})
</script>

<template>
  <div class="explorer">
    <aside class="sidebar">
      <div class="sidebar-header">
        <span class="sidebar-eyebrow">// EXPLORER</span>
        <div class="sidebar-title-row">
          <h3>Components</h3>
          <span class="component-count">{{ components.length }}</span>
        </div>
      </div>
      <nav class="component-nav" aria-label="Design system components">
        <button 
          v-for="comp in components" 
          :key="comp.name"
          type="button"
          :class="['nav-item', { active: activeComponent?.name === comp.name }]"
          @click="activeComponent = comp"
        >
          {{ comp.name }}
        </button>
      </nav>
    </aside>

    <main class="main-content" v-if="activeComponent">
      <section class="intro">
        <div class="intro-meta">
          <span class="tag-label">&lt;{{ activeComponent.tag }}&gt;</span>
        </div>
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

            <div v-if="activeComponent.tag === 'base-alert'" class="demo-stack full-width">
              <base-alert
                variant="success"
                title="Deployment complete"
                message="Your latest Web Components bundle is live."
                dismissible
                :open="alertOpen"
                @dismiss="alertOpen = false"
              ></base-alert>
              <base-alert
                variant="info"
                title="Framework-agnostic"
                message="Drop these custom elements into React, Vue, or plain HTML."
              ></base-alert>
              <base-alert
                variant="warning"
                title="Rate limit approaching"
                message="You have used 85% of your monthly quota."
              ></base-alert>
              <base-alert
                variant="error"
                title="Connection failed"
                message="Unable to reach the worker node."
              ></base-alert>
              <base-button v-if="!alertOpen" variant="outline" @click="alertOpen = true">
                Restore Dismissed Alert
              </base-button>
            </div>

            <div v-if="activeComponent.tag === 'base-avatar'" class="demo-stack">
              <base-avatar name="Brady Bott" size="lg"></base-avatar>
              <base-avatar name="Vue JS" size="md"></base-avatar>
              <base-avatar name="John Doe" size="sm"></base-avatar>
            </div>

            <div v-if="activeComponent.tag === 'base-badge'" class="demo-stack">
              <base-badge variant="success" dot pulse>Live</base-badge>
              <base-badge variant="primary">New</base-badge>
              <base-badge variant="secondary">Beta</base-badge>
              <base-badge variant="warning" dot>Degraded</base-badge>
              <base-badge variant="error" dot>Offline</base-badge>
              <base-badge variant="neutral" pill="false">v2.0.0</base-badge>
            </div>

            <div v-if="activeComponent.tag === 'base-button'" class="demo-stack">
              <base-button>Primary</base-button>
              <base-button variant="outline">Outline</base-button>
              <base-button variant="ghost">Ghost</base-button>
              <base-button disabled>Disabled</base-button>
            </div>

            <div v-if="activeComponent.tag === 'base-card'" class="demo-stack full-width">
              <base-card variant="glass" interactive>
                <h3 slot="header">Glassmorphism Interactive Card</h3>
                <p>Hover or focus this card to see the lift and neon border glow. Unused slots collapse cleanly via <code>slotchange</code>.</p>
                <small slot="footer">Variant: glass &bull; Interactive: true</small>
              </base-card>
              <base-card variant="outlined">
                <h3 slot="header">Outlined Card</h3>
                <p>Crisp transparent surface with semantic border tokens.</p>
              </base-card>
            </div>

            <div v-if="activeComponent.tag === 'base-checkbox'" class="demo-stack full-width">
              <base-checkbox
                label="Enable real-time telemetry"
                description="Stream live worker metrics to the dashboard."
                :checked="checkboxChecked"
                @change="onCheckboxChange"
              ></base-checkbox>
              <base-checkbox
                label="Partial selection (Indeterminate)"
                indeterminate
              ></base-checkbox>
              <base-checkbox
                label="Required acknowledgement"
                error="You must accept before continuing."
              ></base-checkbox>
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

            <div v-if="activeComponent.tag === 'base-select'" class="demo-stack full-width">
              <base-select
                label="Primary Language"
                name="language"
                :value="selectedLang"
                :options.prop="selectOptions"
                :hint="`Selected value: ${selectedLang}`"
                @change="onSelectChange"
              ></base-select>
            </div>

            <div v-if="activeComponent.tag === 'base-skeleton'" class="demo-stack full-width">
              <div style="display: flex; align-items: center; gap: 1rem;">
                <base-skeleton variant="circle" width="48px" height="48px" label="Loading avatar"></base-skeleton>
                <div style="flex: 1;">
                  <base-skeleton variant="text" lines="2" label="Loading profile name"></base-skeleton>
                </div>
              </div>
              <base-skeleton variant="rounded" height="120px" label="Loading media preview"></base-skeleton>
              <base-skeleton variant="text" lines="3" label="Loading description"></base-skeleton>
            </div>

            <div v-if="activeComponent.tag === 'base-slider'" class="demo-stack full-width">
              <base-slider
                label="Learning Rate (η)"
                :value="sliderLrValue"
                min="0.01"
                max="1.6"
                step="0.01"
                decimals="2"
                :hint="`Live composed input value: ${sliderLrValue.toFixed(2)}`"
                @input="onSliderLrInput"
              ></base-slider>
              <base-slider
                label="Hidden Layer Neurons (H)"
                variant="secondary"
                :value="sliderHiddenUnits"
                min="2"
                max="16"
                step="1"
                decimals="0"
                unit=" tanh"
                @input="onSliderUnitsInput"
              ></base-slider>
              <base-slider
                label="Locked Hyperparameter"
                value="60"
                min="0"
                max="100"
                unit="%"
                disabled
              ></base-slider>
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

            <div v-if="activeComponent.tag === 'base-toggle'" class="demo-stack full-width">
              <base-toggle
                label="Live Preview Sync"
                description="Automatically reflect state changes across components."
                size="md"
                :checked="toggleEnabled"
                @change="onToggleChange"
              ></base-toggle>
              <base-toggle label="Small switch" size="sm" checked></base-toggle>
              <base-toggle label="Large disabled switch" size="lg" disabled></base-toggle>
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
        <div class="section-label">Usage</div>
        <pre class="code-block"><code>{{ activeComponent.usage }}</code></pre>
      </section>

      <section class="principles-deep-dive">
        <div class="principles-header">
          <span class="sidebar-eyebrow">// ARCHITECTURE</span>
          <h2>Engineering Principles</h2>
        </div>
        <div class="principles-grid">
           <div class="principle-card accent-primary">
              <h4>Encapsulation</h4>
              <p>Every component uses the <strong>Shadow DOM</strong> to ensure that its internal styles never leak out and external styles never leak in.</p>
           </div>
           <div class="principle-card accent-secondary">
              <h4>Interoperability</h4>
              <p>Because these are registered as native <strong>Custom Elements</strong>, they can be used in any framework or plain HTML.</p>
           </div>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.explorer {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  gap: var(--space-8);
  width: 100%;
  min-height: 70vh;
}

.sidebar {
  border-right: 1px solid var(--border-color);
  padding-right: var(--space-4);
}

.sidebar-header {
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--border-subtle);
}

.sidebar-eyebrow {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
  margin-bottom: var(--space-1);
}

.sidebar-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
}

.sidebar-header h3 {
  margin: 0;
  font-size: 0.82rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-main);
}

.component-count {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--text-subtle);
  padding: 0.1rem 0.45rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  font-variant-numeric: tabular-nums;
}

.component-nav {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.nav-item {
  display: block;
  width: 100%;
  text-align: left;
  background: transparent;
  border: none;
  border-left: 2px solid transparent;
  color: var(--text-muted);
  padding: 0.48rem var(--space-3);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  cursor: pointer;
  font-family: var(--font-sans);
  font-size: 0.88rem;
  font-weight: 500;
  transition: color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast);
}

.nav-item:hover {
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
}

.nav-item.active {
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
  border-left-color: var(--brand-primary);
  font-weight: 600;
}

.nav-item:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 1px var(--brand-primary-border);
}

.intro {
  margin-bottom: var(--space-6);
}

.intro-meta {
  margin-bottom: var(--space-2);
}

.tag-label {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--brand-primary);
  padding: 0.16rem 0.55rem;
  background: var(--brand-primary-soft);
  border: 1px solid var(--brand-primary-border);
  border-radius: var(--radius-sm);
}

.intro h1 {
  margin: 0 0 var(--space-3) 0;
  font-size: clamp(2rem, 3.6vw, 2.75rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--text-main);
}

.tag-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.principle-tag {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.22rem 0.65rem;
  border-radius: 999px;
  background: var(--brand-secondary-soft);
  color: var(--brand-secondary);
  border: 1px solid var(--brand-secondary-border);
}

.preview-box {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  overflow: hidden;
  margin-bottom: var(--space-8);
}

.preview-header {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  background: var(--code-bg);
  padding: 0.6rem var(--space-4);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border-color);
}

.preview-header::before {
  content: '';
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--brand-primary);
}

.preview-area {
  padding: var(--space-8) var(--space-6);
  display: flex;
  justify-content: center;
  background-color: var(--bg-secondary);
  background-image: radial-gradient(var(--border-strong) 1px, transparent 1px);
  background-size: 20px 20px;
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

.section-label {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  margin-bottom: var(--space-2);
}

.code-block {
  margin: 0;
  background: var(--code-bg);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: var(--space-4);
  color: var(--brand-primary);
  font-family: var(--font-mono);
  font-size: 0.86rem;
  line-height: 1.6;
  overflow-x: auto;
  white-space: pre-wrap;
}

.code-block code {
  font-family: inherit;
  color: inherit;
}

.principles-header {
  margin-bottom: var(--space-4);
}

.principles-header h2 {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 600;
  letter-spacing: -0.015em;
  color: var(--text-main);
}

.principles-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}

.principle-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  padding: var(--space-4);
  border-radius: var(--radius-md);
}

.principle-card.accent-primary {
  border-left: 3px solid var(--brand-primary);
}

.principle-card.accent-secondary {
  border-left: 3px solid var(--brand-secondary);
}

.principle-card h4 {
  margin: 0 0 var(--space-2) 0;
  font-size: 1rem;
  color: var(--text-main);
}

.principle-card p {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.principle-card strong {
  color: var(--text-main);
  font-weight: 600;
}

@media (max-width: 768px) {
  .explorer {
    grid-template-columns: 1fr;
    gap: var(--space-6);
  }

  .sidebar {
    border-right: none;
    border-bottom: 1px solid var(--border-color);
    padding-right: 0;
    padding-bottom: var(--space-4);
  }

  .component-nav {
    flex-direction: row;
    flex-wrap: wrap;
    gap: 0.35rem;
  }

  .nav-item {
    width: auto;
    border-left: none;
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-sm);
    padding: 0.38rem 0.65rem;
    font-size: 0.8rem;
  }

  .nav-item.active {
    border-color: var(--brand-primary-border);
  }

  .principles-grid {
    grid-template-columns: 1fr;
  }
}
</style>
