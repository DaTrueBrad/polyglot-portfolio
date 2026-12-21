import express from 'express';
import Redis from 'ioredis';

const app = express();
const port = 3001;
const redisUrl = process.env.REDIS_URL || 'redis://localhost:6379';
const redis = new Redis(redisUrl);

app.use(express.json());

app.post('/jobs', async (req, res) => {
  const { type, payload } = req.body;

  if (!type || !payload) {
    return res.status(400).json({ error: 'Type and payload are required' });
  }

  const job = {
    id: Math.random().toString(36).substring(7),
    type,
    payload,
    createdAt: new Date().toISOString(),
  };

  try {
    // LPUSH adds the job to the head of the 'jobs' list
    await redis.lpush('jobs', JSON.stringify(job));
    console.log(`[API] Job queued: ${job.id}`);
    res.status(202).json({ message: 'Job queued', jobId: job.id });
  } catch (err) {
    console.error('[API] Failed to queue job:', err);
    res.status(500).json({ error: 'Failed to queue job' });
  }
});

app.listen(port, () => {
  console.log(`[API] Producer listening at http://localhost:${port}`);
});
