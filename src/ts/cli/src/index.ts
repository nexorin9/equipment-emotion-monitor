#!/usr/bin/env node

import { Command } from 'commander';
import chalk from 'chalk';
import { listDevices } from './commands/list';
import { showStatus } from './commands/status';
import { showAlerts } from './commands/alerts';
import { showConfig } from './commands/config';
import { showThreshold } from './commands/threshold';

const program = new Command();

program
  .name('emm')
  .description('医疗设备心情指数监控系统 CLI 管理工具')
  .version('1.0.0');

program
  .command('list')
  .description('列出所有设备及其当前心情指数')
  .option('-j, --json', '输出 JSON 格式')
  .option('-s, --status <status>', '按状态过滤 (normal|warning|alert|critical)')
  .action(listDevices);

program
  .command('status <deviceId>')
  .description('查看指定设备的详细状态')
  .option('-j, --json', '输出 JSON 格式')
  .action(showStatus);

program
  .command('alerts')
  .description('查看设备预警列表')
  .option('-l, --level <level>', '按级别过滤 (normal|attention|warning|urgent)')
  .option('-d, --device <deviceId>', '按设备过滤')
  .option('-t, --since <minutes>', '查看最近 N 分钟的预警')
  .option('-j, --json', '输出 JSON 格式')
  .action(showAlerts);

program
  .command('config')
  .description('查看当前配置')
  .option('-j, --json', '输出 JSON 格式')
  .action(showConfig);

program
  .command('threshold')
  .description('查看/设置预警阈值')
  .option('-d, --device <deviceId>', '设备 ID')
  .option('-w, --warning <value>', '警告阈值')
  .option('-u, --urgent <value>', '紧急阈值')
  .action(showThreshold);

program.parse(process.argv);

// Show help if no command provided
if (!process.argv.slice(2).length) {
  program.outputHelp();
}