<script setup lang="ts">
useSeoMeta({
  title: 'The Philosophy · Polyglot Lab',
  description:
    'Problem over syntax: languages are tools, and the work is understanding the problem. On architectural judgment, clear communication, AI, and building across runtimes.',
})
</script>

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

      <section class="ai-philosophy">
        <h2>AI: Depth Over Keystrokes</h2>
        <div class="bio ai-intro">
          <p>
            AI shifts where the effort goes, not what matters. When generating syntax and
            scaffolding takes seconds, the bottleneck moves from <strong>typing code</strong> to
            <strong>understanding systems</strong>. Used well, AI lets engineers work more deeply —
            spending less energy recalling APIs and boilerplate, and more on invariants, data flow,
            failure boundaries, and trade-offs.
          </p>
          <p>
            That leverage cuts both ways. Models produce plausible output quickly, which makes shallow
            understanding cheap to fake and expensive to ship. The engineers who get the most out of
            AI pair strong architectural judgment with clear communication and fast, disciplined
            iteration.
          </p>
        </div>

        <div class="ai-pillars">
          <article class="ai-pillar">
            <span class="pillar-index">01 / ARCHITECTURE</span>
            <h3>Architectural Depth Wins</h3>
            <p>
              AI is most effective in the hands of someone who understands system design. Engineers
              with strong architectural understanding decompose problems into clean boundaries, give
              models the right constraints, and catch plausible-but-wrong code before it ships. The
              deeper your mental model, the more leverage AI provides — technically and architecturally.
            </p>
          </article>

          <article class="ai-pillar">
            <span class="pillar-index">02 / COMMUNICATION</span>
            <h3>Clear Ideas Travel Further</h3>
            <p>
              AI amplifies intent, but only when that intent is articulated well. Communicating ideas
              clearly and thoroughly — in specs, prompts, and design discussions — and listening to
              clients until the real problem comes into focus are becoming more valuable, not less.
              Models reward people who can translate messy human needs into precise direction.
            </p>
          </article>

          <article class="ai-pillar">
            <span class="pillar-index">03 / ITERATION</span>
            <h3>Prototype, Test, Refine</h3>
            <p>
              When a working prototype takes an afternoon instead of a sprint, the advantage goes to
              people who can put real artifacts in front of clients and users early and iterate
              quickly. Fast feedback loops compound — as long as architectural discipline keeps rapid
              experiments from hardening into brittle systems.
            </p>
          </article>
        </div>
      </section>

      <section class="ai-practice">
        <h2>How AI Is Used in This Project</h2>
        <div class="bio">
          <p>
            This lab is built <em>with</em> AI, and one of its services runs <em>on</em> AI. In both
            cases the rule is the same: humans own the architecture and the boundaries, and AI
            accelerates execution inside them.
          </p>
        </div>

        <div class="practice-list">
          <article class="practice-item">
            <div class="practice-meta">
              <span class="practice-tag">PROCESS</span>
              <h3>Pedagogy-First Collaboration</h3>
              <code class="practice-ref">agents.md</code>
            </div>
            <div class="practice-body">
              <p>
                AI served as a pair programmer and architectural sparring partner across Vue/Nuxt,
                Rust/WebAssembly, Go, Node, Python, and GCP infrastructure — accelerating cross-runtime
                implementation, translating idioms between ecosystems, isolating responsive layout
                bugs, and running security-hardening passes.
              </p>
              <p>
                To keep speed from hollowing out understanding, the repository root defines an explicit
                collaboration contract in <code>AGENTS.md</code>. It configures four specialized AI
                personas — the <em>Design System Guardian</em>, <em>Systems Architect</em>,
                <em>Data Scientist &amp; ML Engineer</em>, and <em>Infrastructure Lead</em> — and
                instructs them to prioritize conceptual explanation, Socratic questions, and partial
                blueprints over raw code dumps. The goal is to build the mental model before the
                physical model, not just accumulate lines of code.
              </p>
            </div>
          </article>

          <article class="practice-item">
            <div class="practice-meta">
              <span class="practice-tag">ENVIRONMENT</span>
              <h3>Agent-Ready Workflows</h3>
              <code class="practice-ref">git worktree</code>
            </div>
            <div class="practice-body">
              <p>
                Getting real leverage from AI depends on the environment around the model. Git
                worktrees are a good example: rather than pointing several agents at one checkout,
                each worktree checks out its own branch into a separate working directory backed by
                the same repository. Every agent gets its own files, HEAD, and git index — so one
                agent can refactor design-system components while another builds an API route
                without overwriting uncommitted edits or tangling unrelated changes into one diff.
              </p>
              <p>
                That separation is what makes parallel agents practical: each task produces an
                isolated branch you can build, test, review, and merge (or discard) independently,
                while your own working directory stays untouched. Paired with reproducible dev
                environments and shared agent skills, it lets agents run concurrently without
                stepping on each other — the same thinking behind my multi-worktree and prototyping
                tools on the <NuxtLink to="/author" class="inline-link">Author page</NuxtLink>.
              </p>
            </div>
          </article>

          <article class="practice-item">
            <div class="practice-meta">
              <span class="practice-tag">RUNTIME</span>
              <h3>Bounded AI Inside the Product</h3>
              <code class="practice-ref">code2audio / narrator.py</code>
            </div>
            <div class="practice-body">
              <p>
                AI also runs inside a service itself — deliberately scoped to the job it does best. In
                <NuxtLink to="/projects/code2audio" class="inline-link">Code2Audio</NuxtLink>,
                deterministic parsing (Docling) and chunking recover a book's structure, and regular
                prose goes straight to regex normalization and Kokoro-82M speech synthesis. Only the
                blocks that need explanation — code, tables, diagrams, and front/back matter — are
                routed to the Gemini API.
              </p>
              <ul class="guardrail-list">
                <li>
                  <strong>Context &amp; prompt contracts:</strong> Each chunk carries surrounding
                  prose (preceding and following paragraphs) and a strict per-type system prompt to
                  write natural spoken prose for the ear — never reading raw syntax line by line.
                </li>
                <li>
                  <strong>Sanitization &amp; caching:</strong> Responses pass through a Markdown and
                  backtick sanitizer, and narrations are cached by content hash so unchanged blocks
                  never trigger repeat LLM calls.
                </li>
                <li>
                  <strong>Cost &amp; failure isolation:</strong> A lightweight CPU control plane
                  handles <code>/health</code> probes and job dispatch so mesh telemetry never wakes
                  a paid L4 GPU, while checkpointing makes long jobs resumable.
                </li>
              </ul>
            </div>
          </article>

          <article class="practice-item">
            <div class="practice-meta">
              <span class="practice-tag">ACCOUNTABILITY</span>
              <h3>Human-Owned Boundaries</h3>
              <code class="practice-ref">contracts · tests · CI</code>
            </div>
            <div class="practice-body">
              <p>
                Service boundaries, runtime contracts, CSS token interfaces across Shadow DOM, and
                cost ceilings are decided up front — not delegated. AI-assisted code still has to earn
                its place through typed interfaces, unit tests, container builds, and architectural
                review. The standard does not change with the author: if we cannot explain the
                trade-off, it does not belong here.
              </p>
            </div>
          </article>
        </div>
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

