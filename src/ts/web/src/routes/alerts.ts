import { Router, Request, Response } from 'express';

const router = Router();

// Mock alerts data
const mockAlerts = [
  {
    id: 'ALT001',
    deviceId: 'INF002',
    deviceName: '输液泵-02',
    level: 'warning',
    message: '设备心情指数持续下降，疑似前驱异常',
    timestamp: new Date(Date.now() - 3600000).toISOString(),
    acknowledged: false
  },
  {
    id: 'ALT002',
    deviceId: 'MON001',
    deviceName: '监护仪-01',
    level: 'attention',
    message: 'EWMA值接近控制上限，建议关注',
    timestamp: new Date(Date.now() - 7200000).toISOString(),
    acknowledged: true
  }
];

// Get all alerts
router.get('/', (req: Request, res: Response) => {
  const { level, deviceId, acknowledged } = req.query;
  let filtered = [...mockAlerts];

  if (level) {
    filtered = filtered.filter(a => a.level === level);
  }
  if (deviceId) {
    filtered = filtered.filter(a => a.deviceId === deviceId);
  }
  if (acknowledged !== undefined) {
    filtered = filtered.filter(a => a.acknowledged === (acknowledged === 'true'));
  }

  res.json({ alerts: filtered });
});

// Get alert by ID
router.get('/:id', (req: Request, res: Response) => {
  const alert = mockAlerts.find(a => a.id === req.params.id);
  if (alert) {
    res.json(alert);
  } else {
    res.status(404).json({ error: 'Alert not found' });
  }
});

// Acknowledge alert
router.post('/:id/acknowledge', (req: Request, res: Response) => {
  const alert = mockAlerts.find(a => a.id === req.params.id);
  if (alert) {
    alert.acknowledged = true;
    res.json({ success: true, alert });
  } else {
    res.status(404).json({ error: 'Alert not found' });
  }
});

// Get alert statistics
router.get('/stats/summary', (req: Request, res: Response) => {
  res.json({
    total: mockAlerts.length,
    byLevel: {
      normal: 0,
      attention: 1,
      warning: 1,
      urgent: 0
    },
    unacknowledged: mockAlerts.filter(a => !a.acknowledged).length
  });
});

export { router as alertRoutes };