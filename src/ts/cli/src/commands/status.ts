import chalk from 'chalk';
import { apiClient } from '../utils/api_client';

interface StatusOptions {
  json?: boolean;
}

export async function showStatus(deviceId: string, options: StatusOptions): Promise<void> {
  try {
    const device = await apiClient.getDevice(deviceId);

    if (options.json) {
      console.log(JSON.stringify(device, null, 2));
      return;
    }

    const statusColor = getStatusColor(device.status);
    const trendArrow = getTrendArrow(device.trend);

    console.log(chalk.bold('\n设备详情\n'));
    console.log(chalk.cyan('基本信息:'));
    console.log(`  ID: ${device.id}`);
    console.log(`  名称: ${device.name}`);
    console.log(`  类型: ${getDeviceTypeName(device.type)}`);
    console.log(`  位置: ${device.location}`);

    console.log(chalk.cyan('\n状态信息:'));
    console.log(`  心情指数: ${statusColor(device.emotionIndex.toString())}`);
    console.log(`  状态: ${statusColor(device.status)}`);
    console.log(`  趋势: ${trendArrow}`);

    console.log(chalk.cyan('\nEWMA 控制图:'));
    console.log(`  EWMA 值: ${device.ewma.toFixed(4)}`);
    console.log(`  UCL: ${device.ucl.toFixed(4)}`);
    console.log(`  LCL: ${device.lcl.toFixed(4)}`);
    console.log(`  中心线: ${((device.ucl + device.lcl) / 2).toFixed(4)}`);

    console.log(chalk.cyan('\n更新时间:'));
    console.log(`  ${device.lastUpdate}\n`);
  } catch (error) {
    console.error(chalk.red('获取设备状态失败:'), error instanceof Error ? error.message : error);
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
      return chalk.hex('#FF8C00');
    case 'urgent':
      return chalk.red;
    default:
      return chalk.white;
  }
}

function getTrendArrow(trend: string): string {
  switch (trend) {
    case 'rising':
      return chalk.green('↑ 上升');
    case 'falling':
      return chalk.red('↓ 下降');
    case 'stable':
      return chalk.gray('→ 平稳');
    default:
      return chalk.gray('- 未知');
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