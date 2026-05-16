#!/usr/bin/env python3
"""
生成示例设备时序数据
用于演示和测试医疗设备心情指数监控系统
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'python'))

from data_simulator import (
    DataSimulator,
    InfusionPumpSimulator,
    MonitorSimulator,
    AnesthesiaMachineSimulator
)


def main():
    """生成示例数据"""
    simulator = DataSimulator()

    # 添加三种设备
    simulator.add_device(InfusionPumpSimulator.create_default("INF001"))
    simulator.add_device(MonitorSimulator.create_default("MON001"))
    simulator.add_device(AnesthesiaMachineSimulator.create_default("ANE001"))

    # 添加更多设备用于测试
    simulator.add_device(InfusionPumpSimulator.create_default("INF002"))
    simulator.add_device(MonitorSimulator.create_default("MON002"))

    output_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    os.makedirs(output_dir, exist_ok=True)

    print("=" * 60)
    print("医疗设备心情指数监控系统 - 示例数据生成")
    print("=" * 60)
    print()

    # 生成7天数据
    print("正在生成 7 天模拟数据...")
    print()

    simulator.generate_all_to_csv(output_dir, duration_days=7)

    print()
    print("=" * 60)
    print("数据生成完成！")
    print()
    print(f"数据目录: {output_dir}")
    print()
    print("设备配置:")
    for cfg in simulator.get_device_configs():
        print(f"  - {cfg['device_id']} ({cfg['device_name']})")
        print(f"    类型: {cfg['device_type']}")
        print(f"    参数: {', '.join(cfg['params'])}")
        print(f"    采样间隔: {cfg['sample_interval']}秒")
        print()

    print("=" * 60)
    print("可以运行以下命令测试数据模拟器:")
    print("  python -m data_simulator")
    print()


if __name__ == "__main__":
    main()