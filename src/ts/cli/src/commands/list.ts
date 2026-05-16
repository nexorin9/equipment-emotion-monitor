import chalk from 'chalk';
import { apiClient } from '../utils/api_client';
import { Device } from '../types';

interface ListOptions {
  json?: boolean;
  status?: string;
}

export async function listDevices(options: ListOptions): Promise<void> {
  try {
    const devices = await apiClient.getDevices();

    // Filter by status if specified
    let filteredDevices = devices;
    if (options.status) {
      filteredDevices = devices.filter(d => d.status === options.status);
    }

    if (options.json) {
      console.log(JSON.stringify(filteredDevices, null, 2));
      return;
    }

    // Table output
    console.log(chalk.bold('\n设备心情指数列表\n'));
    console.log(
      chalk.green('ID'.padEnd(12)) +
      chalk.green('名称'.padEnd(20)) +
      chalk.green('类型'.padEnd(15)) +
      chalk.green('位置'.padEnd(15)) +
      chalk.green('指数'.padEnd(8)) +
      chalk.green('状态'.padEnd(10)) +
      chalk.green('趋势')
    );
    console.log('-'.repeat(85));

    for (const device of filteredDevices) {
      const statusColor = getStatusColor(device.status);
      const trendArrow = getTrendArrow(device.trend);

      console.log(
        device.id.padEnd(12) +
        device.name.padEnd(20) +
        getDeviceTypeName(device.type).padEnd(15) +
        device.location.padEnd(15) +
        device.emotionIndex.toString().padEnd(8) +
        statusColor(device.status.padEnd(10)) +
        trendArrow
      );
    }

    console.log(`\n共 ${filteredDevices.length} 台设备\n`);
  } catch (error) {
    console.error(chalk.red('获取设备列表失败:'), error instanceof Error ? error.message : error);
    process.exit(1);
  }
}

function getStatusColor(status: string): (text: string) => string {
  switch (status) {
    case 'normal':
      return chalk.green;
    case 'attention':
      return chalk.yellow;
    case 'warning':
      return chalk.hex('#FF8C00'); // Orange
    case 'urgent':
      return chalk.red;
    default:
      return chalk.white;
  }
}

function getTrendArrow(trend: string): string {
  switch (trend) {
    case 'rising':
      return chalk.green('↑');
    case 'falling':
      return chalk.red('↓');
    case 'stable':
      return chalk.gray('→');
    default:
      return chalk.gray('-');
  }
}

function getDeviceTypeName(type: string): string {
  switch (type) {
    case 'infusion_pump':
      return '输液泵';
    case 'monitor':
      return '监护仪';
    case 'anesthesia_machine':
      return '麻醉机';
    default:
      return type;
  }
}