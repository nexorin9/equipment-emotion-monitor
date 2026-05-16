import axios from 'axios';
import { Device, ApiResponse } from '../types';

const API_BASE_URL = process.env.EMM_API_URL || 'http://localhost:8080/api';

export class APIClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  async getDevices(): Promise<Device[]> {
    const response = await axios.get<ApiResponse<Device[]>>(`${this.baseUrl}/devices`);
    if (response.data.success && response.data.data) {
      return response.data.data;
    }
    throw new Error(response.data.error || 'Failed to fetch devices');
  }

  async getDevice(deviceId: string): Promise<Device> {
    const response = await axios.get<ApiResponse<Device>>(`${this.baseUrl}/devices/${deviceId}`);
    if (response.data.success && response.data.data) {
      return response.data.data;
    }
    throw new Error(response.data.error || `Failed to fetch device ${deviceId}`);
  }

  async getAlerts(params?: Record<string, string>): Promise<unknown[]> {
    const response = await axios.get<ApiResponse<unknown[]>>(`${this.baseUrl}/alerts`, { params });
    if (response.data.success && response.data.data) {
      return response.data.data;
    }
    throw new Error(response.data.error || 'Failed to fetch alerts');
  }

  async getConfig(): Promise<unknown> {
    const response = await axios.get<ApiResponse<unknown>>(`${this.baseUrl}/config`);
    if (response.data.success && response.data.data) {
      return response.data.data;
    }
    throw new Error(response.data.error || 'Failed to fetch config');
  }

  async updateThreshold(deviceId: string, threshold: Record<string, number | undefined>): Promise<void> {
    const cleanThreshold: Record<string, number> = {};
    if (threshold.warningThreshold !== undefined) {
      cleanThreshold.warningThreshold = threshold.warningThreshold;
    }
    if (threshold.urgentThreshold !== undefined) {
      cleanThreshold.urgentThreshold = threshold.urgentThreshold;
    }
    const response = await axios.put<ApiResponse<null>>(`${this.baseUrl}/config/threshold/${deviceId}`, cleanThreshold);
    if (!response.data.success) {
      throw new Error(response.data.error || 'Failed to update threshold');
    }
  }
}

export const apiClient = new APIClient();