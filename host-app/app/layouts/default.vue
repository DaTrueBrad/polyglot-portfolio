<script setup lang="ts">
import { projects } from '~/data/projects.gen'

const route = useRoute()
const router = useRouter()

const isMenuOpen = ref(false)
const menuToggleRef = ref<HTMLButtonElement | null>(null)

const navLinks = [
  { to: '/', label: 'Home', matchPrefix: false },
  { to: '/projects', label: 'Projects', matchPrefix: true },
  { to: '/about', label: 'About', matchPrefix: false },
  { to: '/author', label: 'Author', matchPrefix: false },
] as const

const isNavActive = (item: (typeof navLinks)[number]) =>
  item.matchPrefix ? route.path.startsWith(item.to) : route.path === item.to

const closeMenu = (restoreFocus = false) => {
  if (!isMenuOpen.value) return
  isMenuOpen.value = false
  if (restoreFocus) {
    nextTick(() => menuToggleRef.value?.focus())
  }
}

const toggleMenu = () => {
  isMenuOpen.value = !isMenuOpen.value
}

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape' && isMenuOpen.value) {
    closeMenu(true)
  }
}

watch(() => route.fullPath, () => {
  closeMenu()
})

let desktopQuery: MediaQueryList | null = null
const onMediaChange = (event: MediaQueryListEvent) => {
  if (event.matches) closeMenu()
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  desktopQuery = window.matchMedia('(min-width: 641px)')
  desktopQuery.addEventListener('change', onMediaChange)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  desktopQuery?.removeEventListener('change', onMediaChange)
})

const activeProjectSlug = computed(() => {
  const match = route.path.match(/^\/projects\/([^/]+)/)
  return match ? match[1] : null
})

const activeProject = computed(() => {
  if (!activeProjectSlug.value) return null
  const found = projects.find(p => p.slug === activeProjectSlug.value)
  if (found) return found

  const title = activeProjectSlug.value
    .split('-')
    .filter(Boolean)
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')

  return {
    slug: activeProjectSlug.value,
    title: title || 'Project Sandbox',
    category: 'Project',
    level: 'Planned',
    tech: [] as readonly string[],
  }
})

const stackSentence = computed(() => {
  const tech = activeProject.value?.tech ?? []
  if (tech.length === 0) return 'an isolated micro-frontend runtime'
  if (tech.length === 1) return tech[0]
  if (tech.length === 2) return `${tech[0]} & ${tech[1]}`
  return `${tech.slice(0, -1).join(', ')} & ${tech[tech.length - 1]}`
})

const goBack = () => {
  if (import.meta.client && window.history.state?.back) {
    router.back()
  } else {
    navigateTo('/projects')
  }
}
</script>

