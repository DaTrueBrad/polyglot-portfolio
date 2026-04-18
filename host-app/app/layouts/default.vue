<script setup lang="ts">
const route = useRoute()
const isProjectsActive = computed(() => route.path.startsWith('/projects'))
</script>

<template>
  <div class="app-shell">
    <header class="navbar">
      <div class="container">
        <NuxtLink to="/" class="logo">
          <span class="logo-bracket">&lt;</span>
          Portfolio
          <span class="logo-bracket">/&gt;</span>
        </NuxtLink>
        <nav>
          <NuxtLink to="/">Home</NuxtLink>
          <NuxtLink to="/projects" :class="{ 'active-link': isProjectsActive }">Projects</NuxtLink>
          <NuxtLink to="/about">About</NuxtLink>
        </nav>
      </div>
    </header>

    <main class="content">
      <slot />
    </main>

    <footer class="footer">
      <div class="container">
        <p>&copy; {{ new Date().getFullYear() }} - Built with curiosity & caffeine.</p>
        <div class="footer-links">
           <span class="joke">"It worked on my machine."</span>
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
}

.navbar {
  background: rgba(15, 23, 42, 0.8);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid var(--border-color);
  padding: var(--space-4) 0;
  position: sticky;
  top: 0;
  z-index: 100;
}

.navbar .container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 var(--space-4);
}

.logo {
  font-size: 1.5rem;
  font-weight: 800;
  color: var(--text-main);
  letter-spacing: -0.02em;
}

.logo-bracket {
  color: var(--brand-primary);
  transition: color var(--transition-fast);
}

.logo:hover .logo-bracket {
  color: var(--brand-secondary);
}

nav a {
  color: var(--text-muted);
  font-weight: 500;
  margin-left: var(--space-6);
  transition: all var(--transition-fast);
}

nav a:hover, nav a.router-link-active, nav a.active-link {
  color: var(--brand-primary);
}

.content {
  flex: 1;
  max-width: 1200px;
  width: 100%;
  margin: 0 auto;
  padding: var(--space-8) var(--space-4);
}

.footer {
  background: var(--bg-secondary);
  padding: var(--space-8) 0;
  text-align: center;
  border-top: 1px solid var(--border-color);
  margin-top: var(--space-8);
}

.footer p {
  color: var(--text-muted);
  margin-bottom: var(--space-2);
}

.joke {
  font-size: 0.8rem;
  font-style: italic;
  color: var(--text-muted);
  opacity: 0.5;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 var(--space-4);
}
</style>
