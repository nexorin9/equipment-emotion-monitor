import { Server, Socket } from 'socket.io';

interface DeviceUpdate {
  id: string;
  name: string;
  type: string;
  emotionIndex: number;
  status: 'normal' | 'attention' | 'warning' | 'urgent';
  timestamp: string;
}

interface AlertUpdate {
  id: string;
  deviceId: string;
  deviceName: string;
  level: 'normal' | 'attention' | 'warning' | 'urgent';
  message: string;
  timestamp: string;
}

export function setupSocketHandlers(io: Server): void {
  io.on('connection', (socket: Socket) => {
    console.log(`Client connected: ${socket.id}`);

    // Subscribe to device updates
    socket.on('subscribe:devices', () => {
      socket.join('devices');
      console.log(`${socket.id} joined devices room`);
    });

    // Subscribe to alerts
    socket.on('subscribe:alerts', () => {
      socket.join('alerts');
      console.log(`${socket.id} joined alerts room`);
    });

    // Subscribe to specific device
    socket.on('subscribe:device', (deviceId: string) => {
      socket.join(`device:${deviceId}`);
      console.log(`${socket.id} subscribed to device: ${deviceId}`);
    });

    // Handle disconnection
    socket.on('disconnect', () => {
      console.log(`Client disconnected: ${socket.id}`);
    });
  });

  // Simulate real-time updates (in production, this would be triggered by the Python engine)
  setInterval(() => {
    const mockDeviceUpdate: DeviceUpdate = {
      id: 'INF001',
      name: '输液泵-01',
      type: 'infusion_pump',
      emotionIndex: Math.floor(Math.random() * 40 + 60),
      status: 'normal',
      timestamp: new Date().toISOString()
    };
    io.to('devices').emit('device:update', mockDeviceUpdate);
  }, 5000);

  setInterval(() => {
    const mockAlert: AlertUpdate = {
      id: `ALT${Date.now()}`,
      deviceId: 'INF002',
      deviceName: '输液泵-02',
      level: 'warning',
      message: '前驱特征检测：设备情绪指数异常波动',
      timestamp: new Date().toISOString()
    };
    io.to('alerts').emit('alert:new', mockAlert);
  }, 15000);
}