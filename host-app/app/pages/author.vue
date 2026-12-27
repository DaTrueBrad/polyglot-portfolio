<script setup lang="ts">
import type { AuthorGitHubPayload } from '~~/server/api/github.get'

const LINKEDIN_URL = 'https://www.linkedin.com/in/bradybott'

const { data: github, pending, refresh } = await useFetch<AuthorGitHubPayload>('/api/github', {
  server: true,
  lazy: true,
})

const profile = computed(() => {
  return (
    github.value?.profile ?? {
      login: 'DaTrueBrad',
      name: 'Brady Bott',
      avatarUrl: 'https://avatars.githubusercontent.com/u/86979515?v=4',
      htmlUrl: 'https://github.com/DaTrueBrad',
      publicRepos: 173,
      followers: 23,
      memberSince: '2021',
    }
  )
})

const focusAreas = [
  {
    index: '01 / AGENT TOOLING',
    title: 'Multi-Worktree Agent Workflows',
    description:
      'Building internal tooling that makes sharing agents and skills effortless across parallel git worktrees, and designing reliable dev environments where agents can do real work cleanly.',
  },
  {
    index: '02 / PROTOTYPING',
    title: 'Collaborative Codebase Workspaces',
    description:
      'Creating collaborative workspaces that remove friction so people with strong ideas can prototype directly inside the real codebase instead of getting stuck in static mocks.',
  },
  {
    index: '03 / ENABLEMENT',
    title: 'CS & Sales Internal Tooling',
    description:
      'Shipping purpose-built internal tools that give customer success and sales teams better visibility, faster workflows, and real leverage when partnering with clients.',
  },
]