.ai-pillars {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
  margin-top: var(--space-6);
}

.ai-pillar {
  display: flex;
  flex-direction: column;
  background: var(--bg-secondary);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  border: 1px solid var(--border-color);
  border-top: 2px solid var(--brand-primary-border);
  transition: border-color var(--transition-smooth), background-color var(--transition-smooth);
}

.ai-pillar:hover {
  border-color: var(--brand-primary-border);
  border-top-color: var(--brand-primary);
  background: var(--bg-elevated);
}

.pillar-index {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--brand-secondary);
  margin-bottom: var(--space-2);
}

.ai-pillar h3 {
  margin-bottom: var(--space-2);
  font-size: 1.12rem;
  font-weight: 700;
}

.ai-pillar p {
  margin: 0;
  font-size: 0.94rem;
  line-height: 1.65;
  color: var(--text-muted);
}

.practice-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  margin-top: var(--space-4);
}

.practice-item {
  display: grid;
  grid-template-columns: minmax(0, 230px) minmax(0, 1fr);
  gap: var(--space-3) var(--space-6);
  background: var(--bg-secondary);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  border: 1px solid var(--border-color);
  transition: border-color var(--transition-smooth);
}

.practice-item:hover {
  border-color: var(--brand-primary-border);
}

.practice-tag {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
  background: var(--brand-secondary-soft);
  border: 1px solid var(--brand-secondary-border);
  border-radius: var(--radius-sm);
  padding: 0.15rem 0.5rem;
  margin-bottom: var(--space-3);
}

.practice-meta h3 {
  margin: 0 0 var(--space-2) 0;
  font-size: 1.08rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.35;
}

.practice-ref {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-subtle);
  word-break: break-word;
}

.practice-body p {
  margin: 0 0 var(--space-3) 0;
  font-size: 0.97rem;
  line-height: 1.7;
  color: var(--text-muted);
}

.practice-body p:last-child {
  margin-bottom: 0;
}

.practice-body strong {
  color: var(--text-main);
  font-weight: 600;
}

.practice-body code:not(.practice-ref) {
  font-family: var(--font-mono);
  font-size: 0.85em;
  color: var(--brand-primary);
  background: var(--code-bg);
  border: 1px solid var(--border-subtle);
  border-radius: 4px;
  padding: 0.1rem 0.35rem;
}

.inline-link {
  color: var(--brand-primary);
  text-decoration: underline;
  text-decoration-color: var(--brand-primary-border);
  text-underline-offset: 3px;
}

.inline-link:hover {
  color: var(--brand-primary-hover);
  text-decoration-color: currentColor;
}

.guardrail-list {
  margin: 0;
  padding-left: 1.2rem;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  color: var(--text-muted);
  font-size: 0.95rem;
  line-height: 1.65;
}

.guardrail-list li::marker {
  color: var(--brand-primary);
}

@media (max-width: 960px) {
  .ai-pillars {
    grid-template-columns: 1fr;
    margin-top: var(--space-4);
  }
}

@media (max-width: 780px) {
  .practice-item {
    grid-template-columns: 1fr;
    gap: var(--space-3);
  }

  .practice-tag {
    margin-bottom: var(--space-2);
  }
}

@media (max-width: 640px) {
  .subtitle {
    font-size: 1.05rem;
  }
}
</style>
