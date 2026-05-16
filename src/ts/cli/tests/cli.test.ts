import { listDevices } from '../src/commands/list';
import { showStatus } from '../src/commands/status';
import { apiClient } from '../src/utils/api_client';

// Mock the API client
jest.mock('../src/utils/api_client', () => ({
  apiClient: {
    getDevices: jest.fn(),
    getDevice: jest.fn(),
    getAlerts: jest.fn(),
    getConfig: jest.fn(),
    updateThreshold: jest.fn(),
  },
}));

describe('CLI Commands', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('listDevices', () => {
    it('should list all devices in table format', async () => {
      const mockDevices = [
        {
          id: 'PUMP-001',
          name: '输液泵-01',
          type: 'infusion_pump',
          location: 'ICU-1-床1',
          emotionIndex: 85,
          status: 'normal',
          trend: 'stable',
          ewma: 0.45,
          ucl: 0.7,
          lcl: 0.2,
          lastUpdate: '2026-05-16T10:00:00Z',
        },
        {
          id: 'MON-001',
          name: '监护仪-01',
          type: 'monitor',
          location: 'ICU-1-床2',
          emotionIndex: 45,
          status: 'warning',
          trend: 'falling',
          ewma: 0.62,
          ucl: 0.7,
          lcl: 0.2,
          lastUpdate: '2026-05-16T10:00:00Z',
        },
      ];

      (apiClient.getDevices as jest.Mock).mockResolvedValue(mockDevices);

      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      await listDevices({});
      expect(apiClient.getDevices).toHaveBeenCalled();
      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should filter devices by status', async () => {
      const mockDevices = [
        {
          id: 'PUMP-001',
          name: '输液泵-01',
          type: 'infusion_pump',
          location: 'ICU-1-床1',
          emotionIndex: 85,
          status: 'normal',
          trend: 'stable',
          ewma: 0.45,
          ucl: 0.7,
          lcl: 0.2,
          lastUpdate: '2026-05-16T10:00:00Z',
        },
      ];

      (apiClient.getDevices as jest.Mock).mockResolvedValue(mockDevices);

      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      await listDevices({ status: 'normal' });
      expect(apiClient.getDevices).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should output JSON format when --json flag is set', async () => {
      const mockDevices = [
        {
          id: 'PUMP-001',
          name: '输液泵-01',
          type: 'infusion_pump',
          location: 'ICU-1-床1',
          emotionIndex: 85,
          status: 'normal',
          trend: 'stable',
          ewma: 0.45,
          ucl: 0.7,
          lcl: 0.2,
          lastUpdate: '2026-05-16T10:00:00Z',
        },
      ];

      (apiClient.getDevices as jest.Mock).mockResolvedValue(mockDevices);

      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      const jsonSpy = jest.spyOn(JSON, 'stringify');
      await listDevices({ json: true });
      expect(jsonSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should handle errors gracefully', async () => {
      (apiClient.getDevices as jest.Mock).mockRejectedValue(new Error('API Error'));

      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      const processSpy = jest.spyOn(process, 'exit').mockImplementation();

      await listDevices({});

      expect(consoleSpy).toHaveBeenCalledWith(
        expect.stringContaining('获取设备列表失败'),
        'API Error'
      );
      expect(processSpy).toHaveBeenCalledWith(1);

      consoleSpy.mockRestore();
      processSpy.mockRestore();
    });
  });

  describe('showStatus', () => {
    it('should display device details in table format', async () => {
      const mockDevice = {
        id: 'PUMP-001',
        name: '输液泵-01',
        type: 'infusion_pump',
        location: 'ICU-1-床1',
        emotionIndex: 85,
        status: 'normal',
        trend: 'stable',
        ewma: 0.45,
        ucl: 0.7,
        lcl: 0.2,
        lastUpdate: '2026-05-16T10:00:00Z',
      };

      (apiClient.getDevice as jest.Mock).mockResolvedValue(mockDevice);

      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      await showStatus('PUMP-001', {});
      expect(apiClient.getDevice).toHaveBeenCalledWith('PUMP-001');
      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should output JSON format when --json flag is set', async () => {
      const mockDevice = {
        id: 'PUMP-001',
        name: '输液泵-01',
        type: 'infusion_pump',
        location: 'ICU-1-床1',
        emotionIndex: 85,
        status: 'normal',
        trend: 'stable',
        ewma: 0.45,
        ucl: 0.7,
        lcl: 0.2,
        lastUpdate: '2026-05-16T10:00:00Z',
      };

      (apiClient.getDevice as jest.Mock).mockResolvedValue(mockDevice);

      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      const jsonSpy = jest.spyOn(JSON, 'stringify');
      await showStatus('PUMP-001', { json: true });
      expect(jsonSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });

    it('should handle errors gracefully', async () => {
      (apiClient.getDevice as jest.Mock).mockRejectedValue(new Error('Device not found'));

      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      const processSpy = jest.spyOn(process, 'exit').mockImplementation();

      await showStatus('INVALID-ID', {});

      expect(consoleSpy).toHaveBeenCalledWith(
        expect.stringContaining('获取设备状态失败'),
        'Device not found'
      );
      expect(processSpy).toHaveBeenCalledWith(1);

      consoleSpy.mockRestore();
      processSpy.mockRestore();
    });
  });
});