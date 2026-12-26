# Stage 1: Build the self-contained Three.js planetary globe ES bundle & copy 2K NASA textures
FROM node:22-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# Stage 2: Minimal Cloud Run microservice running Sculta (pure-Rust WASM B-Rep CAD kernel)
FROM node:22-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production
ENV PORT=8080

COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force

COPY --from=builder --chown=node:node /app/dist ./dist
COPY --chown=node:node server ./server

USER node

EXPOSE 8080

CMD ["node", "server/index.mjs"]
