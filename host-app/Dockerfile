# Build from the repository root so scripts/generate-projects.js can scan
# projects/*/project.json during the Nuxt build:
#   docker build -f host-app/Dockerfile .

# Stage 1: Install dependencies and build Nuxt SSR output
FROM node:22-alpine AS builder

WORKDIR /workspace

# Install host-app dependencies first for layer caching
COPY host-app/package.json host-app/package-lock.json ./host-app/
WORKDIR /workspace/host-app
RUN npm ci

# Copy manifest generator, project metadata, and host-app source
WORKDIR /workspace
COPY scripts/generate-projects.js ./scripts/generate-projects.js
COPY projects ./projects
COPY host-app ./host-app

WORKDIR /workspace/host-app
RUN npm run build

# Stage 2: Minimal Node runtime for Cloud Run (listens on $PORT)
FROM node:22-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production
ENV NITRO_HOST=0.0.0.0
ENV PORT=8080

COPY --from=builder --chown=node:node /workspace/host-app/.output ./.output

USER node

EXPOSE 8080

CMD ["node", ".output/server/index.mjs"]
