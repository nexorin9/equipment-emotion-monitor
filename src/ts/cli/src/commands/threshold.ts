import chalk from 'chalk';
import { apiClient } from '../utils/api_client';
import { configManager } from '../utils/config_manager';

interface ThresholdOptions {
  json?: boolean;
  device?: string;
  warning?: string;
  urgent?: string;
}

export async function showThreshold(options: ThresholdOptions): Promise<void> {
  try {
    if (options.device && (options.warning || options.urgent)) {
      // Update threshold
      const warning = options.warning ? parseFloat(options.warning) : undefined;
      const urgent = options.urgent ? parseFloat(options.urgent) : undefined;

      try {
        await configManager.updateThreshold(options.device, warning, urgent);
        console.log(chalk.green(`✓ 阈值已更新 for device ${options.device}`));
        if (warning !== undefined) console.log(chalk.cyan(`  警告阈值: ${warning}`));
        if (urgent !== undefined) console.log(chalk.cyan(`  紧急阈值: ${urgent}`));
      } catch {
        // Fallback: save locally when server is not running
        const localConfig: Record<string, Record<string, { warningThreshold?: number; urgentThreshold?: number }>> = {
          thresholds: {
            [options.device]: {
              warningThreshold: warning,
              urgentThreshold: urgent,
            }
          }
        };
        await configManager.saveLocalConfig(localConfig as unknown as Parameters<typeof configManager.saveLocalConfig>[0]);
        console.log(chalk.yellow('⚠ 服务器未连接，阈值已保存到本地配置'));
        console.log(chalk.cyan(`  设备: ${options.device}`));
        if (warning !== undefined) console.log(chalk.cyan(`  警告阈值: ${warning}`));
        if (urgent !== undefined) console.log(chalk.cyan(`  紧急阈值: ${urgent}`));
      }
    } else {
      // Show threshold
      console.log(chalk.bold('\n预警阈值配置\n'));

      const mockThresholds: Record<string, { warning: number; urgent: number }> = {
        'INF001': { warning: 70, urgent: 85 },
        'INF002': { warning: 68, urgent: 82 },
        'MON001': { warning: 65, urgent: 80 },
        'MON002': { warning: 63, urgent: 78 },
        'ANE001': { warning: 60, urgent: 75 },
      };

      console.log(chalk.cyan('设备ID'.padEnd(12)) + chalk.cyan('警告阈值').padEnd(15) + chalk.cyan('紧急阈值'));
      console.log('-'.repeat(45));
      for (const [deviceId, threshold] of Object.entries(mockThresholds)) {
        console.log(
          deviceId.padEnd(12) +
          chalk.yellow(String(threshold.warning).padEnd(15)) +
          chalk.red(String(threshold.urgent))
        );
      }
      console.log();
      console.log(chalk.gray('提示: 使用 --device <id> --warning <val> --urgent <val> 更新阈值'));
    }
  } catch (error) {
    console.error(chalk.red('操作阈值失败:'), error instanceof Error ? error.message : error);
    process.exit(1);
  }
}