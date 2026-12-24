/**
 * Nitro Cached GitHub Proxy (/api/github)
 *
 * Fetches public profile, recently active repositories, language mix, and
 * recent public events for DaTrueBrad with a 15-minute server-side cache
 * to stay well under GitHub's unauthenticated rate limits.
 *
 * Optional: set GITHUB_TOKEN in Cloud Run env vars to raise the rate limit
 * from 60 req/hr to 5,000 req/hr.
 */

interface GitHubUserResponse {
  login: string
  name: string | null
  avatar_url: string
  html_url: string
  bio: string | null
  location: string | null
  public_repos: number
  followers: number
  created_at: string
}

interface GitHubRepoResponse {
  id: number
  name: string
  html_url: string
  description: string | null
  language: string | null
  stargazers_count: number
  forks_count: number
  fork: boolean
  pushed_at: string
  topics?: string[]
}

interface GitHubEventResponse {
  id: string
  type: string
  repo: { name: string }
  created_at: string
  payload?: {
    ref?: string
    action?: string
    ref_type?: string
    commits?: Array<{ message: string }>
    pull_request?: { title?: string }
  }
}

export interface AuthorGitHubPayload {
  source: 'live' | 'fallback'
  syncedAt: string
  profile: {
    login: string
    name: string
    avatarUrl: string
    htmlUrl: string
    publicRepos: number
    followers: number
    memberSince: string
  }
  languages: Array<{ name: string; count: number }>
  repos: Array<{
    name: string
    url: string
    description: string
    language: string | null
    stars: number
    pushedAt: string
  }>
  activity: Array<{
    id: string
    type: string
    repo: string
    summary: string
    createdAt: string
  }>
}

const GITHUB_USER = 'DaTrueBrad'

const FALLBACK_PAYLOAD: AuthorGitHubPayload = {
  source: 'fallback',
  syncedAt: new Date().toISOString(),
  profile: {
    login: GITHUB_USER,
    name: 'Brady Bott',
    avatarUrl: 'https://avatars.githubusercontent.com/u/86979515?v=4',
    htmlUrl: `https://github.com/${GITHUB_USER}`,
    publicRepos: 173,
    followers: 23,
    memberSince: '2021',
  },
  languages: [
    { name: 'TypeScript', count: 12 },
    { name: 'Vue', count: 8 },
    { name: 'Python', count: 5 },
    { name: 'Go', count: 3 },
    { name: 'Rust', count: 2 },
  ],
  repos: [
    {
      name: 'polyglot-portfolio',
      url: `https://github.com/${GITHUB_USER}/polyglot-portfolio`,
      description: 'Polyglot engineering laboratory across Vue Web Components, Nuxt, Go, Python, and Rust/Wasm.',
      language: 'TypeScript',
      stars: 0,
      pushedAt: new Date().toISOString(),
    },
  ],
  activity: [],
}

function summarizeEvent(event: GitHubEventResponse): string {
  const shortRepo = event.repo.name.replace(`${GITHUB_USER}/`, '')
  switch (event.type) {
    case 'PushEvent': {
      const branch = event.payload?.ref?.replace('refs/heads/', '') || 'main'
      const firstMsg = event.payload?.commits?.[0]?.message?.split('\n')[0]
      return firstMsg ? `Pushed to ${branch}: ${firstMsg}` : `Pushed commits to ${branch}`
    }
    case 'CreateEvent':
      return `Created ${event.payload?.ref_type || 'branch'} in ${shortRepo}`
    case 'PullRequestEvent': {
      const title = event.payload?.pull_request?.title
      const action = event.payload?.action || 'updated'
      return title ? `${action} PR: ${title}` : `${action} pull request`
    }
    case 'ReleaseEvent':
      return `Published release in ${shortRepo}`
    case 'WatchEvent':
      return `Starred ${event.repo.name}`
    default:
      return `${event.type.replace('Event', '')} on ${shortRepo}`
  }
}

export default defineCachedEventHandler(
  async (): Promise<AuthorGitHubPayload> => {
    const headers: Record<string, string> = {
      Accept: 'application/vnd.github+json',
      'User-Agent': 'polyglot-lab-host-app',
    }
    if (process.env.GITHUB_TOKEN) {
      headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`
    }

    try {
      const [user, reposRaw, eventsRaw] = await Promise.all([
        $fetch<GitHubUserResponse>(`https://api.github.com/users/${GITHUB_USER}`, {
          headers,
          timeout: 6000,
        }),
        $fetch<GitHubRepoResponse[]>(
          `https://api.github.com/users/${GITHUB_USER}/repos?sort=pushed&per_page=30&type=owner`,
          { headers, timeout: 6000 },
        ),
        $fetch<GitHubEventResponse[]>(
          `https://api.github.com/users/${GITHUB_USER}/events/public?per_page=12`,
          { headers, timeout: 6000 },
        ).catch(() => [] as GitHubEventResponse[]),
      ])

      const ownRepos = reposRaw.filter((r) => !r.fork)

      // Tally primary languages across the 30 most recently pushed non-fork repos
      const langCounts = new Map<string, number>()
      for (const repo of ownRepos) {
        if (repo.language) {
          langCounts.set(repo.language, (langCounts.get(repo.language) ?? 0) + 1)
        }
      }

      const languages = Array.from(langCounts.entries())
        .map(([name, count]) => ({ name, count }))
        .sort((a, b) => b.count - a.count)
        .slice(0, 8)

      const repos = ownRepos.slice(0, 6).map((repo) => ({
        name: repo.name,
        url: repo.html_url,
        description: repo.description || 'Experimental engineering repository.',
        language: repo.language,
        stars: repo.stargazers_count,
        pushedAt: repo.pushed_at,
      }))

      const activity = eventsRaw.slice(0, 6).map((ev) => ({
        id: ev.id,
        type: ev.type.replace('Event', ''),
        repo: ev.repo.name,
        summary: summarizeEvent(ev),
        createdAt: ev.created_at,
      }))

      return {
        source: 'live',
        syncedAt: new Date().toISOString(),
        profile: {
          login: user.login,
          name: user.name || 'Brady Bott',
          avatarUrl: user.avatar_url,
          htmlUrl: user.html_url,
          publicRepos: user.public_repos,
          followers: user.followers,
          memberSince: user.created_at ? new Date(user.created_at).getFullYear().toString() : '2021',
        },
        languages,
        repos,
        activity,
      }
    } catch {
      return {
        ...FALLBACK_PAYLOAD,
        syncedAt: new Date().toISOString(),
      }
    }
  },
  {
    maxAge: 60 * 15, // 15-minute server-side cache
    name: 'author-github-profile',
    swr: true,
  },
)
