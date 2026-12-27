/**
 * Zero-dependency SSR smoke check for host-app.
 *
 * Verifies that the About page renders its core and AI sections in server-rendered HTML,
 * and that every internal link on the page resolves to a non-error route.
 *
 * Usage (against a running `npm run dev` or `npm run preview` server):
 *   npm run test:smoke
 *   BASE_URL=http://localhost:3001 npm run test:smoke
 */

const baseUrl = (process.env.BASE_URL || process.argv[2] || 'http://localhost:3000').replace(/\/+$/, '')

const expectedHeadings = [
  'Philosophy.',
  'Problem over Syntax',
  'Core Principles',
  'AI: Depth Over Keystrokes',
  'Architectural Depth Wins',
  'Clear Ideas Travel Further',
  'Prototype, Test, Refine',
  'How AI Is Used in This Project',
  'Pedagogy-First Collaboration',
  'Agent-Ready Workflows',
  'Bounded AI Inside the Product',
  'Human-Owned Boundaries',
  'The Mediums',
]

function decodeEntities(text) {
  return text
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
}

async function fetchPage(path) {
  let response
  try {
    response = await fetch(`${baseUrl}${path}`, {
      headers: { accept: 'text/html' },
      redirect: 'follow',
    })
  } catch (error) {
    throw new Error(
      `Could not reach ${baseUrl}${path} (${error.cause?.code || error.message}). ` +
        'Start a server first with `npm run dev` (or `npm run build && npm run preview`).',
    )
  }
  const html = await response.text()
  return { status: response.status, html }
}

async function main() {
  const failures = []
  const pass = (msg) => console.log(`  PASS  ${msg}`)
  const fail = (msg) => {
    failures.push(msg)
    console.error(`  FAIL  ${msg}`)
  }

  console.log(`Running host-app smoke checks against ${baseUrl}...`)

  const about = await fetchPage('/about')
  if (about.status === 200) {
    pass('GET /about returns HTTP 200')
  } else {
    fail(`GET /about returned HTTP ${about.status}`)
  }

  const html = decodeEntities(about.html)
  if (!html.includes('data-server-rendered="true"') && !html.includes('class="about-page"')) {
    fail('SSR output is missing the about-page container')
  }

  for (const heading of expectedHeadings) {
    if (html.includes(heading)) {
      pass(`Renders "${heading}"`)
    } else {
      fail(`Missing expected content: "${heading}"`)
    }
  }

  const pillarCards = html.match(/<article[^>]*class="ai-pillar"/g) || []
  const practiceCards = html.match(/<article[^>]*class="practice-item"/g) || []
  if (pillarCards.length === 3) {
    pass('Renders all 3 AI philosophy cards')
  } else {
    fail(`Expected 3 AI philosophy cards, found ${pillarCards.length}`)
  }
  if (practiceCards.length === 4) {
    pass('Renders all 4 AI-in-practice blocks')
  } else {
    fail(`Expected 4 AI-in-practice blocks, found ${practiceCards.length}`)
  }

  // Only crawl navigable <a> links, not <link> stylesheet / Vite module URLs.
  const internalLinks = [
    ...new Set([...about.html.matchAll(/<a\b[^>]*\shref="(\/[^"]*)"/g)].map((match) => match[1])),
  ]
  for (const href of internalLinks) {
    const target = await fetchPage(href)
    const hasErrorPayload = /"statusCode":\s*[45]\d\d/.test(target.html)
    if (target.status === 200 && !hasErrorPayload) {
      pass(`Internal link ${href} resolves (HTTP 200)`)
    } else {
      fail(`Internal link ${href} failed (HTTP ${target.status}, errorPayload=${hasErrorPayload})`)
    }
  }

  if (failures.length > 0) {
    console.error(`\n${failures.length} smoke check(s) failed.`)
    process.exit(1)
  }
  console.log('\nAll smoke checks passed.')
}

main().catch((error) => {
  console.error(`\nSmoke check error: ${error.message}`)
  process.exit(1)
})
