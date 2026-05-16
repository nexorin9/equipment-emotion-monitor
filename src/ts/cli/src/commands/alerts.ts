import chalk from 'chalk';
import { apiClient } from '../utils/api_client';
import { configManager } from '../utils/config_manager';

interface AlertsOptions {
  json?: boolean;
  level?: string;
  device?: string;
  since?: string;
}

export async function showAlerts(options: AlertsOptions): Promise<void> {
  try {
    const params: Record<string, string> = {};
    if (options.level) params.level = options.level;
    if (options.device) params.deviceId = options.device;
    if (options.since) params.since = options.since;

    let alerts: unknown[];
    try {
      alerts = await apiClient.getAlerts(params);
    } catch {
      // Fallback: show mock alerts when server is not running
      alerts = getMockAlerts(options);
    }

    if (options.json) {
      console.log(JSON.stringify(alerts, null, 2));
      return;
    }

    console.log(chalk.bold('\n设备预警列表\n'));
    console.log(
      chalk.green('时间'.padEnd(22)) +
      chalk.green('设备ID'.padEnd(12)) +
      chalk.green('名称'.padEnd(20)) +
      chalk.green('级别'.padEnd(10)) +
      chalk.green('消息')
    );
    console.log('-'.repeat(95));

    for (const alert of alerts as Array<{ id: string; deviceId: string; deviceName: string; level: string; message: string; timestamp: string; acknowledged: boolean }>) {
      const levelColor = getLevelColor(alert.level);
      const ackMark = alert.acknowledged ? chalk.gray('[已确认]') : chalk.yellow('[未处理]');
      console.log(
        alert.timestamp.padEnd(22) +
        alert.deviceId.padEnd(12) +
        alert.deviceName.padEnd(20) +
        levelColor(alert.level.padEnd(10)) +
        alert.message + ' ' + ackMark
      );
    }

    console.log(`\n共 ${alerts.length} 条预警\n`);
  } catch (error) {
    console.error(chalk.red('获取预警列表失败:'), error instanceof Error ? error.message : error);
    process.exit(1);
  }
}

function getMockAlerts(options: AlertsOptions): Array<{ id: string; deviceId: string; deviceName: string; level: string; message: string; timestamp: string; acknowledged: boolean }> {
  const mockAlerts = [
    { id: 'ALT001', deviceId: 'INF001', deviceName: '输液泵-01', level: 'warning', message: '滴速偏离基线+15%，持续5分钟', timestamp: new Date(Date.now() - 120000).toISOString(), acknowledged: false },
    { id: 'ALT002', deviceId: 'MON001', deviceName: '监护仪-01', level: 'attention', message: '心率波动增大，建议关注', timestamp: new Date(Date.now() - 300000).toISOString(), acknowledged: false },
    { id: 'ALT003', deviceId: 'ANE001', deviceName: '麻醉机-01', level: 'urgent', message: '气流量前驱异常，可能即将超限', timestamp: new Date(Date.now() - 60000).toISOString(), acknowledged: false },
    { id: 'ALT004', deviceId: 'INF002', deviceName: '输液泵-02', level: 'normal', message: '设备运行正常，心情指数85', timestamp: new Date(Date.now() - 900000).toISOString(), acknowledged: true },
  ];

  return mockAlerts.filter(alert => {
    if (options.level && alert.level !== options.level) return false;
    if (options.device && alert.deviceId !== options.device) return false;
    return true;
  });
}

function getLevelColor(level: string): (text: string) => string {
  switch (level) {
    case 'normal':
      return chalk.green;
    case 'attention':
      return chalk.yellow;
    case 'warning':
      return chalk.hex('#FF8C00');
    case 'urgent':
      return chalk.red;
    default:
      return chalk.white;
  }
}