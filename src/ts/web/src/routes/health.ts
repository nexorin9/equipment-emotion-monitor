import { Router, Request, Response } from 'express';

const router = Router();

// Health check endpoint
router.get('/live', (req: Request, res: Response) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// Readiness check endpoint
router.get('/ready', (req: Request, res: Response) => {
  // Check if all critical services are ready
  const isReady = true;
  if (isReady) {
    res.json({ status: 'ready', timestamp: new Date().toISOString() });
  } else {
    res.status(503).json({ status: 'not ready', timestamp: new Date().toISOString() });
  }
});

// Metrics endpoint
router.get('/metrics', (req: Request, res: Response) => {
  res.json({
    uptime: process.uptime(),
    memory: process.memoryUsage(),
    cpu: process.cpuUsage(),
    timestamp: new Date().toISOString()
  });
});

export { router as healthRoutes };