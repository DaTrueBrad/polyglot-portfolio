import express, { Request, Response, NextFunction } from 'express';
import Redis from 'ioredis';
import crypto from 'crypto';

const app = express();
const port = Number(process.env.PORT || 8080);

const redisHost = process.env.REDIS_HOST || '127.0.0.1';
const redisPort = Number(process.env.REDIS_PORT || 6379);
const redisUrl = process.env.REDIS_URL || `redis://${redisHost}:${redisPort}`;

const redis = new Redis(redisUrl, {
  maxRetriesPerRequest: 3,
  retryStrategy(times) {
    return Math.min(times * 200, 2000);
  },
});

redis.on('connect', () => {
  console.log(`[API] Connected to Redis (${redisUrl})`);
});

redis.on('error', (err) => {
  console.error('[API] Redis error:', err.message);
});

// Redis keys shared between Node Producer & Go Worker Pool
const QUEUE_HIGH = 'taskq:queue:high';
const QUEUE_NORMAL = 'taskq:queue:normal';
const QUEUE_LOW = 'taskq:queue:low';
const ALL_QUEUES = [QUEUE_HIGH, QUEUE_NORMAL, QUEUE_LOW] as const;

const JOB_IDS_KEY = 'taskq:jobs:ids';
const JOB_HASH_PREFIX = 'taskq:job:';
const STATS_KEY = 'taskq:stats';
const WORKERS_KEY = 'taskq:workers';
const WORKER_COUNTS_KEY = 'taskq:worker_counts';

const MAX_JOB_HISTORY = 150;
const MAX_QUEUE_DEPTH = 100;
const MAX_TYPE_LENGTH = 48;
const MAX_PAYLOAD_JSON_BYTES = 8192;
const JOB_TTL_SECONDS = 600; // 10 minutes
const WORKER_HEARTBEAT_TTL_MS = 15000;

const DEFAULT_CORS_ORIGINS = [
  'https://host-app-924816119236.us-central1.run.app',
  'http://localhost:3000',
  'http://127.0.0.1:3000',
];

const ALLOWED_CORS_ORIGINS = new Set(
  (process.env.CORS_ORIGINS || '')
    .split(',')
    .map((o) => o.trim().replace(/\/+$/, ''))
    .filter(Boolean)
);
if (ALLOWED_CORS_ORIGINS.size === 0) {
  for (const origin of DEFAULT_CORS_ORIGINS) {
    ALLOWED_CORS_ORIGINS.add(origin);
  }
}

// Lightweight per-IP sliding-window limiter for mutating routes
const RATE_LIMIT_WINDOW_MS = 60_000;
const RATE_LIMIT_MAX_KEYS = 1024;
const rateBuckets = new Map<string, number[]>();

function extractClientIp(req: Request): string {
  const xff = req.headers['x-forwarded-for'];
  if (typeof xff === 'string' && xff.trim()) {
    const parts = xff.split(',').map((p) => p.trim()).filter(Boolean);
    if (parts.length > 0) return parts[parts.length - 1];
  }
  return req.socket?.remoteAddress || 'unknown';
}

function isRateLimited(bucketKey: string, maxRequests: number): boolean {
  const now = Date.now();
  const cutoff = now - RATE_LIMIT_WINDOW_MS;
  const existing = rateBuckets.get(bucketKey);
  const kept = existing ? existing.filter((ts) => ts > cutoff) : [];
  if (kept.length >= maxRequests) {
    rateBuckets.set(bucketKey, kept);
    return true;
  }
  kept.push(now);
  if (rateBuckets.has(bucketKey)) {
    rateBuckets.delete(bucketKey);
  } else if (rateBuckets.size >= RATE_LIMIT_MAX_KEYS) {
    const oldest = rateBuckets.keys().next().value;
    if (oldest !== undefined) rateBuckets.delete(oldest);
  }
  rateBuckets.set(bucketKey, kept);
  return false;
}

type JobPriority = 'high' | 'normal' | 'low';
type JobStatus = 'queued' | 'processing' | 'completed' | 'failed';

