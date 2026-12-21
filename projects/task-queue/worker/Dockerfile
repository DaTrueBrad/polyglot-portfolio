FROM golang:1.21-alpine

WORKDIR /app

COPY go.mod ./
# Since we can't run go mod download here easily, we rely on the build process
RUN go mod download || true

COPY . .
RUN go build -o worker main.go

CMD ["./worker"]
