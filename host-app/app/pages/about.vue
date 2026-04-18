<template>
  <div class="about-page">
    <header class="about-header">
      <h1>The <span class="highlight">Philosophy.</span></h1>
      <p class="subtitle">Coding was never about the code.</p>
    </header>

    <div class="content-grid">
      <section class="bio">
        <h2>Problem over Syntax</h2>
        <p>
          I've always believed that code is just a medium. Coding was never really about the 
          act of writing lines of text—it was always about <strong>solving problems</strong>. 
          The syntax is secondary; the impact is what matters.
        </p>
        <p>
          This portfolio is built on that exact premise. Each project here represents a 
          different challenge solved through a different medium. Whether it's a Go microservice, 
          a Python ML pipeline, or a Vue-driven design system, the goal remains the same: 
          finding the most effective way to bridge the gap between a problem and its solution.
        </p>
      </section>

      <section class="principles">
        <h2>Core Principles</h2>
        <ul class="principles-list">
          <li>
            <strong>Medium Agnostic:</strong> I don't tie my identity to a single language. 
            I choose the ecosystem that best fits the problem at hand, treating every 
            new language as another brush in the toolkit.
          </li>
          <li>
            <strong>Intentional Engineering:</strong> Every architectural decision and 
            every line of code should serve the ultimate goal of solving the problem 
            efficiently and maintainably.
          </li>
          <li>
            <strong>Continuous Translation:</strong> Technical expertise is the ability 
            to translate complex human needs into reliable digital systems. I focus on 
            the accuracy and elegance of that translation.
          </li>
        </ul>
      </section>

      <section class="tech-stack">
        <h2>The Mediums</h2>
        <div class="stack-grid">
          <div class="stack-category">
            <h3>Web Interfaces</h3>
            <p>Vue, Nuxt, TypeScript, Web Components (Custom Elements)</p>
          </div>
          <div class="stack-category">
            <h3>Systems & Logic</h3>
            <p>Node.js, Go, Python (FastAPI), SQL</p>
          </div>
          <div class="stack-category">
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
  padding: var(--space-12) 0;
  max-width: 800px;
  margin: 0 auto;
}

.about-header {
  margin-bottom: var(--space-12);
  text-align: center;
}

.about-header h1 {
  font-size: 4rem;
  font-weight: 900;
  margin-bottom: var(--space-2);
}

.subtitle {
  font-size: 1.5rem;
  color: var(--text-muted);
  font-style: italic;
}

.content-grid {
  display: flex;
  flex-direction: column;
  gap: var(--space-12);
}

section h2 {
  font-size: 2rem;
  margin-bottom: var(--space-6);
  color: var(--brand-primary);
  display: flex;
  align-items: center;
  gap: var(--space-4);
}

section h2::after {
  content: '';
  flex-grow: 1;
  height: 1px;
  background: var(--border-color);
}

.bio p {
  font-size: 1.25rem;
  line-height: 1.8;
  margin-bottom: var(--space-6);
  color: var(--text-main);
}

.principles-list {
  list-style: none;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.principles-list li {
  font-size: 1.125rem;
  line-height: 1.6;
}

.principles-list strong {
  color: var(--brand-secondary);
  display: block;
  font-size: 1.25rem;
  margin-bottom: var(--space-1);
}

.stack-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-6);
}

.stack-category {
  background: var(--card-bg);
  padding: var(--space-6);
  border-radius: 12px;
  border: 1px solid var(--border-color);
}

.stack-category h3 {
  margin-bottom: var(--space-3);
  font-size: 1.25rem;
}

.stack-category p {
  color: var(--text-muted);
  line-height: 1.5;
}

@media (max-width: 768px) {
  .about-header h1 {
    font-size: 3rem;
  }
}
</style>
