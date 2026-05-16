import * as fs from 'fs';
import * as path from 'path';
import { APIClient } from './api_client';

export interface ThresholdConfig {
  deviceId: string;
  warningThreshold?: number;
  urgentThreshold?: number;
}

export interface SystemConfig {
  ewmaParams?: {
    lambda: number;
    controlLimitSigma: number;
  };
  thresholds?: Record<string, { warning: number; urgent: number }>;
  [key: string]: unknown;
}

export class ConfigManager {
  private apiClient: APIClient;
  private localConfigPath: string;

  constructor(apiClient: APIClient = new APIClient()) {
    this.apiClient = apiClient;
    this.localConfigPath = path.join(process.cwd(), 'config', 'local_config.yaml');
  }

  async exportConfig(format: 'yaml' | 'json' = 'yaml'): Promise<string> {
    try {
      const config = await this.apiClient.getConfig();
      if (format === 'json') {
        return JSON.stringify(config, null, 2);
      }
      // Simple YAML stringify without external library
      return this.stringifyYaml(config);
    } catch (error) {
      throw new Error(`导出配置失败: ${error instanceof Error ? error.message : error}`);
    }
  }

  private stringifyYaml(obj: unknown, indent: number = 0): string {
    const spaces = '  '.repeat(indent);
    if (obj === null || obj === undefined) {
      return '';
    }
    if (typeof obj === 'object') {
      if (Array.isArray(obj)) {
        return obj.map(item => `${spaces}- ${this.stringifyYaml(item, indent)}`).join('\n');
      }
      return Object.entries(obj).map(([key, value]) => {
        if (typeof value === 'object' && value !== null) {
          return `${spaces}${key}:\n${this.stringifyYaml(value, indent + 1)}`;
        }
        return `${spaces}${key}: ${value}`;
      }).join('\n');
    }
    return String(obj);
  }

  async importConfig(configPath: string): Promise<void> {
    try {
      const content = fs.readFileSync(configPath, 'utf-8');
      const ext = path.extname(configPath).toLowerCase();
      let config: SystemConfig;

      if (ext === '.json') {
        config = JSON.parse(content);
      } else {
        // Simple YAML parse
        config = this.parseYaml(content) as SystemConfig;
      }

      // Apply config to remote server if needed
      if (config.thresholds) {
        for (const [deviceId, threshold] of Object.entries(config.thresholds)) {
          if (threshold && typeof threshold === 'object') {
            const t = threshold as { warning?: number; urgent?: number };
            await this.apiClient.updateThreshold(deviceId, {
              warningThreshold: t.warning,
              urgentThreshold: t.urgent,
            });
          }
        }
      }
    } catch (error) {
      throw new Error(`导入配置失败: ${error instanceof Error ? error.message : error}`);
    }
  }

  private parseYaml(str: string): Record<string, unknown> {
    const result: Record<string, unknown> = {};
    const lines = str.split('\n');
    let currentSection: Record<string, unknown> = result;
    let sectionKey = '';

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;

      const sectionMatch = trimmed.match(/^(\w+):$/);
      const keyValueMatch = trimmed.match(/^(\w+):\s*(.+)$/);

      if (sectionMatch && !trimmed.includes(': ')) {
        sectionKey = sectionMatch[1];
        currentSection = {};
        result[sectionKey] = currentSection;
      } else if (keyValueMatch) {
        const [, key, value] = keyValueMatch;
        const numValue = Number(value);
        currentSection[key] = isNaN(numValue) ? value : numValue;
      }
    }
    return result;
  }

  async updateThreshold(deviceId: string, warning?: number, urgent?: number): Promise<void> {
    try {
      const threshold: Record<string, number> = {};
      if (warning !== undefined) threshold.warningThreshold = warning;
      if (urgent !== undefined) threshold.urgentThreshold = urgent;
      await this.apiClient.updateThreshold(deviceId, threshold);
    } catch (error) {
      throw new Error(`更新阈值失败: ${error instanceof Error ? error.message : error}`);
    }
  }

  async saveLocalConfig(config: SystemConfig): Promise<void> {
    try {
      const dir = path.dirname(this.localConfigPath);
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
      }
      fs.writeFileSync(this.localConfigPath, this.stringifyYaml(config), 'utf-8');
    } catch (error) {
      throw new Error(`保存本地配置失败: ${error instanceof Error ? error.message : error}`);
    }
  }

  async loadLocalConfig(): Promise<SystemConfig | null> {
    try {
      if (!fs.existsSync(this.localConfigPath)) {
        return null;
      }
      const content = fs.readFileSync(this.localConfigPath, 'utf-8');
      return this.parseYaml(content) as SystemConfig;
    } catch (error) {
      throw new Error(`加载本地配置失败: ${error instanceof Error ? error.message : error}`);
    }
  }
}

export const configManager = new ConfigManager();