<template>
  <div class="app-shell">
    <header class="navbar">
      <div class="container nav-inner">
        <NuxtLink to="/" class="logo" aria-label="Polyglot Lab Home" @click="closeMenu()">
          <BrandLogo />
        </NuxtLink>

        <nav class="desktop-nav" aria-label="Primary">
          <NuxtLink
            v-for="item in navLinks"
            :key="item.to"
            :to="item.to"
            :class="{ 'active-link': isNavActive(item) }"
            :aria-current="isNavActive(item) ? 'page' : undefined"
          >
            {{ item.label }}
          </NuxtLink>
        </nav>

        <button
          ref="menuToggleRef"
          type="button"
          class="menu-toggle"
          :aria-expanded="isMenuOpen"
          aria-controls="mobile-nav"
          :aria-label="isMenuOpen ? 'Close navigation menu' : 'Open navigation menu'"
          @click="toggleMenu"
        >
          <span class="hamburger-bars" aria-hidden="true">
            <span class="bar"></span>
            <span class="bar"></span>
            <span class="bar"></span>
          </span>
        </button>
      </div>

      <Transition name="mobile-drawer">
        <nav
          v-if="isMenuOpen"
          id="mobile-nav"
          class="mobile-nav"
          aria-label="Mobile primary"
        >
          <div class="container mobile-nav-inner">
            <NuxtLink
              v-for="item in navLinks"
              :key="item.to"
              :to="item.to"
              class="mobile-nav-link"
              :class="{ 'active-link': isNavActive(item) }"
              :aria-current="isNavActive(item) ? 'page' : undefined"
              @click="closeMenu()"
            >
              <span>{{ item.label }}</span>
              <span v-if="isNavActive(item)" class="mobile-active-dot" aria-hidden="true"></span>
            </NuxtLink>
          </div>
        </nav>
      </Transition>
    </header>

    <Transition name="backdrop-fade">
      <div
        v-if="isMenuOpen"
        class="mobile-nav-backdrop"
        aria-hidden="true"
        @click="closeMenu()"
      ></div>
    </Transition>

    <div
      v-if="activeProject"
      class="project-runtime-bar"
      role="region"
      aria-label="Active project runtime stack"
    >
      <div class="container runtime-bar-inner">
        <div class="runtime-summary">
          <span class="runtime-indicator" aria-hidden="true"></span>
          <span class="runtime-eyebrow">// RUNTIME</span>
          <span class="runtime-divider" aria-hidden="true">|</span>
          <p class="runtime-copy">
            <strong>{{ activeProject.title }}</strong>
            <span class="runtime-muted"> &mdash; built in </span>
            <span class="runtime-highlight">{{ stackSentence }}</span>
          </p>
        </div>

        <div v-if="activeProject.tech.length > 0" class="runtime-tags" aria-label="Technologies used">
          <span
            v-for="(item, index) in activeProject.tech"
            :key="item"
            :class="['runtime-tag', { primary: index === 0 }]"
          >
            {{ item }}
          </span>
        </div>
      </div>
    </div>

    <main :class="['container', 'content', { 'has-project-bar': Boolean(activeProject) }]">
      <div v-if="activeProject" class="project-nav-row">
        <button type="button" class="project-back-btn" @click="goBack">
          <svg class="back-icon" viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <path
              d="M10 3.5 5.5 8 10 12.5"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          <span>Back</span>
        </button>
      </div>

      <slot />
    </main>

    <footer class="footer">
      <div class="container footer-inner">
        <p class="footer-copy">&copy; {{ new Date().getFullYear() }} Polyglot Engineering Lab</p>
        <div class="footer-meta">
          <span>vue</span>
          <span class="meta-sep" aria-hidden="true">·</span>
          <span>go</span>
          <span class="meta-sep" aria-hidden="true">·</span>
          <span>node</span>
          <span class="meta-sep" aria-hidden="true">·</span>
          <span>python</span>
          <span class="meta-sep" aria-hidden="true">·</span>
          <span>rust</span>
        </div>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background-color: var(--bg-primary);
}

.navbar {
  background: rgba(9, 11, 15, 0.85);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border-subtle);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  height: 64px;
}

.logo {
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
  text-decoration: none;
}

.desktop-nav {
  display: flex;
  align-items: center;
  gap: var(--space-6);
}

.desktop-nav a {
  position: relative;
  color: var(--text-muted);
  font-size: 0.92rem;
  font-weight: 500;
  padding: 0.35rem 0;
  white-space: nowrap;
  transition: color var(--transition-fast);
}

.desktop-nav a::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -2px;
  height: 2px;
  border-radius: 1px;
  background: var(--brand-primary);
  transform: scaleX(0);
  transform-origin: left;
  transition: transform var(--transition-fast);
}

.desktop-nav a:hover {
  color: var(--text-main);
}

.desktop-nav a.active-link {
  color: var(--brand-primary);
}

.desktop-nav a.active-link::after {
  transform: scaleX(1);
}

.menu-toggle {
  display: none;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  padding: 0;
  flex-shrink: 0;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-main);
  cursor: pointer;
  transition:
    border-color var(--transition-fast),
    background-color var(--transition-fast),
    color var(--transition-fast);
}

.menu-toggle:hover,
.menu-toggle[aria-expanded='true'] {
  color: var(--brand-primary);
  border-color: var(--brand-primary-border);
  background: var(--brand-primary-soft);
}

.hamburger-bars {
  position: relative;
  width: 18px;
  height: 14px;
}

.hamburger-bars .bar {
  position: absolute;
  left: 0;
  width: 100%;
  height: 2px;
  border-radius: 1px;
  background: currentColor;
  transition:
    transform var(--transition-fast),
    opacity var(--transition-fast);
}

.hamburger-bars .bar:nth-child(1) {
  top: 0;
}

.hamburger-bars .bar:nth-child(2) {
  top: 6px;
}

.hamburger-bars .bar:nth-child(3) {
  bottom: 0;
}

.menu-toggle[aria-expanded='true'] .bar:nth-child(1) {
  transform: translateY(6px) rotate(45deg);
}

.menu-toggle[aria-expanded='true'] .bar:nth-child(2) {
  opacity: 0;
  transform: scaleX(0);
}

.menu-toggle[aria-expanded='true'] .bar:nth-child(3) {
  transform: translateY(-6px) rotate(-45deg);
}

.mobile-nav {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: rgba(12, 15, 21, 0.98);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--border-color);
  box-shadow: 0 18px 38px rgba(0, 0, 0, 0.5);
}

.mobile-nav-inner {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding-top: 0.75rem;
  padding-bottom: 1rem;
}

