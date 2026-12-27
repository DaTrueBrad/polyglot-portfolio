# Nuxt Minimal Starter

Look at the [Nuxt documentation](https://nuxt.com/docs/getting-started/introduction) to learn more.

## Setup

Make sure to install dependencies:

```bash
# npm
npm install

# pnpm
pnpm install

# yarn
yarn install

# bun
bun install
```

## Development Server

Start the development server on `http://localhost:3000`:

```bash
# npm
npm run dev

# pnpm
pnpm dev

# yarn
yarn dev

# bun
bun run dev
```

## Production

Build the application for production:

```bash
# npm
npm run build

# pnpm
pnpm build

# yarn
yarn build

# bun
bun run build
```

Locally preview production build:

```bash
# npm
npm run preview

# pnpm
pnpm preview

# yarn
yarn preview

# bun
bun run preview
```

Check out the [deployment documentation](https://nuxt.com/docs/getting-started/deployment) for more information.

## Smoke Check

`host-app` does not bundle a browser test runner. For a zero-dependency content and link smoke test against a running server (`npm run dev` or `npm run preview`), run:

```bash
npm run test:smoke
# or point at another origin:
BASE_URL=http://localhost:3001 npm run test:smoke
```

It verifies the rendered SSR HTML of `/about` contains its expected sections and that every internal link on the page resolves with HTTP 200.
