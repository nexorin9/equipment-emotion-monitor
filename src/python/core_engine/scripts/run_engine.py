"""
核心引擎主程序入口
"""

import asyncio
import argparse
import logging
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core_engine.core_engine import CoreEngine
from core_engine.config_loader import ConfigLoader

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_demo(engine: CoreEngine, duration: int, interval: float):
    """运行演示"""
    logger.info("=" * 50)
    logger.info("医疗设备心情指数监控系统 - 演示模式")
    logger.info("=" * 50)

    # 注册演示设备
    demo_devices = [
        ('pump_001', 'infusion_pump', '输液泵01', 50.0, 5.0),
        ('pump_002', 'infusion_pump', '输液泵02', 50.0, 5.0),
        ('monitor_001', 'monitor', '监护仪01', 75.0, 8.0),
        ('monitor_002', 'monitor', '监护仪02', 75.0, 8.0),
        ('anesthesia_001', 'anesthesia_machine', '麻醉机01', 60.0, 6.0),
    ]

    logger.info("\n注册设备:")
    for device_id, device_type, device_name, target, sigma in demo_devices:
        engine.register_device(device_id, device_type, device_name, target, sigma)
        logger.info(f"  - {device_name} ({device_id})")

    logger.info(f"\n开始模拟，持续 {duration} 秒...")

    # 启动引擎
    await engine.start()

    # 模拟数据生成
    import random
    from datetime import datetime

    start_time = datetime.now()
    iteration = 0

    try:
        while engine.is_running and (datetime.now() - start_time).total_seconds() < duration:
            iteration += 1

            for device_id, device_type, device_name, target, sigma in demo_devices:
                # 生成模拟数据（正常波动 + 偶尔异常）
                if iteration % 20 == 0 and random.random() < 0.3:
                    # 注入异常
                    value = target + random.uniform(-3*sigma, 3*sigma)
                else:
                    # 正常波动
                    value = target + random.gauss(0, sigma * 0.5)

                engine.process_value(device_id, value)

            # 打印状态
            summary = engine.get_cluster_summary()

            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] ====== 集群状态 ======")
            print(f"  总设备: {summary.total_devices}")
            print(f"  平均心情指数: {summary.average_emotion_index:.1f}")
            print(f"  正常: {summary.normal_count}, 关注: {summary.attention_count}, 警告: {summary.warning_count}, 紧急: {summary.urgent_count}")

            if summary.critical_devices:
                print("  临界设备:")
                for dev in summary.critical_devices:
                    time_msg = f", 预计 {dev['time_to_violation']}分钟后超出控制限" if dev['time_to_violation'] else ""
                    print(f"    - {dev['device_name']}: {dev['warning_level']} (心情指数: {dev['emotion_index']:.1f}){time_msg}")

            await asyncio.sleep(interval)

    except asyncio.CancelledError:
        logger.info("演示被取消")

    await engine.stop()
    logger.info("\n演示结束")


async def run_server(engine: CoreEngine, config_path: str):
    """运行服务器模式（预留）"""
    logger.info("服务器模式尚未实现，请使用 WebSocket 推送服务器")

    # TODO: 实现 HTTP API 服务器
    # - GET /api/devices - 设备列表
    # - GET /api/devices/{id}/status - 设备状态
    # - GET /api/alerts - 预警列表
    # - POST /api/devices/{id}/data - 接收设备数据


def main():
    parser = argparse.ArgumentParser(description='医疗设备心情指数监控系统 - 核心引擎')

    parser.add_argument(
        '-c', '--config',
        help='配置文件路径',
        default=None
    )

    parser.add_argument(
        '-m', '--mode',
        choices=['demo', 'server'],
        default='demo',
        help='运行模式: demo=演示模式, server=服务器模式'
    )

    parser.add_argument(
        '-d', '--duration',
        type=int,
        default=60,
        help='演示持续时间（秒）'
    )

    parser.add_argument(
        '-i', '--interval',
        type=float,
        default=1.0,
        help='数据生成间隔（秒）'
    )

    parser.add_argument(
        '--debug',
        action='store_true',
        help='启用调试模式'
    )

    args = parser.parse_args()

    # 设置日志级别
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # 创建引擎
    engine = CoreEngine()

    # 加载配置
    if args.config:
        config_loader = ConfigLoader(args.config)
        if config_loader.config:
            # 从配置注册设备
            devices = config_loader.get('devices', [])
            engine.register_devices_from_config(devices)

    # 运行
    if args.mode == 'demo':
        asyncio.run(run_demo(engine, args.duration, args.interval))
    else:
        asyncio.run(run_server(engine, args.config))


if __name__ == '__main__':
    main()