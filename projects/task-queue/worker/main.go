package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/go-redis/redis/v8"
)

var ctx = context.Background()

func main() {
	redisAddr := os.Getenv("REDIS_ADDR")
	if redisAddr == "" {
		redisAddr = "localhost:6379"
	}

	rdb := redis.NewClient(&redis.Options{
		Addr: redisAddr,
	})

	fmt.Printf("[Worker] Connected to Redis at %s\n", redisAddr)

	for {
		// BRPOP is a blocking list pop. It will wait up to 0 (infinity) seconds for a new item in 'jobs'.
		// The result is a slice: [key, value]
		result, err := rdb.BRPop(ctx, 0, "jobs").Result()
		if err != nil {
			log.Printf("[Worker] Error popping job: %v", err)
			time.Sleep(2 * time.Second)
			continue
		}

		jobData := result[1]
		fmt.Printf("[Worker] Received job: %s\n", jobData)

		// Simulate processing
		fmt.Println("[Worker] Processing...")
		time.Sleep(3 * time.Second)
		fmt.Printf("[Worker] Finished job: %s\n", jobData)
	}
}
