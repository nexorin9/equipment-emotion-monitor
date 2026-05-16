import { Router, Request, Response } from 'express';

const router = Router();

// Mock device data for demonstration
const mockDevices = [
  { id: 'INF001', name: '输液泵-01', type: 'infusion_pump', emotionIndex: 85, status: 'normal' },
  { id: 'MON001', name: '监护仪-01', type: 'monitor', emotionIndex: 72, status: 'attention' },
  { id: 'ANE001', name: '麻醉机-01', type: 'anesthesia_machine', emotionIndex: 93, status: 'normal' },
  { id: 'INF002', name: '输液泵-02', type: 'infusion_pump', emotionIndex: 45, status: 'warning' },
  { id: 'MON002', name: '监护仪-02', type: 'monitor', emotionIndex: 88, status: 'normal' }
];

// Get all devices
router.get('/', (req: Request, res: Response) => {
  res.json({ devices: mockDevices });
});

// Get device by ID
router.get('/:id', (req: Request, res: Response) => {
  const device = mockDevices.find(d => d.id === req.params.id);
  if (device) {
    res.json(device);
  } else {
    res.status(404).json({ error: 'Device not found' });
  }
});

// Get device status
router.get('/:id/status', (req: Request, res: Response) => {
  const device = mockDevices.find(d => d.id === req.params.id);
  if (device) {
    res.json({
      id: device.id,
      name: device.name,
      emotionIndex: device.emotionIndex,
      status: device.status,
      lastUpdate: new Date().toISOString()
    });
  } else {
    res.status(404).json({ error: 'Device not found' });
  }
});

// Get device emotion history
router.get('/:id/emotion-history', (req: Request, res: Response) => {
  const device = mockDevices.find(d => d.id === req.params.id);
  if (device) {
    // Generate mock history data
    const history = [];
    for (let i = 24; i >= 0; i--) {
      history.push({
        timestamp: new Date(Date.now() - i * 3600000).toISOString(),
        emotionIndex: Math.max(20, Math.min(100, device.emotionIndex + Math.random() * 20 - 10))
      });
    }
    res.json({ history });
  } else {
    res.status(404).json({ error: 'Device not found' });
  }
});

export { router as deviceRoutes };