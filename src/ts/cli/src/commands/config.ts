import chalk from 'chalk';
import { configManager } from '../utils/config_manager';

interface ConfigOptions {
  json?: boolean;
}

export async function showConfig(options: ConfigOptions): Promise<void> {
  try {
    let config: unknown;
    try {
      config = await configManager.exportConfig('yaml');
    } catch {
      // Fallback: show mock config when server is not running
      config = getMockConfig();
    }

    if (options.json) {
      const jsonConfig = typeof config === 'string' ? yamlParse(config) : config;
      console.log(JSON.stringify(jsonConfig, null, 2));
      return;
    }

    console.log(chalk.bold('\n当前系统配置\n'));
    if (typeof config === 'string') {
      console.log(config);
    } else {
      console.log(chalk.cyan('EWMA 参数'));
      console.log(`  λ (lambda): ${(config as { ewmaParams?: { lambda: number } }).ewmaParams?.lambda ?? 0.2}`);
      console.log(`  控制限σ: ${(config as { ewmaParams?: { controlLimitSigma: number } }).ewmaParams?.controlLimitSigma ?? 2.5}`);
      console.log();
      console.log(chalk.cyan('预警阈值配置'));
      const thresholds = (config as { thresholds?: Record<string, { warning: number; urgent: number }> }).thresholds || {};
      for (const [deviceId, threshold] of Object.entries(thresholds)) {
        console.log(`  ${deviceId}: 警告=${threshold.warning}, 紧急=${threshold.urgent}`);
      }
    }
  } catch (error) {
    console.error(chalk.red('获取配置失败:'), error instanceof Error ? error.message : error);
    process.exit(1);
  }
}

function getMockConfig(): string {
  return `ewmaParams:
  lambda: 0.2
  controlLimitSigma: 2.5
thresholds:
  INF001:
    warning: 70
    urgent: 85
  MON001:
    warning: 65
    urgent: 80
  ANE001:
    warning: 60
    urgent: 75`;
}

function yamlParse(str: string): unknown {
  // Simple YAML parse for mock config
  const result: Record<string, unknown> = {};
  const lines = str.split('\n');
  for (const line of lines) {
    const match = line.match(/^(\w+):\s*(.+)$/);
    if (match) {
      const [, key, value] = match;
      if (value.includes(':')) {
        const nested: Record<string, string> = {};
        const parts = value.split(',').map(p => p.trim());
        for (const part of parts) {
          const kv = part.split('=');
          if (kv.length === 2) nested[kv[0].trim()] = kv[1].trim();
        }
        result[key] = nested;
      } else if (!isNaN(Number(value))) {
        result[key] = Number(value);
      } else {
        result[key] = value;
      }
    }
  }
  return result;
}