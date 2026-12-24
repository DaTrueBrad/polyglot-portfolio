package main

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"math"
	"math/rand"
	"os"
	"os/signal"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/go-redis/redis/v8"
)

const (
	queueHigh        = "taskq:queue:high"
	queueNormal      = "taskq:queue:normal"
	queueLow         = "taskq:queue:low"
	jobHashPrefix    = "taskq:job:"
	statsKey         = "taskq:stats"
	workersKey       = "taskq:workers"
	workerCountsKey  = "taskq:worker_counts"
	brpopTimeout     = 3 * time.Second
)

type JobEnvelope struct {
	ID        string          `json:"id"`
	Type      string          `json:"type"`
	Priority  string          `json:"priority"`
	Payload   json.RawMessage `json:"payload"`
	DelayMs   int             `json:"delay_ms"`
	CreatedAt string          `json:"created_at"`
}

type WorkerHeartbeat struct {
	ID         string `json:"id"`
	State      string `json:"state"`
	JobID      string `json:"job_id"`
	JobType    string `json:"job_type"`
	Processed  int64  `json:"processed"`
	LastSeenMs int64  `json:"last_seen_ms"`
}

func resolveRedisAddr() string {
	if addr := strings.TrimSpace(os.Getenv("REDIS_ADDR")); addr != "" {
		return addr
	}
	host := strings.TrimSpace(os.Getenv("REDIS_HOST"))
	if host == "" {
		host = "127.0.0.1"
	}
	port := strings.TrimSpace(os.Getenv("REDIS_PORT"))
	if port == "" {
		port = "6379"
	}
	return fmt.Sprintf("%s:%s", host, port)
}

func resolveConcurrency() int {
	raw := strings.TrimSpace(os.Getenv("CONCURRENCY"))
	if raw == "" {
		return 3
	}
	n, err := strconv.Atoi(raw)
	if err != nil || n < 1 {
		return 3
	}
	if n > 16 {
		return 16
	}
	return n
}

func publishHeartbeat(ctx context.Context, rdb *redis.Client, workerID, state, jobID, jobType string) {
	processed, err := rdb.HGet(ctx, workerCountsKey, workerID).Int64()
	if err != nil {
		processed = 0
	}

	hb := WorkerHeartbeat{
		ID:         workerID,
		State:      state,
		JobID:      jobID,
		JobType:    jobType,
		Processed:  processed,
		LastSeenMs: time.Now().UnixMilli(),
	}

	data, err := json.Marshal(hb)
	if err != nil {
		return
	}
	_ = rdb.HSet(ctx, workersKey, workerID, string(data)).Err()
}

func sleepWithContext(ctx context.Context, d time.Duration) error {
	if d <= 0 {
		return nil
	}
	timer := time.NewTimer(d)
	defer timer.Stop()
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-timer.C:
		return nil
	}
}

