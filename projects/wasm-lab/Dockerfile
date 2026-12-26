# Stage 1: Compile Rust -> WebAssembly (wasm32-unknown-unknown)
FROM rust:1.85-slim AS builder

RUN rustup target add wasm32-unknown-unknown \
    && cargo install --locked wasm-pack --version 0.13.1

WORKDIR /build

COPY Cargo.toml Cargo.lock ./
COPY src ./src

RUN cargo test --lib --locked \
    && wasm-pack build --target web --release --out-dir pkg -- --locked

# Stage 2: Lightweight unprivileged Nginx runtime serving ES module + .wasm binary
FROM nginxinc/nginx-unprivileged:1.27-alpine

ENV PORT=8080 \
    NGINX_ENVSUBST_FILTER=^PORT$

COPY --chown=nginx:nginx nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=builder --chown=nginx:nginx /build/pkg/ /usr/share/nginx/html/

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