function formatRelativeDate(iso: string): string {
  if (!iso) return ''
  const diffMs = Date.now() - new Date(iso).getTime()
  const mins = Math.floor(diffMs / 60000)
  if (mins < 60) return `${Math.max(1, mins)}m ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 30) return `${days}d ago`
  const months = Math.floor(days / 30)
  return `${months}mo ago`
}

function openExternal(url: string) {
  if (!/^https?:\/\//i.test(url)) return
  if (import.meta.client) {
    window.open(url, '_blank', 'noopener,noreferrer')
  }
}
</script>

<template>
  <div class="author-page">
    <!-- Header -->
    <header class="author-header">
      <span class="eyebrow">// AUTHOR &amp; MAINTAINER</span>
      <h1>The Engineer Behind the <span class="highlight">Lab.</span></h1>
      <p class="subtitle">
        Engineering Manager at Awardco. Frontend roots, full-stack problem solver, internal tooling builder.
      </p>
    </header>

    <!-- Main Author Dossier Card -->
    <section class="dossier-section" aria-label="Author profile">
      <ClientOnly>
        <base-card variant="glass" padding="lg">
          <div class="dossier-layout">
            <div class="avatar-column">
              <base-avatar
                :src="profile.avatarUrl"
                :name="profile.name"
                size="lg"
              ></base-avatar>
              <base-badge variant="success" size="sm" dot="true" pulse="true">
                Building in Public
              </base-badge>
            </div>

            <div class="bio-column">
              <div class="identity-row">
                <div>
                  <h2>{{ profile.name }}</h2>
                  <p class="role-line">
                    Engineering Manager @ <strong>Awardco</strong>
                    <span class="sep" aria-hidden="true">·</span>
                    <span class="handle">@{{ profile.login }}</span>
                  </p>
                </div>

                <div class="social-actions">
                  <base-button
                    variant="primary"
                    size="sm"
                    @click="openExternal(profile.htmlUrl)"
                  >
                    GitHub ↗
                  </base-button>
                  <base-button
                    variant="outline"
                    size="sm"
                    @click="openExternal(LINKEDIN_URL)"
                  >
                    LinkedIn ↗
                  </base-button>
                </div>
              </div>

              <div class="bio-copy">
                <p>
                  I started my career deep in frontend engineering and gradually expanded into
                  full-stack problem solving—following wherever the real leverage lives. Today I am
                  an <strong>Engineering Manager at Awardco</strong> focused on internal tooling and
                  developer experience.
                </p>
                <p>
                  Most of my day-to-day work centers on making modern software workflows feel
                  effortless: streamlining how teams share AI agents and skills across git worktrees,
                  shaping developer environments for autonomous coding, building collaborative
                  workspaces so people with great ideas can prototype right inside the real codebase,
                  and equipping CS and Sales teams with tools that help them serve clients better.
                </p>
                <p>
                  This lab is where I stay hands-on across ecosystems—exploring Vue Web Components,
                  Go concurrency, Python numerical math, Rust/WebAssembly, and serverless container
                  orchestration from first principles.
                </p>
              </div>
            </div>
          </div>
        </base-card>
      </ClientOnly>
    </section>

    <!-- Focus Areas -->
    <section class="section-block" aria-label="Current focus areas">
      <div class="section-heading">
        <h2>What I Focus On</h2>
      </div>
      <div class="focus-grid">
        <ClientOnly>
          <base-card
            v-for="area in focusAreas"
            :key="area.index"
            variant="outlined"
            padding="md"
          >
            <span slot="header" class="card-index">{{ area.index }}</span>
            <h3 class="focus-title">{{ area.title }}</h3>
            <p class="focus-desc">{{ area.description }}</p>
          </base-card>
        </ClientOnly>
      </div>
    </section>

    <!-- Live GitHub Integration -->
    <section class="section-block" aria-label="Live GitHub activity">
      <div class="section-heading">
        <h2>Live from GitHub</h2>
        <div class="sync-controls">
          <ClientOnly>
            <base-badge
              :variant="github?.source === 'live' ? 'primary' : 'neutral'"
              size="sm"
              dot="true"
            >
              {{ github?.source === 'live' ? 'GitHub API · 15m Cache' : 'Cached Snapshot' }}
            </base-badge>
            <base-button variant="ghost" size="sm" @click="refresh()">
              ↻ Sync
            </base-button>
          </ClientOnly>
        </div>
      </div>

      <!-- Telemetry Stats Row -->
      <div class="stats-row">
        <div class="stat-tile">
          <span class="stat-label">Public Repos</span>
          <strong class="stat-value cyan">{{ profile.publicRepos }}</strong>
        </div>
        <div class="stat-tile">
          <span class="stat-label">GitHub Followers</span>
          <strong class="stat-value">{{ profile.followers }}</strong>
        </div>
        <div class="stat-tile">
          <span class="stat-label">Active Languages</span>
          <strong class="stat-value emerald">{{ github?.languages.length || 5 }}</strong>
        </div>
        <div class="stat-tile">
          <span class="stat-label">On GitHub Since</span>
          <strong class="stat-value orange">{{ profile.memberSince }}</strong>
        </div>
      </div>

      <!-- Language Chips -->
      <div v-if="github?.languages.length" class="languages-bar">
        <span class="sub-eyebrow">// RECENT REPO LANGUAGE MIX</span>
        <div class="chip-list">
          <ClientOnly>
            <base-chip
              v-for="(lang, idx) in github.languages"
              :key="lang.name"
              :label="`${lang.name} (${lang.count})`"
              :active="idx === 0 || undefined"
            ></base-chip>
          </ClientOnly>
        </div>
      </div>

      <!-- Loading Skeletons -->
      <div v-if="pending && !github" class="repos-grid">
        <ClientOnly>
          <base-card v-for="n in 3" :key="n" variant="outlined" padding="md">
            <base-skeleton variant="text" lines="3"></base-skeleton>
          </base-card>
        </ClientOnly>
      </div>

      <!-- Recently Active Repositories -->
      <div v-else-if="github?.repos.length" class="repos-grid">
        <ClientOnly>
          <base-card
            v-for="repo in github.repos"
            :key="repo.name"
            variant="outlined"
            padding="md"
            interactive="true"
            @click="openExternal(repo.url)"
          >
            <div slot="header" class="repo-card-header">
              <span class="repo-name">{{ repo.name }}</span>
              <base-badge v-if="repo.language" variant="neutral" size="sm">
                {{ repo.language }}
              </base-badge>
            </div>
            <p class="repo-desc">{{ repo.description }}</p>
            <div slot="footer" class="repo-footer">
              <span>★ {{ repo.stars }}</span>
              <span>Updated {{ formatRelativeDate(repo.pushedAt) }}</span>
            </div>
          </base-card>
        </ClientOnly>
      </div>

      <!-- Recent Public Activity Feed -->
      <div v-if="github?.activity.length" class="activity-block">
        <span class="sub-eyebrow">// RECENT PUBLIC ACTIVITY</span>
        <ul class="activity-list">
          <li v-for="item in github.activity" :key="item.id" class="activity-item">
            <ClientOnly>
              <base-badge variant="primary" size="sm">{{ item.type }}</base-badge>
            </ClientOnly>
            <span class="activity-repo">{{ item.repo }}</span>
            <span class="activity-summary">{{ item.summary }}</span>
            <span class="activity-time">{{ formatRelativeDate(item.createdAt) }}</span>
          </li>
        </ul>
      </div>
    </section>
  </div>
</template>

<style scoped>
.author-page {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--space-8);
}

.eyebrow,
.sub-eyebrow {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brand-secondary);
}

.eyebrow {
  margin-bottom: var(--space-3);
}

.author-header {
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--border-subtle);
}

.author-header h1 {
  font-size: clamp(2.2rem, 4.8vw, 3.3rem);
  font-weight: 800;
  letter-spacing: -0.035em;
  margin-bottom: var(--space-3);
}

.highlight {
  color: var(--brand-primary);
}

.subtitle {
  font-size: 1.15rem;
  color: var(--text-muted);
  margin: 0;
  max-width: 65ch;
}

/* Dossier Card */
.dossier-layout {
  display: flex;
  gap: var(--space-6);
  align-items: flex-start;
}

.avatar-column {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-3);
  flex-shrink: 0;
}

.bio-column {
  flex: 1;
  min-width: 0;
}

.identity-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-4);
  flex-wrap: wrap;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--border-subtle);
}

.identity-row h2 {
  margin: 0 0 0.25rem 0;
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--text-main);
}

.role-line {
  margin: 0;
  font-size: 0.96rem;
  color: var(--text-muted);
}

.role-line strong {
  color: var(--brand-primary);
  font-weight: 600;
}

.sep {
  margin: 0 0.45rem;
  color: var(--border-strong);
}

.handle {
  font-family: var(--font-mono);
  font-size: 0.88rem;
  color: var(--text-subtle);
}

.social-actions {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.bio-copy {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.bio-copy p {
  margin: 0;
  font-size: 1rem;
  line-height: 1.72;
  color: var(--text-muted);
  max-width: 72ch;
}

.bio-copy strong {
  color: var(--text-main);
  font-weight: 600;
}

/* Section Headers */
.section-block {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.section-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  flex-wrap: wrap;
}

.section-heading h2 {
  margin: 0;
  font-size: 1.45rem;
  font-weight: 700;
  color: var(--brand-primary);
  display: flex;
  align-items: center;
  gap: var(--space-4);
  flex: 1;
}

.section-heading h2::after {
  content: '';
  flex-grow: 1;
  height: 1px;
  background: var(--border-subtle);
}

.sync-controls {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

/* Focus Grid */
.focus-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
}

.focus-grid base-card,
.repos-grid base-card {
  display: block;
  height: 100%;
}

.card-index {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--brand-secondary);
}

.focus-title {
  margin: 0 0 var(--space-2) 0;
  font-size: 1.08rem;
  font-weight: 700;
  color: var(--text-main);
}

.focus-desc {
  margin: 0;
  font-size: 0.92rem;
  line-height: 1.62;
  color: var(--text-muted);
}

/* GitHub Stats */
.stats-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-3);
}

.stat-tile {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: var(--space-3) var(--space-4);
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.stat-label {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-subtle);
}

.stat-value {
  font-family: var(--font-mono);
  font-size: 1.6rem;
  font-weight: 700;
  color: var(--text-main);
}

.stat-value.cyan {
  color: var(--brand-primary);
}

.stat-value.emerald {
  color: var(--status-success);
}

.stat-value.orange {
  color: var(--brand-secondary);
}

/* Languages */
.languages-bar {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

/* Repos Grid */
.repos-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
}

.repo-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  width: 100%;
}

.repo-name {
  font-family: var(--font-mono);
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--brand-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.repo-desc {
  margin: 0;
  font-size: 0.88rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.repo-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-subtle);
}

/* Activity Feed */
.activity-block {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  margin-top: var(--space-2);
}

.activity-list {
  list-style: none;
  margin: 0;
  padding: 0;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.activity-item {
  display: grid;
  grid-template-columns: auto minmax(140px, 210px) 1fr auto;
  align-items: center;
  gap: var(--space-3);
  padding: 0.75rem var(--space-4);
  border-bottom: 1px solid var(--border-subtle);
  font-size: 0.86rem;
}

.activity-item:last-child {
  border-bottom: none;
}

.activity-repo {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--brand-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.activity-summary {
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.activity-time {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-subtle);
  white-space: nowrap;
}

@media (max-width: 960px) {
  .focus-grid,
  .repos-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .stats-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 680px) {
  .dossier-layout {
    flex-direction: column;
    align-items: stretch;
  }

  .avatar-column {
    flex-direction: row;
    justify-content: space-between;
  }

  .focus-grid,
  .repos-grid {
    grid-template-columns: 1fr;
  }

  .activity-item {
    grid-template-columns: auto 1fr;
    gap: 0.4rem 0.75rem;
  }

  .activity-summary,
  .activity-time {
    grid-column: 1 / -1;
  }
}
</style>
