"""
Run Precursor Demo - 前驱检测演示脚本

演示前驱特征检测引擎的功能
"""

import sys
import os
import random

# 添加项目路径 (scripts/ -> equipment-emotion-monitor/ -> src/python/)
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)  # One level up from scripts
sys.path.insert(0, os.path.join(project_root, 'src', 'python'))

from precursor_detector import PrecursorDetector
from precursor_detector.early_warning_calculator import WarningLevel
from datetime import datetime


def generate_normal_data(mean: float = 100, std: float = 2, count: int = 10):
    """生成正常波动数据"""
    return [random.gauss(mean, std) for _ in range(count)]


def generate_drift_data(start: float = 100, drift_rate: float = 0.5, count: int = 30):
    """生成漂移数据"""
    return [start + drift_rate * i + random.gauss(0, 1) for i in range(count)]


def generate_sudden_shift_data(mean: float = 100, shift_point: int = 20, shift_size: float = 15, count: int = 40):
    """生成突变数据"""
    data = []
    for i in range(count):
        if i < shift_point:
            data.append(random.gauss(mean, 2))
        else:
            data.append(random.gauss(mean + shift_size, 2))
    return data


def print_separator():
    """打印分隔符"""
    print("=" * 60)


def demo_stable_operation():
    """演示稳定运行状态"""
    print_separator()
    print("演示 1: 稳定运行状态")
    print_separator()

    detector = PrecursorDetector(
        device_id="INF001",
        lambda_=0.3,
        target=100,
        sigma=5
    )

    print(f"设备: {detector.device_id}, 目标值: 100, 标准差: 5")
    print()

    # 生成稳定波动数据
    data = generate_normal_data(mean=100, std=2, count=20)

    print("生成 20 个稳定波动的数据点...")
    print()

    for i, value in enumerate(data):
        result = detector.detect(value)
        print(f"  点 {i+1:2d}: 值={result.current_value:.2f}, "
              f"EWMA={result.ewma_value:.2f}, "
              f"趋势={result.trend_direction.value}, "
              f"预警={result.warning_signal.level.name}, "
              f"评分={result.warning_signal.score:.1f}")

    print()
    status = detector.get_current_status()
    print(f"当前状态: {status['warning_level']} - {status['message']}")
    print(f"预计超出时间: {status.get('time_to_violation', 'N/A')} 分钟")


def demo_gradual_drift():
    """演示渐进漂移"""
    print_separator()
    print("演示 2: 渐进漂移")
    print_separator()

    detector = PrecursorDetector(
        device_id="INF002",
        lambda_=0.3,
        target=100,
        sigma=5
    )

    print(f"设备: {detector.device_id}, 目标值: 100, 标准差: 5")
    print()

    # 生成漂移数据（轻微向上漂移）
    data = generate_drift_data(start=100, drift_rate=0.3, count=30)

    print("生成 30 个渐进漂移的数据点（轻微向上漂移）...")
    print()

    for i, value in enumerate(data):
        result = detector.detect(value)

        # 只打印关键点
        if i < 5 or i >= 25 or result.warning_signal.level != WarningLevel.NORMAL:
            print(f"  点 {i+1:2d}: 值={result.current_value:.2f}, "
                  f"EWMA={result.ewma_value:.2f}, "
                  f"趋势={result.trend_direction.value}, "
                  f"预警={result.warning_signal.level.name}, "
                  f"评分={result.warning_signal.score:.1f}, "
                  f"距限={result.distance_to_limit:.2f}")

            if result.warning_signal.level != WarningLevel.NORMAL:
                print(f"         → {result.warning_signal.message}")

    print()
    status = detector.get_current_status()
    print(f"当前状态: {status['warning_level']} - {status['message']}")