.mobile-nav-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 44px;
  padding: 0.65rem 0.9rem;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  color: var(--text-muted);
  font-size: 0.98rem;
  font-weight: 500;
  transition:
    color var(--transition-fast),
    background-color var(--transition-fast),
    border-color var(--transition-fast);
}

.mobile-nav-link:hover {
  color: var(--text-main);
  background: var(--bg-secondary);
}

.mobile-nav-link.active-link {
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
  border-color: var(--brand-primary-border);
}

.mobile-active-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--brand-primary);
  box-shadow: 0 0 8px var(--brand-primary);
}

.mobile-nav-backdrop {
  position: fixed;
  inset: 0;
  z-index: 90;
  background: rgba(9, 11, 15, 0.65);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
}

.mobile-drawer-enter-active,
.mobile-drawer-leave-active {
  transition:
    opacity var(--transition-fast),
    transform var(--transition-smooth);
}

.mobile-drawer-enter-from,
.mobile-drawer-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

.backdrop-fade-enter-active,
.backdrop-fade-leave-active {
  transition: opacity var(--transition-fast);
}

.backdrop-fade-enter-from,
.backdrop-fade-leave-to {
  opacity: 0;
}

@media (min-width: 641px) {
  .mobile-nav,
  .mobile-nav-backdrop {
    display: none;
  }
}

.project-runtime-bar {
  background: var(--code-bg);
  border-bottom: 1px solid var(--border-color);
  box-shadow: inset 0 -1px 0 rgba(86, 204, 242, 0.08);
}

.runtime-bar-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  min-height: 44px;
  padding-top: 0.5rem;
  padding-bottom: 0.5rem;
  flex-wrap: wrap;
}

.runtime-summary {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
  min-width: 0;
}

.runtime-indicator {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--brand-primary);
  box-shadow: 0 0 8px var(--brand-primary);
  flex-shrink: 0;
}

.runtime-eyebrow {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
  white-space: nowrap;
}

.runtime-divider {
  color: var(--border-strong);
  font-family: var(--font-mono);
  font-size: 0.78rem;
}

.runtime-copy {
  margin: 0;
  font-size: 0.84rem;
  color: var(--text-main);
  line-height: 1.4;
}

.runtime-copy strong {
  font-weight: 600;
  color: var(--text-main);
}

.runtime-muted {
  color: var(--text-muted);
}

.runtime-highlight {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--brand-primary);
}

.runtime-tags {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.runtime-tag {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 500;
  padding: 0.16rem 0.55rem;
  border-radius: var(--radius-sm);
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  color: var(--text-muted);
  white-space: nowrap;
}

.runtime-tag.primary {
  background: var(--brand-primary-soft);
  border-color: var(--brand-primary-border);
  color: var(--brand-primary);
  font-weight: 600;
}

.content {
  flex: 1;
  padding-top: var(--space-8);
  padding-bottom: var(--space-8);
}

.content.has-project-bar {
  padding-top: var(--space-4);
}

.project-nav-row {
  display: flex;
  align-items: center;
  margin-bottom: var(--space-4);
}

.project-back-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.35rem 0.75rem 0.35rem 0.55rem;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 500;
  cursor: pointer;
  transition:
    color var(--transition-fast),
    border-color var(--transition-fast),
    background-color var(--transition-fast);
}

.project-back-btn:hover {
  color: var(--brand-primary);
  border-color: var(--brand-primary-border);
  background: var(--brand-primary-soft);
}

.back-icon {
  width: 0.9rem;
  height: 0.9rem;
  transition: transform var(--transition-fast);
}

.project-back-btn:hover .back-icon {
  transform: translateX(-2px);
}

.footer {
  background: var(--bg-primary);
  border-top: 1px solid var(--border-subtle);
  padding: var(--space-4) 0;
  margin-top: var(--space-8);
}

.footer-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
}

.footer-copy {
  margin: 0;
  font-size: 0.85rem;
  color: var(--text-subtle);
}

.footer-meta {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--text-subtle);
  letter-spacing: 0.02em;
}

.meta-sep {
  color: var(--brand-secondary);
  opacity: 0.8;
}

@media (max-width: 640px) {
  .nav-inner {
    height: 58px;
  }

  .desktop-nav {
    display: none;
  }

  .menu-toggle {
    display: inline-flex;
  }

  .footer-inner {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-2);
  }
}

@media (prefers-reduced-motion: reduce) {
  .hamburger-bars .bar,
  .mobile-drawer-enter-active,
  .mobile-drawer-leave-active,
  .backdrop-fade-enter-active,
  .backdrop-fade-leave-active {
    transition: none;
  }
}
</style>
