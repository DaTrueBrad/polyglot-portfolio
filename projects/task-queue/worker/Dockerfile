FROM golang:1.22-alpine AS builder

WORKDIR /app

COPY go.mod ./
COPY main.go ./

RUN go mod tidy && \
    CGO_ENABLED=0 GOOS=linux go build -ldflags="-s -w" -o /out/worker main.go

FROM alpine:3.20

RUN apk --no-cache add ca-certificates \
    && adduser -D -H -u 10001 -s /sbin/nologin appuser

WORKDIR /app
COPY --from=builder --chown=appuser:appuser /out/worker ./worker

USER appuser

ENV CONCURRENCY=3

CMD ["./worker"]