def demo_sudden_shift():
    """演示突变"""
    print_separator()
    print("演示 3: 突变检测")
    print_separator()

    detector = PrecursorDetector(
        device_id="MON001",
        lambda_=0.3,
        target=100,
        sigma=5
    )

    print(f"设备: {detector.device_id}, 目标值: 100, 标准差: 5")
    print()

    # 生成突变数据（第20个点开始向上突变）
    data = generate_sudden_shift_data(mean=100, shift_point=20, shift_size=12, count=40)

    print("生成 40 个数据点（第 20 个点开始向上突变 12 个单位）...")
    print()

    for i, value in enumerate(data):
        result = detector.detect(value)

        # 打印突变前后的点
        if i < 5 or 15 <= i <= 25 or result.warning_signal.level != WarningLevel.NORMAL:
            marker = " ***" if i == 20 else ""
            print(f"  点 {i+1:2d}: 值={result.current_value:.2f}, "
                  f"EWMA={result.ewma_value:.2f}, "
                  f"预警={result.warning_signal.level.name}, "
                  f"评分={result.warning_signal.score:.1f}{marker}")

            if result.warning_signal.level != WarningLevel.NORMAL:
                print(f"         → {result.warning_signal.message}")

    print()
    status = detector.get_current_status()
    print(f"当前状态: {status['warning_level']} - {status['message']}")


def demo_pattern_detection():
    """演示模式检测"""
    print_separator()
    print("演示 4: 前驱模式检测")
    print_separator()

    detector = PrecursorDetector(
        device_id="ANE001",
        lambda_=0.3,
        target=100,
        sigma=5
    )

    print(f"设备: {detector.device_id}, 目标值: 100, 标准差: 5")
    print()

    # 生成持续偏离数据
    print("生成持续偏离数据...")
    data = [105 + i * 0.5 + random.gauss(0, 0.5) for i in range(15)]

    for i, value in enumerate(data):
        result = detector.detect(value)
        print(f"  点 {i+1:2d}: 值={result.current_value:.2f}, "
              f"模式={result.pattern_match.pattern_type.value}, "
              f"置信度={result.pattern_match.confidence:.2f}")

        if result.pattern_match.pattern_type.value != 'none':
            print(f"         → {result.pattern_match.description}")

    print()
    print(f"检测到的模式: {detector.history[-1].pattern_match.pattern_type.value}")
    print(f"模式置信度: {detector.history[-1].pattern_match.confidence:.2f}")


def demo_warning_levels():
    """演示预警等级"""
    print_separator()
    print("演示 5: 预警等级划分")
    print_separator()

    levels = [
        ("正常", WarningLevel.NORMAL, 100, 0.1, 0.1),
        ("关注", WarningLevel.ATTENTION, 106, 0.5, 0.4),
        ("警告", WarningLevel.WARNING, 108, 0.7, 0.6),
        ("紧急", WarningLevel.URGENT, 109.5, 0.9, 0.8),
    ]

    for name, expected_level, value, trend, pattern_conf in levels:
        detector = PrecursorDetector(
            device_id=f"TEST_{name}",
            lambda_=0.3,
            target=100,
            sigma=5
        )

        result = detector.detect(value)

        # 手动设置趋势和模式以模拟不同情况
        detector.trend_analyzer.update(value)
        detector.pattern_matcher.update(value)

        print(f"{name}: 值={value}, 趋势强度={trend:.1f}, 模式置信={pattern_conf:.1f}")
        print(f"     预警等级: {result.warning_signal.level.name}")
        print(f"     预警评分: {result.warning_signal.score:.1f}")
        print(f"     预警消息: {result.warning_signal.message}")
        print()


def main():
    """主函数"""
    print()
    print("=" * 60)
    print("  医疗设备前驱特征检测引擎 - 功能演示")
    print("=" * 60)
    print()

    # 设置随机种子以确保可重复性
    random.seed(42)

    # 运行所有演示
    demo_stable_operation()
    print()

    demo_gradual_drift()
    print()

    demo_sudden_shift()
    print()

    demo_pattern_detection()
    print()

    demo_warning_levels()

    print()
    print_separator()
    print("演示完成！")
    print_separator()
    print()


if __name__ == '__main__':
    main()