# Stage 1: Build the self-contained Web Components ES bundle
FROM node:22-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# Stage 2: Serve static bundle via unprivileged Nginx (Cloud Run compatible: listens on $PORT)
FROM nginxinc/nginx-unprivileged:1.27-alpine AS runner

ENV PORT=8080 \
    NGINX_ENVSUBST_FILTER=^PORT$

COPY --chown=nginx:nginx nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=builder --chown=nginx:nginx /app/dist /usr/share/nginx/html

EXPOSE 8080
