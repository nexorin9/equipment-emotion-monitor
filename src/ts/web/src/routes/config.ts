import { Router, Request, Response } from 'express';

const router = Router();

// Mock configuration
let config = {
  ewma: {
    lambda: 0.3,
    controlLimitSigma: 3
  },
  precursor: {
    warningThreshold: 0.7,
    urgentThreshold: 0.9
  },
  alert: {
    escalationTimeoutMinutes: 30
  }
};

// Get configuration
router.get('/', (req: Request, res: Response) => {
  res.json(config);
});

// Update configuration
router.put('/', (req: Request, res: Response) => {
  const newConfig = req.body;
  config = { ...config, ...newConfig };
  res.json({ success: true, config });
});

// Get specific config section
router.get('/:section', (req: Request, res: Response) => {
  const section = req.params.section as keyof typeof config;
  if (config[section]) {
    res.json(config[section]);
  } else {
    res.status(404).json({ error: 'Config section not found' });
  }
});

// Update specific config section
router.put('/:section', (req: Request, res: Response) => {
  const section = req.params.section as keyof typeof config;
  if (config[section]) {
    config[section] = { ...config[section], ...req.body };
    res.json({ success: true, [section]: config[section] });
  } else {
    res.status(404).json({ error: 'Config section not found' });
  }
});

export { router as configRoutes };