func executeJobWork(ctx context.Context, workerIndex int, job JobEnvelope) (string, error) {
	// Parse optional payload map for domain parameters and failure simulation
	var payloadMap map[string]interface{}
	if len(job.Payload) > 0 {
		_ = json.Unmarshal(job.Payload, &payloadMap)
	}

	if payloadMap != nil {
		if failFlag, ok := payloadMap["simulateFail"].(bool); ok && failFlag {
			_ = sleepWithContext(ctx, 500*time.Millisecond)
			return "", errors.New("simulated downstream timeout (retry budget exhausted)")
		}
		if failFlag, ok := payloadMap["simulate_fail"].(bool); ok && failFlag {
			_ = sleepWithContext(ctx, 500*time.Millisecond)
			return "", errors.New("simulated downstream timeout (retry budget exhausted)")
		}
	}

	rng := rand.New(rand.NewSource(time.Now().UnixNano() + int64(workerIndex*7919)))
	extraDelay := time.Duration(job.DelayMs) * time.Millisecond

	switch job.Type {
	case "matrix_compute":
		size := 96
		seed := int64(42)
		if payloadMap != nil {
			if rawSize, ok := payloadMap["size"].(float64); ok && rawSize >= 32 && rawSize <= 160 {
				size = int(rawSize)
			}
			if rawSeed, ok := payloadMap["seed"].(float64); ok {
				seed = int64(rawSeed)
			}
		}

		matRng := rand.New(rand.NewSource(seed))
		a := make([]float64, size*size)
		b := make([]float64, size*size)
		c := make([]float64, size*size)

		for i := range a {
			a[i] = matRng.Float64()*2.0 - 1.0
			b[i] = matRng.Float64()*2.0 - 1.0
		}

		// Real O(N^3) dense FP64 matrix multiplication in Go
		for i := 0; i < size; i++ {
			rowOffset := i * size
			for k := 0; k < size; k++ {
				aik := a[rowOffset+k]
				kOffset := k * size
				for j := 0; j < size; j++ {
					c[rowOffset+j] += aik * b[kOffset+j]
				}
			}
		}

		trace := 0.0
		normSq := 0.0
		for i := 0; i < size; i++ {
			trace += c[i*size+i]
		}
		for _, v := range c {
			normSq += v * v
		}
		frobNorm := math.Sqrt(normSq)
		flopsM := float64(2*size*size*size) / 1e6

		targetPace := time.Duration(650+rng.Intn(450))*time.Millisecond + extraDelay
		if err := sleepWithContext(ctx, targetPace); err != nil {
			return "", err
		}

		return fmt.Sprintf("%d×%d FP64 GEMM · trace=%.3f · ||C||_F=%.2f · %.2fM FLOPs", size, size, trace, frobNorm, flopsM), nil

	case "image_resize":
		asset := "hero-observatory-4k.png"
		source := "3840x2160"
		target := "1280x720"
		format := "webp"
		if payloadMap != nil {
			if v, ok := payloadMap["asset"].(string); ok && v != "" {
				asset = v
			}
			if v, ok := payloadMap["source"].(string); ok && v != "" {
				source = v
			}
			if v, ok := payloadMap["target"].(string); ok && v != "" {
				target = v
			}
			if v, ok := payloadMap["format"].(string); ok && v != "" {
				format = v
			}
		}

		// Multi-round SHA-256 buffer digest computation
		buf := []byte(job.ID + "|" + string(job.Payload))
		sum := sha256.Sum256(buf)
		for round := 0; round < 2048; round++ {
			sum = sha256.Sum256(sum[:])
		}
		digest := hex.EncodeToString(sum[:])
		reduction := 78.0 + float64(int(sum[0])%14) + float64(int(sum[1])%10)/10.0

		targetPace := time.Duration(720+rng.Intn(480))*time.Millisecond + extraDelay
		if err := sleepWithContext(ctx, targetPace); err != nil {
			return "", err
		}

		return fmt.Sprintf("Transcoded %s (%s → %s %s) · -%.1f%% bytes · sha256:%s",
			asset, source, target, strings.ToUpper(format), reduction, digest[:10]), nil

	case "email_digest":
		campaign := "weekly-engineering-digest"
		recipients := 240
		region := "us-central1"
		if payloadMap != nil {
			if v, ok := payloadMap["campaign"].(string); ok && v != "" {
				campaign = v
			}
			if v, ok := payloadMap["recipients"].(float64); ok && v > 0 {
				recipients = int(v)
			}
			if v, ok := payloadMap["region"].(string); ok && v != "" {
				region = v
			}
		}

		targetPace := time.Duration(600+rng.Intn(420))*time.Millisecond + extraDelay
		if err := sleepWithContext(ctx, targetPace); err != nil {
			return "", err
		}

		return fmt.Sprintf("Dispatched %d emails [%s · %s] · 100%% SMTP 250 OK",
			recipients, campaign, region), nil

	case "webhook_retry":
		target := "https://hooks.acme.internal/v2/ledger"
		eventName := "invoice.settled"
		attempt := 1
		if payloadMap != nil {
			if v, ok := payloadMap["target"].(string); ok && v != "" {
				target = v
			}
			if v, ok := payloadMap["event"].(string); ok && v != "" {
				eventName = v
			}
			if v, ok := payloadMap["attempt"].(float64); ok && v >= 1 {
				attempt = int(v)
			}
		}

		mac := hmac.New(sha256.New, []byte("polyglot-cloudrun-webhook-secret"))
		mac.Write(job.Payload)
		mac.Write([]byte(job.ID))
		sig := hex.EncodeToString(mac.Sum(nil))

		targetPace := time.Duration(550+rng.Intn(430))*time.Millisecond + extraDelay
		if err := sleepWithContext(ctx, targetPace); err != nil {
			return "", err
		}

		return fmt.Sprintf("HTTP 200 ACK ← %s (%s · attempt #%d · hmac:%s)",
			target, eventName, attempt, sig[:10]), nil

	default:
		sum := sha256.Sum256([]byte(job.ID + string(job.Payload)))
		digest := hex.EncodeToString(sum[:])
		targetPace := time.Duration(600+rng.Intn(400))*time.Millisecond + extraDelay
		if err := sleepWithContext(ctx, targetPace); err != nil {
			return "", err
		}
		return fmt.Sprintf("Processed %s payload (%d bytes · checksum:%s)",
			job.Type, len(job.Payload), digest[:10]), nil
	}
}

