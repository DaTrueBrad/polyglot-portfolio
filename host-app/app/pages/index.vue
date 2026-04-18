<template>
  <div class="home">
    <section class="hero">
      <div class="hero-content">
        <h1>Engineering with <span class="highlight">Intent.</span></h1>
        <p>A polyglot playground where code meets character.</p>
        <div class="hero-actions">
          <NuxtLink to="/projects">
            <base-button>Explore Projects</base-button>
          </NuxtLink>
          <NuxtLink to="/about">
            <base-button variant="outline">The Philosophy</base-button>
          </NuxtLink>
        </div>
      </div>
      <div class="hero-decoration">
         <!-- This could be a funky SVG or Wasm Canvas later -->
         <div class="blob"></div>
      </div>
    </section>

    <section class="featured">
      <div class="section-header">
        <h2>Featured Demos</h2>
        <p>The "First Class" citizens of this portfolio.</p>
      </div>
      <div class="grid">
        <div class="card">
          <div class="card-tag">Python / ML</div>
          <h3>ML Pipeline</h3>
          <p>Real-time data processing with a predictive heart.</p>
          <NuxtLink to="/projects/ml-pipeline" class="card-link">Initialize &rarr;</NuxtLink>
        </div>
        <div class="card">
          <div class="card-tag">Vue / Vite</div>
          <h3>Design System</h3>
          <p>The very tokens and components you are looking at right now.</p>
          <NuxtLink to="/projects/design-system" class="card-link">Inspect &rarr;</NuxtLink>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-8) 0;
  min-height: 60vh;
}

.hero-content {
  max-width: 600px;
}

.hero h1 {
  font-size: 4rem;
  font-weight: 900;
  margin-bottom: var(--space-4);
  letter-spacing: -0.04em;
}

.highlight {
  color: var(--brand-primary);
  position: relative;
}

.highlight::after {
  content: '';
  position: absolute;
  bottom: 10px;
  left: 0;
  width: 100%;
  height: 8px;
  background: var(--brand-primary);
  opacity: 0.2;
  z-index: -1;
}

.hero p {
  font-size: 1.5rem;
  color: var(--text-muted);
  margin-bottom: var(--space-8);
}

.hero-actions {
  display: flex;
  gap: var(--space-4);
}

.btn {
  padding: 0.8rem 2rem;
  border-radius: 8px;
  font-weight: 700;
  transition: all var(--transition-smooth);
}

.btn-primary {
  background: var(--brand-primary);
  color: var(--text-inverse);
}

.btn-primary:hover {
  background: var(--brand-secondary);
  transform: translateY(-3px);
  box-shadow: 0 10px 20px rgba(217, 70, 239, 0.3);
}

.btn-outline {
  border: 2px solid var(--border-color);
  color: var(--text-main);
}

.btn-outline:hover {
  border-color: var(--brand-primary);
  color: var(--brand-primary);
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: var(--space-6);
  margin-top: var(--space-8);
}

.card {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  padding: var(--space-6);
  border-radius: 16px;
  transition: all var(--transition-smooth);
}

.card:hover {
  border-color: var(--brand-primary);
  transform: translateY(-5px);
  box-shadow: 0 20px 40px rgba(0,0,0,0.2);
}

.card-tag {
  font-size: 0.7rem;
  text-transform: uppercase;
  font-weight: 800;
  color: var(--brand-secondary);
  margin-bottom: var(--space-2);
}

.card h3 {
  font-size: 1.5rem;
  margin-bottom: var(--space-2);
}

.card p {
  color: var(--text-muted);
  margin-bottom: var(--space-6);
}

.card-link {
  font-weight: 700;
  color: var(--brand-primary);
}

.blob {
  width: 300px;
  height: 300px;
  background: linear-gradient(135deg, var(--brand-primary), var(--brand-secondary));
  filter: blur(80px);
  opacity: 0.15;
  border-radius: 50%;
  animation: pulse 10s infinite alternate;
}

@keyframes pulse {
  from { transform: scale(1); }
  to { transform: scale(1.2); }
}

@media (max-width: 768px) {
  .hero {
    flex-direction: column;
    text-align: center;
  }
  .hero h1 { font-size: 3rem; }
  .hero-actions { justify-content: center; }
  .hero-decoration { display: none; }
}
</style>
