<template>
  <div class="about-page">
    <header class="about-header">
      <span class="eyebrow">// PHILOSOPHY</span>
      <h1>The <span class="highlight">Philosophy.</span></h1>
      <p class="subtitle">Languages are tools. The work is understanding the problem.</p>
    </header>

    <div class="content-grid">
      <section class="bio">
        <h2>Problem over Syntax</h2>
        <p>
          Code is a medium, not the point. Software engineering has never been about writing
          syntax for its own sake—it is about <strong>solving concrete problems</strong>
          clearly and reliably.
        </p>
        <p>
          Each project in this workspace tackles a different constraint using the runtime that
          fits it best: a Go worker pool, a Python inference service, or a framework-agnostic
          component library built with Web Components. Building them from the ground up exposes
          the trade-offs that frameworks usually hide.
        </p>
      </section>

      <section class="principles">
        <h2>Core Principles</h2>
        <ul class="principles-list">
          <li>
            <strong>Medium Agnostic</strong>
            <p>
              No single language fits every job. Picking the right tool means understanding what
              each ecosystem makes simple and where it pushes back.
            </p>
          </li>
          <li>
            <strong>Intentional Engineering</strong>
            <p>
              Every abstraction and dependency should earn its keep. Smaller, explicit systems
              are easier to reason about, debug, and change later.
            </p>
          </li>
          <li>
            <strong>Continuous Translation</strong>
            <p>
              Most engineering work is translating messy real-world requirements into predictable
              interfaces, data flows, and failure boundaries.
            </p>
          </li>
        </ul>
      </section>

      <section class="tech-stack">
        <h2>The Mediums</h2>
        <div class="stack-grid">
          <div class="stack-category">
            <span class="stack-index">01 / UI</span>
            <h3>Web Interfaces</h3>
            <p>Vue, Nuxt, TypeScript, Web Components (Custom Elements)</p>
          </div>
          <div class="stack-category">
            <span class="stack-index">02 / BACKEND</span>
            <h3>Systems &amp; Logic</h3>
            <p>Node.js, Go, Python (FastAPI), Redis, SQL</p>
          </div>
          <div class="stack-category">
            <span class="stack-index">03 / INFRA</span>
            <h3>Orchestration</h3>
            <p>Docker, GCP, CI/CD Pipelines, GitHub Actions</p>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.about-page {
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

.about-header {
  margin-bottom: var(--space-8);
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--border-subtle);
}

.about-header h1 {
  font-size: clamp(2.4rem, 5vw, 3.5rem);
  font-weight: 800;
  letter-spacing: -0.035em;
  margin-bottom: var(--space-3);
}

.highlight {
  color: var(--brand-primary);
}

.subtitle {
  font-size: 1.2rem;
  color: var(--text-muted);
  margin: 0;
  max-width: 65ch;
}

.content-grid {
  display: flex;
  flex-direction: column;
  gap: var(--space-8);
}

section h2 {
  font-size: 1.5rem;
  font-weight: 700;
  margin-bottom: var(--space-4);
  color: var(--brand-primary);
  display: flex;
  align-items: center;
  gap: var(--space-4);
}

section h2::after {
  content: '';
  flex-grow: 1;
  height: 1px;
  background: var(--border-subtle);
}

.bio p {
  font-size: 1.05rem;
  line-height: 1.75;
  margin-bottom: var(--space-4);
  color: var(--text-muted);
  max-width: 72ch;
}

.bio p:last-child {
  margin-bottom: 0;
}

.bio strong {
  color: var(--text-main);
  font-weight: 600;
}

.principles-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.principles-list li {
  padding-left: var(--space-4);
  border-left: 2px solid var(--border-color);
  transition: border-color var(--transition-fast);
}

.principles-list li:hover {
  border-left-color: var(--brand-secondary);
}

.principles-list strong {
  display: block;
  color: var(--brand-secondary);
  font-size: 1.05rem;
  font-weight: 600;
  margin-bottom: var(--space-1);
}

.principles-list p {
  margin: 0;
  font-size: 0.98rem;
  line-height: 1.65;
  color: var(--text-muted);
  max-width: 72ch;
}

.stack-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
}

.stack-category {
  background: var(--bg-secondary);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  border: 1px solid var(--border-color);
  transition: border-color var(--transition-smooth), background-color var(--transition-smooth);
}

.stack-category:hover {
  border-color: var(--brand-primary-border);
  background: var(--bg-elevated);
}

.stack-index {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--brand-secondary);
  margin-bottom: var(--space-2);
}

.stack-category h3 {
  margin-bottom: var(--space-2);
  font-size: 1.15rem;
  font-weight: 700;
}

.stack-category p {
  margin: 0;
  font-size: 0.92rem;
  color: var(--text-muted);
  line-height: 1.55;
}

@media (max-width: 640px) {
  .subtitle {
    font-size: 1.05rem;
  }
}
</style>