func runWorker(ctx context.Context, wg *sync.WaitGroup, rdb *redis.Client, workerIndex int) {
	defer wg.Done()
	workerID := fmt.Sprintf("worker-%d", workerIndex)
	bgCtx := context.Background()

	log.Printf("[%s] Goroutine started and polling Redis queues", workerID)
	publishHeartbeat(bgCtx, rdb, workerID, "idle", "", "")

	for {
		if ctx.Err() != nil {
			log.Printf("[%s] Context cancelled, shutting down gracefully", workerID)
			_ = rdb.HDel(bgCtx, workersKey, workerID).Err()
			return
		}

		// Priority-ordered blocking pop across high -> normal -> low queues
		result, err := rdb.BRPop(ctx, brpopTimeout, queueHigh, queueNormal, queueLow).Result()
		if err != nil {
			if errors.Is(err, redis.Nil) {
				publishHeartbeat(bgCtx, rdb, workerID, "idle", "", "")
				continue
			}
			if ctx.Err() != nil {
				log.Printf("[%s] Shutting down during BRPOP", workerID)
				_ = rdb.HDel(bgCtx, workersKey, workerID).Err()
				return
			}
			log.Printf("[%s] BRPOP error: %v (retrying in 2s)", workerID, err)
			_ = sleepWithContext(ctx, 2*time.Second)
			continue
		}

		if len(result) < 2 {
			continue
		}

		rawEnvelope := result[1]
		var job JobEnvelope
		if err := json.Unmarshal([]byte(rawEnvelope), &job); err != nil || job.ID == "" {
			log.Printf("[%s] Discarding malformed job payload: %v", workerID, err)
			continue
		}

		jobKey := jobHashPrefix + job.ID
		startTime := time.Now()
		startedAtISO := startTime.UTC().Format(time.RFC3339Nano)

		// Transition queued -> processing
		_ = rdb.HSet(bgCtx, jobKey,
			"status", "processing",
			"worker_id", workerID,
			"started_at", startedAtISO,
		).Err()
		publishHeartbeat(bgCtx, rdb, workerID, "processing", job.ID, job.Type)
		log.Printf("[%s] Claimed %s (%s, priority=%s)", workerID, job.ID, job.Type, job.Priority)

		// Execute domain workload (use bgCtx if already claimed so in-flight job completes on SIGTERM)
		workCtx, cancelWork := context.WithTimeout(bgCtx, 30*time.Second)
		output, workErr := executeJobWork(workCtx, workerIndex, job)
		cancelWork()

		durationMs := time.Since(startTime).Milliseconds()
		if durationMs < 1 {
			durationMs = 1
		}
		completedAtISO := time.Now().UTC().Format(time.RFC3339Nano)

		pipe := rdb.Pipeline()
		if workErr != nil {
			pipe.HSet(bgCtx, jobKey,
				"status", "failed",
				"worker_id", workerID,
				"duration_ms", strconv.FormatInt(durationMs, 10),
				"result", workErr.Error(),
				"completed_at", completedAtISO,
			)
			pipe.HIncrBy(bgCtx, statsKey, "total_failed", 1)
			log.Printf("[%s] Failed %s in %dms: %v", workerID, job.ID, durationMs, workErr)
		} else {
			pipe.HSet(bgCtx, jobKey,
				"status", "completed",
				"worker_id", workerID,
				"duration_ms", strconv.FormatInt(durationMs, 10),
				"result", output,
				"completed_at", completedAtISO,
			)
			pipe.HIncrBy(bgCtx, statsKey, "total_completed", 1)
			pipe.HIncrBy(bgCtx, statsKey, "total_duration_ms", durationMs)
			pipe.HIncrBy(bgCtx, workerCountsKey, workerID, 1)
			log.Printf("[%s] Completed %s in %dms -> %s", workerID, job.ID, durationMs, output)
		}
		_, _ = pipe.Exec(bgCtx)

		publishHeartbeat(bgCtx, rdb, workerID, "idle", "", "")
	}
}

func main() {
	redisAddr := resolveRedisAddr()
	concurrency := resolveConcurrency()

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	rdb := redis.NewClient(&redis.Options{
		Addr:         redisAddr,
		PoolSize:     concurrency + 4,
		MinIdleConns: concurrency,
	})
	defer func() {
		_ = rdb.Close()
	}()

	// Wait for Redis sidecar readiness with exponential backoff
	for attempt := 1; ; attempt++ {
		if err := rdb.Ping(ctx).Err(); err == nil {
			log.Printf("[WorkerPool] Connected to Redis at %s (CONCURRENCY=%d)", redisAddr, concurrency)
			break
		} else {
			if ctx.Err() != nil {
				log.Printf("[WorkerPool] Shutdown before Redis connection established")
				return
			}
			backoff := time.Duration(minInt(attempt*300, 2000)) * time.Millisecond
			log.Printf("[WorkerPool] Waiting for Redis at %s (%v)...", redisAddr, err)
			_ = sleepWithContext(ctx, backoff)
		}
	}

	var wg sync.WaitGroup
	for i := 1; i <= concurrency; i++ {
		wg.Add(1)
		go runWorker(ctx, &wg, rdb, i)
	}

	<-ctx.Done()
	log.Printf("[WorkerPool] Termination signal received; draining %d worker goroutines...", concurrency)
	wg.Wait()
	log.Printf("[WorkerPool] Clean shutdown complete")
}

func minInt(a, b int) int {
	if a < b {
		return a
	}
	return b
}
