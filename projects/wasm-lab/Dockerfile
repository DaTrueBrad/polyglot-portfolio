# Stage 1: Compile Rust -> WebAssembly (wasm32-unknown-unknown)
FROM rust:1.85-slim AS builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN rustup target add wasm32-unknown-unknown \
    && curl https://rustwasm.github.io/wasm-pack/installer/init.sh -sSf | sh

WORKDIR /build

COPY Cargo.toml ./
COPY src ./src

RUN cargo test --lib \
    && wasm-pack build --target web --release --out-dir pkg

# Stage 2: Lightweight Nginx runtime serving ES module + .wasm binary
FROM nginx:1.27-alpine

ENV PORT=8080 \
    NGINX_ENVSUBST_FILTER=^PORT$

RUN rm -f /etc/nginx/conf.d/default.conf

COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=builder /build/pkg/ /usr/share/nginx/html/

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