interface JobEnvelope {
  id: string;
  type: string;
  priority: JobPriority;
  payload: unknown;
  delay_ms: number;
  created_at: string;
}

interface WorkerHeartbeat {
  id: string;
  state: 'idle' | 'processing';
  job_id: string;
  job_type: string;
  processed: number;
  last_seen_ms: number;
}

interface SerializedJob {
  id: string;
  type: string;
  priority: JobPriority;
  status: JobStatus;
  payload: unknown;
  delay_ms: number;
  duration_ms: number | null;
  worker_id: string | null;
  result: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

// CORS middleware restricted to configured portfolio origins
app.use((req: Request, res: Response, next: NextFunction) => {
  const origin = typeof req.headers.origin === 'string' ? req.headers.origin.replace(/\/+$/, '') : '';
  if (ALLOWED_CORS_ORIGINS.has('*')) {
    res.setHeader('Access-Control-Allow-Origin', '*');
  } else if (origin && ALLOWED_CORS_ORIGINS.has(origin)) {
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Vary', 'Origin');
  }
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  if (req.method === 'OPTIONS') {
    res.status(204).end();
    return;
  }
  next();
});

app.use(express.json({ limit: '16kb' }));

function generateJobId(): string {
  const ts = Date.now().toString(36).slice(-4);
  const rand = crypto.randomBytes(3).toString('hex');
  return `job-${ts}${rand}`;
}

function normalizePriority(raw: unknown): JobPriority {
  if (typeof raw === 'string') {
    const p = raw.trim().toLowerCase();
    if (p === 'high' || p === 'low' || p === 'normal') {
      return p;
    }
  }
  return 'normal';
}

function queueKeyForPriority(priority: JobPriority): string {
  if (priority === 'high') return QUEUE_HIGH;
  if (priority === 'low') return QUEUE_LOW;
  return QUEUE_NORMAL;
}

function normalizeDelayMs(rawDelay: unknown, rawDelayMs: unknown): number {
  const candidate = rawDelayMs !== undefined ? rawDelayMs : rawDelay;
  if (candidate === undefined || candidate === null || candidate === '') return 0;
  const parsed = Number(candidate);
  if (!Number.isFinite(parsed) || parsed <= 0) return 0;
  return Math.min(Math.round(parsed), 5000);
}

function defaultPayloadForType(type: string, index = 0): Record<string, unknown> {
  switch (type) {
    case 'image_resize': {
      const presets = [
        { asset: 'hero-observatory-4k.png', source: '3840x2160', target: '1280x720', format: 'webp', quality: 86 },
        { asset: 'mesh-topology-raw.tiff', source: '4096x4096', target: '1024x1024', format: 'avif', quality: 82 },
        { asset: 'telemetry-flamegraph.png', source: '2560x1440', target: '1280x720', format: 'webp', quality: 88 },
      ];
      return presets[index % presets.length];
    }
    case 'matrix_compute': {
      const sizes = [88, 96, 112, 128];
      const size = sizes[index % sizes.length];
      return { operation: 'fp64_gemm_trace', size, seed: 100 + index * 17 };
    }
    case 'email_digest': {
      const cohorts = [
        { campaign: 'weekly-engineering-digest', recipients: 240, region: 'us-central1' },
        { campaign: 'incident-postmortem-rollup', recipients: 128, region: 'eu-west1' },
        { campaign: 'release-notes-v2.4', recipients: 512, region: 'global' },
      ];
      return cohorts[index % cohorts.length];
    }
    case 'webhook_retry': {
      const endpoints = [
        { target: 'https://hooks.acme.internal/v2/ledger', event: 'invoice.settled', attempt: 1 },
        { target: 'https://events.partner.io/ingest', event: 'deployment.promoted', attempt: 2 },
        { target: 'https://audit.polyglot.dev/sink', event: 'artifact.verified', attempt: 1 },
      ];
      return endpoints[index % endpoints.length];
    }
    default:
      return { message: `Custom workload (${type})`, seq: index + 1 };
  }
}

function parsePayloadInput(rawPayload: unknown, type: string, index = 0): unknown {
  if (rawPayload === undefined || rawPayload === null || rawPayload === '') {
    return defaultPayloadForType(type, index);
  }
  if (typeof rawPayload === 'string') {
    const trimmed = rawPayload.trim();
    if (!trimmed) {
      return defaultPayloadForType(type, index);
    }
    try {
      return JSON.parse(trimmed);
    } catch {
      return { message: trimmed };
    }
  }
  return rawPayload;
}

async function getQueueDepth(): Promise<number> {
  const pipeline = redis.pipeline();
  for (const q of ALL_QUEUES) {
    pipeline.llen(q);
  }
  const results = await pipeline.exec();
  if (!results) return 0;
  let total = 0;
  for (const [err, count] of results) {
    if (!err && typeof count === 'number') {
      total += count;
    }
  }
  return total;
}

async function getActiveWorkers(): Promise<{ activeCount: number; workers: WorkerHeartbeat[] }> {
  const rawMap = await redis.hgetall(WORKERS_KEY);
  const now = Date.now();
  const workers: WorkerHeartbeat[] = [];

  for (const [id, jsonStr] of Object.entries(rawMap)) {
    try {
      const parsed = JSON.parse(jsonStr) as Partial<WorkerHeartbeat>;
      const lastSeen = Number(parsed.last_seen_ms || 0);
      if (now - lastSeen <= WORKER_HEARTBEAT_TTL_MS) {
        workers.push({
          id: parsed.id || id,
          state: parsed.state === 'processing' ? 'processing' : 'idle',
          job_id: parsed.job_id || '',
          job_type: parsed.job_type || '',
          processed: Number(parsed.processed || 0),
          last_seen_ms: lastSeen,
        });
      }
    } catch {
      // ignore malformed entry
    }
  }

  workers.sort((a, b) => a.id.localeCompare(b.id, undefined, { numeric: true }));
  return { activeCount: workers.length, workers };
}

function deserializeJobHash(hash: Record<string, string>): SerializedJob | null {
  if (!hash || !hash.id) return null;

  let parsedPayload: unknown = hash.payload ?? null;
  if (typeof hash.payload === 'string' && hash.payload.length > 0) {
    try {
      parsedPayload = JSON.parse(hash.payload);
    } catch {
      parsedPayload = hash.payload;
    }
  }

  const durationRaw = hash.duration_ms;
  const durationMs =
    durationRaw !== undefined && durationRaw !== '' && Number.isFinite(Number(durationRaw))
      ? Number(durationRaw)
      : null;

  return {
    id: hash.id,
    type: hash.type || 'unknown',
    priority: normalizePriority(hash.priority),
    status: (hash.status as JobStatus) || 'queued',
    payload: parsedPayload,
    delay_ms: Number(hash.delay_ms || 0),
    duration_ms: durationMs,
    worker_id: hash.worker_id ? hash.worker_id : null,
    result: hash.result ? hash.result : null,
    created_at: hash.created_at || '',
    started_at: hash.started_at ? hash.started_at : null,
    completed_at: hash.completed_at ? hash.completed_at : null,
  };
}

function enqueueJobToPipeline(
  pipeline: ReturnType<Redis['pipeline']>,
  envelope: JobEnvelope
): SerializedJob {
  const hashKey = `${JOB_HASH_PREFIX}${envelope.id}`;
  const queueKey = queueKeyForPriority(envelope.priority);
  const serializedPayload = JSON.stringify(envelope.payload);

  pipeline.hset(hashKey, {
    id: envelope.id,
    type: envelope.type,
    priority: envelope.priority,
    status: 'queued',
    payload: serializedPayload,
    delay_ms: String(envelope.delay_ms),
    duration_ms: '',
    worker_id: '',
    result: '',
    created_at: envelope.created_at,
    started_at: '',
    completed_at: '',
  });
  pipeline.expire(hashKey, JOB_TTL_SECONDS);
  pipeline.lpush(JOB_IDS_KEY, envelope.id);
  pipeline.ltrim(JOB_IDS_KEY, 0, MAX_JOB_HISTORY - 1);
  // LPUSH to head; Go worker BRPOPs from tail for strict FIFO within priority lane
  pipeline.lpush(queueKey, JSON.stringify(envelope));

  return {
    id: envelope.id,
    type: envelope.type,
    priority: envelope.priority,
    status: 'queued',
    payload: envelope.payload,
    delay_ms: envelope.delay_ms,
    duration_ms: null,
    worker_id: null,
    result: null,
    created_at: envelope.created_at,
    started_at: null,
    completed_at: null,
  };
}

app.get('/', (_req: Request, res: Response) => {
  res.json({
    service: 'task-queue-api',
    architecture: 'Node/Express Producer -> Redis Lists/Hashes -> Go Goroutine Worker Pool',
    endpoints: ['GET /health', 'GET /jobs', 'POST /jobs', 'POST /jobs/burst', 'DELETE /jobs'],
  });
});

app.get('/health', async (_req: Request, res: Response) => {
  try {
    const pong = await redis.ping();
    const [queueDepth, workerInfo] = await Promise.all([getQueueDepth(), getActiveWorkers()]);

    res.json({
      status: 'ok',
      redis: pong === 'PONG' ? 'connected' : 'degraded',
      queueDepth,
      activeWorkers: workerInfo.activeCount,
      workers: workerInfo.workers,
      uptimeSeconds: Math.round(process.uptime()),
    });
  } catch (err) {
    console.error('[API] Health check failed:', err);
    res.status(503).json({
      status: 'error',
      redis: 'disconnected',
      queueDepth: 0,
      activeWorkers: 0,
      workers: [],
    });
  }
});

async function cleanupEvictedJobHashes(): Promise<void> {
  const evicted = await redis.lrange(JOB_IDS_KEY, MAX_JOB_HISTORY, -1);
  if (evicted.length === 0) return;
  const pipe = redis.pipeline();
  for (const id of evicted) {
    pipe.del(`${JOB_HASH_PREFIX}${id}`);
  }
  pipe.ltrim(JOB_IDS_KEY, 0, MAX_JOB_HISTORY - 1);
  await pipe.exec();
}

app.post('/jobs', async (req: Request, res: Response) => {
  const ip = extractClientIp(req);
  if (isRateLimited(`enqueue:${ip}`, 30)) {
    res.status(429).json({ error: 'Rate limit exceeded. Please wait before submitting more jobs.' });
    return;
  }

  const rawType = req.body?.type;
  if (typeof rawType !== 'string' || !rawType.trim()) {
    res.status(400).json({
      error: 'Job type is required (e.g. image_resize, matrix_compute, email_digest, webhook_retry)',
    });
    return;
  }

  const type = rawType.trim();
  if (type.length > MAX_TYPE_LENGTH || !/^[a-zA-Z0-9_.:-]+$/.test(type)) {
    res.status(400).json({
      error: `Invalid job type (max ${MAX_TYPE_LENGTH} alphanumeric/underscore/hyphen characters).`,
    });
    return;
  }

  const priority = normalizePriority(req.body?.priority);
  const delayMs = normalizeDelayMs(req.body?.delay, req.body?.delayMs);
  const payload = parsePayloadInput(req.body?.payload, type, 0);
  if (Buffer.byteLength(JSON.stringify(payload), 'utf8') > MAX_PAYLOAD_JSON_BYTES) {
    res.status(413).json({
      error: `Payload exceeds maximum size (${MAX_PAYLOAD_JSON_BYTES} bytes).`,
    });
    return;
  }

  const envelope: JobEnvelope = {
    id: generateJobId(),
    type,
    priority,
    payload,
    delay_ms: delayMs,
    created_at: new Date().toISOString(),
  };

  try {
    const currentDepth = await getQueueDepth();
    if (currentDepth >= MAX_QUEUE_DEPTH) {
      res.status(429).json({
        error: `Queue capacity reached (${MAX_QUEUE_DEPTH} pending jobs). Wait for workers to drain.`,
      });
      return;
    }

    const pipeline = redis.pipeline();
    const job = enqueueJobToPipeline(pipeline, envelope);
    await pipeline.exec();
    await cleanupEvictedJobHashes();

    console.log(`[API] Enqueued job ${envelope.id} (${envelope.type}, priority=${envelope.priority})`);
    res.status(202).json({
      message: 'Job queued',
      jobId: envelope.id,
      job,
    });
  } catch (err) {
    console.error('[API] Failed to enqueue job:', err);
    res.status(500).json({ error: 'Failed to enqueue job' });
  }
});

app.post('/jobs/burst', async (req: Request, res: Response) => {
  const ip = extractClientIp(req);
  if (isRateLimited(`burst:${ip}`, 10)) {
    res.status(429).json({ error: 'Burst rate limit exceeded. Please wait before submitting another burst.' });
    return;
  }

  const requestedCount = Number(req.body?.count ?? 8);
  const count = Number.isFinite(requestedCount)
    ? Math.min(Math.max(Math.round(requestedCount), 5), 12)
    : 8;

  try {
    const currentDepth = await getQueueDepth();
    if (currentDepth + count > MAX_QUEUE_DEPTH) {
      res.status(429).json({
        error: `Queue capacity reached (${currentDepth}/${MAX_QUEUE_DEPTH}). Wait for workers to drain.`,
      });
      return;
    }

    const burstTypes = ['matrix_compute', 'image_resize', 'webhook_retry', 'email_digest'] as const;
    const burstPriorities: JobPriority[] = ['high', 'normal', 'normal', 'low'];

    const pipeline = redis.pipeline();
    const createdJobs: SerializedJob[] = [];
    const baseTime = Date.now();

    for (let i = 0; i < count; i++) {
      const type = burstTypes[i % burstTypes.length];
      const priority = burstPriorities[i % burstPriorities.length];
      const envelope: JobEnvelope = {
        id: generateJobId(),
        type,
        priority,
        payload: defaultPayloadForType(type, i),
        delay_ms: 0,
        created_at: new Date(baseTime + i).toISOString(),
      };
      createdJobs.push(enqueueJobToPipeline(pipeline, envelope));
    }

    await pipeline.exec();
    await cleanupEvictedJobHashes();
    console.log(`[API] Burst enqueued: ${count} jobs`);
    res.status(202).json({
      message: `Burst of ${count} jobs queued`,
      count,
      jobs: createdJobs,
    });
  } catch (err) {
    console.error('[API] Failed to enqueue burst:', err);
    res.status(500).json({ error: 'Failed to enqueue burst jobs' });
  }
});

app.get('/jobs', async (req: Request, res: Response) => {
  const requestedLimit = Number(req.query.limit ?? 50);
  const limit = Number.isFinite(requestedLimit)
    ? Math.min(Math.max(Math.round(requestedLimit), 1), MAX_JOB_HISTORY)
    : 50;

  try {
    const [allJobIds, queueDepth, statsHash, workerInfo] = await Promise.all([
      redis.lrange(JOB_IDS_KEY, 0, MAX_JOB_HISTORY - 1),
      getQueueDepth(),
      redis.hgetall(STATS_KEY),
      getActiveWorkers(),
    ]);

    // Deduplicate IDs just in case while preserving newest-first order
    const seen = new Set<string>();
    const uniqueIds: string[] = [];
    for (const id of allJobIds) {
      if (!seen.has(id)) {
        seen.add(id);
        uniqueIds.push(id);
      }
    }

    let allJobs: SerializedJob[] = [];
    if (uniqueIds.length > 0) {
      const pipeline = redis.pipeline();
      for (const id of uniqueIds) {
        pipeline.hgetall(`${JOB_HASH_PREFIX}${id}`);
      }
      const results = await pipeline.exec();
      if (results) {
        for (const [err, rawHash] of results) {
          if (!err && rawHash && typeof rawHash === 'object') {
            const job = deserializeJobHash(rawHash as Record<string, string>);
            if (job) {
              allJobs.push(job);
            }
          }
        }
      }
    }

    // Tally live states across tracked jobs
    let processingCount = 0;
    let trackedCompleted = 0;
    let trackedFailed = 0;
    let trackedDurationSum = 0;
    let trackedDurationCount = 0;

    for (const j of allJobs) {
      if (j.status === 'processing') {
        processingCount += 1;
      } else if (j.status === 'completed') {
        trackedCompleted += 1;
        if (typeof j.duration_ms === 'number') {
          trackedDurationSum += j.duration_ms;
          trackedDurationCount += 1;
        }
      } else if (j.status === 'failed') {
        trackedFailed += 1;
      }
    }

    const totalCompletedCounter = Number(statsHash.total_completed || 0);
    const totalFailedCounter = Number(statsHash.total_failed || 0);
    const totalDurationCounter = Number(statsHash.total_duration_ms || 0);

    const completed = Math.max(totalCompletedCounter, trackedCompleted);
    const failed = Math.max(totalFailedCounter, trackedFailed);
    const avgDurationMs =
      totalCompletedCounter > 0
        ? Math.round(totalDurationCounter / totalCompletedCounter)
        : trackedDurationCount > 0
          ? Math.round(trackedDurationSum / trackedDurationCount)
          : 0;

    res.json({
      jobs: allJobs.slice(0, limit),
      stats: {
        queued: queueDepth,
        processing: processingCount,
        completed,
        failed,
        avgDurationMs,
        activeWorkers: workerInfo.activeCount,
      },
      workers: workerInfo.workers,
    });
  } catch (err) {
    console.error('[API] Failed to fetch jobs:', err);
    res.status(500).json({ error: 'Failed to fetch jobs' });
  }
});

app.delete('/jobs', async (req: Request, res: Response) => {
  const ip = extractClientIp(req);
  if (isRateLimited(`clear:${ip}`, 5)) {
    res.status(429).json({ error: 'Clear history rate limit exceeded. Please try again shortly.' });
    return;
  }
  try {
    const jobIds = await redis.lrange(JOB_IDS_KEY, 0, -1);
    let deletedCount = 0;
    const activeIds: string[] = [];

    if (jobIds.length > 0) {
      const readPipe = redis.pipeline();
      for (const id of jobIds) {
        readPipe.hget(`${JOB_HASH_PREFIX}${id}`, 'status');
      }
      const statuses = await readPipe.exec();

      const delPipe = redis.pipeline();
      jobIds.forEach((id, idx) => {
        const status = statuses?.[idx]?.[1];
        if (status === 'queued' || status === 'processing') {
          activeIds.push(id);
        } else {
          delPipe.del(`${JOB_HASH_PREFIX}${id}`);
          deletedCount += 1;
        }
      });

      delPipe.del(JOB_IDS_KEY);
      if (activeIds.length > 0) {
        // Restore active IDs preserving their order
        delPipe.rpush(JOB_IDS_KEY, ...activeIds);
      }
      delPipe.del(STATS_KEY);
      delPipe.del(WORKER_COUNTS_KEY);

      // Reset processed counters on live worker heartbeats while keeping workers online
      const rawWorkers = await redis.hgetall(WORKERS_KEY);
      for (const [workerId, jsonStr] of Object.entries(rawWorkers)) {
        try {
          const parsed = JSON.parse(jsonStr) as WorkerHeartbeat;
          parsed.processed = 0;
          delPipe.hset(WORKERS_KEY, workerId, JSON.stringify(parsed));
        } catch {
          // ignore
        }
      }

      await delPipe.exec();
    } else {
      await redis.del(STATS_KEY, WORKER_COUNTS_KEY);
    }

    console.log(`[API] Cleared ${deletedCount} completed/failed jobs`);
    res.json({
      message: 'Cleared completed job history and reset telemetry counters',
      deletedCount,
      remainingActive: activeIds.length,
    });
  } catch (err) {
    console.error('[API] Failed to clear jobs:', err);
    res.status(500).json({ error: 'Failed to clear job history' });
  }
});

app.listen(port, '0.0.0.0', () => {
  console.log(`[API] Task Queue Producer listening on http://0.0.0.0:${port}`);
});
