"""
EWMA Control Chart Demo - 演示 EWMA 计算过程

此脚本演示如何使用 EWMA 控制图引擎进行设备监控
"""

import sys
import os
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'python'))

from ewma_engine import (
    EWMAChart,
    ControlLimitCalculator,
    BaselineBuilder,
    DriftDetector,
    EmotionIndexCalculator
)


def print_header(title):
    """打印标题"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def demo_ewma_chart():
    """演示 EWMA Chart 基本功能"""
    print_header("EWMA Chart 基本功能演示")

    # 模拟输液泵滴速数据
    np.random.seed(42)
    base_rate = 50  # 基础滴速 (滴/分钟)
    data = base_rate + np.random.normal(0, 2, 50)  # 正常波动

    chart = EWMAChart(lambda_=0.3, target=base_rate)

    print(f"基础滴速: {base_rate} 滴/分钟")
    print(f"Lambda: 0.3")
    print(f"\n前 10 个 EWMA 值:")

    for i, value in enumerate(data[:10]):
        ewma = chart.update(value)
        print(f"  时刻 {i+1}: 原始值={value:.2f}, EWMA={ewma:.2f}")

    print(f"\n最新 EWMA: {chart.get_latest_ewma():.4f}")
    print(f"趋势: {chart.get_trend()}")


def demo_control_limits():
    """演示控制限计算"""
    print_header("控制限计算演示")

    # 模拟监护仪心率数据
    np.random.seed(42)
    heart_rate = 75  # 正常心率
    data = heart_rate + np.random.normal(0, 5, 100)

    # 建立基线
    sigma = np.std(data, ddof=1)
    calc = ControlLimitCalculator(lambda_=0.3, sigma=sigma)

    # 计算稳态控制限
    ucl, lcl, cl = calc.compute_steady_state_limits(target=heart_rate, k=3)

    print(f"中心线 (CL): {cl:.2f} bpm")
    print(f"上控制限 (UCL): {ucl:.2f} bpm")
    print(f"下控制限 (LCL): {lcl:.2f} bpm")
    print(f"Sigma: {sigma:.4f}")

    # 测试超限检测
    print(f"\n超限检测:")
    print(f"  值=85 (正常): {calc.is_out_of_control(85)}")
    print(f"  值=100 (超 UCL): {calc.is_out_of_control(100)}")
    print(f"  值=50 (低于 LCL): {calc.is_out_of_control(50)}")


def demo_baseline_builder():
    """演示基线构建"""
    print_header("基线构建演示")

    # 模拟麻醉机气流量数据
    np.random.seed(42)
    flow_rate = 5.0  # L/min
    data = flow_rate + np.random.normal(0, 0.2, 200)

    builder = BaselineBuilder(lambda_=0.3)
    params = builder.build_from_history(data)

    print(f"设备类型: 麻醉机气流量")
    print(f"样本数: {len(data)}")
    print(f"\n基线参数:")
    for key, value in params.items():
        print(f"  {key}: {value:.4f}")

    # 过程能力分析
    capable = builder.compute_capable(usl=5.5, lsl=4.5)
    print(f"\n过程能力指数:")
    print(f"  Cp: {capable['cp']:.4f}")
    print(f"  Cpk: {capable['cpk']:.4f}")


def demo_drift_detector():
    """演示漂移检测"""
    print_header("漂移检测演示")

    np.random.seed(42)
    target = 100
    sigma = 10

    detector = DriftDetector(lambda_=0.3, target=target, sigma=sigma, k=3)
    detector.set_baseline(target=target, sigma=sigma)

    # 模拟数据：前 20 个正常，后 5 个逐渐漂移
    print("检测过程:")
    print("-" * 50)

    for i in range(25):
        if i < 20:
            value = target + np.random.normal(0, sigma * 0.2)
        else:
            value = target + 15 + (i - 20) * 2  # 向上漂移

        drift_type, severity = detector.detect(value, timestamp=i)

        if severity.value > 0:
            print(f"  时刻 {i:2d}: 值={value:.2f} → 漂移类型={drift_type.value}, 严重度={severity.name}")
        elif i % 5 == 0:
            print(f"  时刻 {i:2d}: 值={value:.2f} → 正常")

    summary = detector.get_summary()
    print(f"\n检测摘要:")
    for key, value in summary.items():
        print(f"  {key}: {value}")


def demo_emotion_index():
    """演示心情指数计算"""
    print_header("设备心情指数演示")

    np.random.seed(42)
    target = 100

    calc = EmotionIndexCalculator(target=target, upper_limit=110, lower_limit=90)

    # 模拟不同状态
    test_values = [100, 95, 85, 70, 50, 30]
    print("心情指数测试:")
    print("-" * 60)
    print(f"{'EWMA值':<10} {'心情指数':<10} {'等级':<15} {'状态':<20}")
    print("-" * 60)

    for value in test_values:
        result = calc.calculate(ewma_value=value)
        level_desc = calc.get_description_for_level(calc._get_level(result['index']))
        print(f"{value:<10} {result['index']:<10.1f} {result['level']:<15} {level_desc}")

    # 模拟历史趋势
    print("\n\n历史趋势演示:")
    print("-" * 50)

    # 填充历史
    for i in range(10):
        calc.calculate(target + np.random.normal(0, 2))

    # 恶化趋势
    calc.emotion_history.extend([100, 100, 100, 95, 90])
    trend = calc._compute_trend()
    avg = calc.get_average(window=5)

    print(f"最近 5 个平均心情指数: {avg:.2f}")
    print(f"趋势: {trend}")


def demo_full_pipeline():
    """演示完整流程"""
    print_header("完整监控流程演示")

    np.random.seed(42)

    # 设备配置
    device_name = "输液泵-01"
    base_rate = 50  # 滴速
    sigma = 2  # 正常波动

    print(f"设备: {device_name}")
    print(f"基础滴速: {base_rate} 滴/分钟")
    print(f"波动 sigma: {sigma}")
    print("-" * 60)

    # 初始化组件
    ewma_chart = EWMAChart(lambda_=0.3, target=base_rate)
    control_calc = ControlLimitCalculator(lambda_=0.3, sigma=sigma)
    control_calc.compute_steady_state_limits(target=base_rate, k=3)

    # 设置合理的心情指数范围 (围绕 target 对称)
    upper_bound = base_rate + sigma * 3
    lower_bound = base_rate - sigma * 3
    emotion_calc = EmotionIndexCalculator(
        target=base_rate,
        upper_limit=upper_bound,
        lower_limit=lower_bound
    )

    # 模拟 30 个周期
    print(f"\n{'时刻':<5} {'滴速':<8} {'EWMA':<10} {'心情指数':<10} {'状态':<15}")
    print("-" * 60)

    for i in range(30):
        # 模拟数据：正常波动
        rate = base_rate + np.random.normal(0, sigma)
        ewma_value = ewma_chart.update(rate)

        result = emotion_calc.calculate(ewma_value)

        status = emotion_calc.get_description_for_level(
            emotion_calc._get_level(result['index'])
        ).split('，')[0]

        if i % 5 == 0 or result['level'] != 'normal':
            print(f"{i:<5} {rate:<8.2f} {ewma_value:<10.2f} {result['index']:<10.1f} {status}")

    print("\n演示完成!")


if __name__ == '__main__':
    print("\n" + "="*60)
    print("  EWMA 控制图引擎演示")
    print("  医疗设备心情指数监控系统")
    print("="*60)

    demo_ewma_chart()
    demo_control_limits()
    demo_baseline_builder()
    demo_drift_detector()
    demo_emotion_index()
    demo_full_pipeline()

    print("\n" + "="*60)
    print("  所有演示完成!")
    print("="*60 + "\n")