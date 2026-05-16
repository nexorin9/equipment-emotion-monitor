// Device types
export interface Device {
  id: string;
  name: string;
  type: 'infusion_pump' | 'monitor' | 'anesthesia_machine';
  location: string;
  emotionIndex: number;
  status: 'normal' | 'attention' | 'warning' | 'urgent';
  lastUpdate: string;
  ewma: number;
  ucl: number;
  lcl: number;
  trend: 'rising' | 'falling' | 'stable';
}

export interface DeviceConfig {
  deviceId: string;
  warningThreshold: number;
  urgentThreshold: number;
  checkInterval: number;
  enabled: boolean;
}

// Alert types
export interface Alert {
  id: string;
  deviceId: string;
  deviceName: string;
  level: 'normal' | 'attention' | 'warning' | 'urgent';
  message: string;
  timestamp: string;
  acknowledged: boolean;
  acknowledgedBy?: string;
  acknowledgedAt?: string;
}

export interface AlertFilter {
  level?: string;
  deviceId?: string;
  since?: number;
}

// API response types
export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

// WebSocket message types
export interface WSMessage {
  type: 'device_update' | 'alert' | 'heartbeat' | 'config_change';
  payload: unknown;
  timestamp: string;
}

export interface DeviceUpdatePayload {
  deviceId: string;
  emotionIndex: number;
  status: string;
  ewma: number;
  trend: string;
}

// Config types
export interface SystemConfig {
  apiUrl: string;
  wsUrl: string;
  refreshInterval: number;
  theme: 'light' | 'dark';
  language: 'zh' | 'en';
}

// CLI specific types
export interface CLIOptions {
  json?: boolean;
  outputFormat?: 'table' | 'json';
}