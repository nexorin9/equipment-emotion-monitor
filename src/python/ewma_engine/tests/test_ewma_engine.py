"""
EWMA Engine Tests - 测试所有 EWMA 模块
"""

import pytest
import numpy as np
import sys
import os

# 添加 src/python 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ewma_engine import (
    EWMAChart,
    ControlLimitCalculator,
    BaselineBuilder,
    DriftDetector,
    EmotionIndexCalculator
)


class TestEWMAChart:
    """测试 EWMAChart 类"""

    def test_initialization(self):
        """测试初始化"""
        chart = EWMAChart(lambda_=0.3)
        assert chart.lambda_ == 0.3
        assert len(chart.ewma_values) == 0

    def test_first_update(self):
        """测试第一个值"""
        chart = EWMAChart(lambda_=0.3, target=100)
        result = chart.update(100)
        assert result == 100  # 第一个值等于 target

    def test_ewma_calculation(self):
        """测试 EWMA 计算"""
        chart = EWMAChart(lambda_=0.5, target=100)
        chart.update(100)
        result = chart.update(110)
        # EWMA_2 = 0.5 * 110 + 0.5 * 100 = 105
        assert abs(result - 105) < 0.001

    def test_batch_update(self):
        """测试批量更新"""
        chart = EWMAChart(lambda_=0.3)
        values = [100, 110, 105, 95, 100]
        chart.update_batch(values)
        assert len(chart.ewma_values) == 5

    def test_variance(self):
        """测试方差计算"""
        chart = EWMAChart(lambda_=0.3)
        values = [100, 110, 105, 95, 100, 102, 98, 101]
        chart.update_batch(values)
        variance = chart.get_variance()
        assert variance >= 0

    def test_trend(self):
        """测试趋势判断"""
        chart = EWMAChart(lambda_=0.3)
        # 稳定数据
        chart.update_batch([100, 101, 100, 99, 100])
        assert chart.get_trend() == 'stable'


class TestControlLimitCalculator:
    """测试 ControlLimitCalculator 类"""

    def test_initialization(self):
        """测试初始化"""
        calc = ControlLimitCalculator(lambda_=0.3, sigma=10)
        assert calc.lambda_ == 0.3
        assert calc.sigma == 10

    def test_control_limits(self):
        """测试控制限计算"""
        calc = ControlLimitCalculator(lambda_=0.3, sigma=10)
        ucl, lcl, cl = calc.compute_control_limits(target=100, n=1, k=3)
        assert ucl > 100
        assert lcl < 100
        assert cl == 100

    def test_steady_state_limits(self):
        """测试稳态控制限"""
        calc = ControlLimitCalculator(lambda_=0.3, sigma=10)
        ucl, lcl, cl = calc.compute_steady_state_limits(target=100, k=3)
        assert ucl > 100
        assert lcl < 100

    def test_out_of_control(self):
        """测试超限检测"""
        calc = ControlLimitCalculator(lambda_=0.3, sigma=10)
        calc.compute_steady_state_limits(target=100, k=3)
        assert calc.is_out_of_control(140) == True
        assert calc.is_out_of_control(60) == True
        assert calc.is_out_of_control(100) == False


class TestBaselineBuilder:
    """测试 BaselineBuilder 类"""

    def test_build_from_history(self):
        """测试从历史数据建立基线"""
        builder = BaselineBuilder(lambda_=0.3)
        data = np.random.normal(100, 10, 100)
        params = builder.build_from_history(data)

        assert 'target' in params
        assert 'sigma' in params
        assert 'ucl' in params
        assert 'lcl' in params

    def test_is_stable(self):
        """测试稳定性检测"""
        builder = BaselineBuilder(lambda_=0.3)
        # 使用确定数据而非随机数据，确保测试稳定
        # 生成严格符合基线的控制数据
        baseline_data = np.array([100.0] * 50)  # 恒定数据，稳定
        builder.build_from_history(baseline_data)

        # 测试同样的恒定数据应该稳定
        test_data = np.array([100.0] * 20)
        assert builder.is_stable(test_data) == True

        # 测试明显异常数据应该不稳定
        abnormal_data = np.array([200.0] * 20)  # 严重偏离
        assert builder.is_stable(abnormal_data) == False

    def test_capable(self):
        """测试过程能力指数"""
        builder = BaselineBuilder(lambda_=0.3)
        data = np.random.normal(100, 10, 100)
        builder.build_from_history(data)

        capable = builder.compute_capable(usl=130, lsl=70)
        assert 'cp' in capable
        assert 'cpk' in capable


class TestDriftDetector:
    """测试 DriftDetector 类"""

    def test_initialization(self):
        """测试初始化"""
        detector = DriftDetector(lambda_=0.3, target=100, sigma=10)
        assert detector.lambda_ == 0.3
        assert detector.target == 100

    def test_no_drift(self):
        """测试无漂移"""
        detector = DriftDetector(lambda_=0.3, target=100, sigma=10, k=3)
        detector.set_baseline(target=100, sigma=10)

        # 正常值不应该触发漂移
        drift_type, severity = detector.detect(100)
        assert drift_type.value == 'none'
        assert severity.value == 0

    def test_positive_drift(self):
        """测试正向漂移"""
        detector = DriftDetector(lambda_=0.3, target=100, sigma=10, k=3)
        detector.set_baseline(target=100, sigma=10)

        # 先填入一些正常数据，建立 EWMA 基线
        for i in range(15):
            detector.detect(100 + np.random.normal(0, 2))

        # 严重超限值应该触发漂移
        drift_type, severity = detector.detect(150)
        assert severity.value >= 1  # 至少是 WARNING

    def test_drift_events(self):
        """测试漂移事件记录"""
        detector = DriftDetector(lambda_=0.3, target=100, sigma=10, k=3)
        detector.set_baseline(target=100, sigma=10)

        detector.detect(100)
        detector.detect(100)
        detector.detect(150)  # 触发事件

        assert detector.get_drift_count() >= 1

    def test_summary(self):
        """测试摘要"""
        detector = DriftDetector(lambda_=0.3, target=100, sigma=10, k=3)
        detector.set_baseline(target=100, sigma=10)

        for i in range(10):
            detector.detect(100 + np.random.normal(0, 2))

        summary = detector.get_summary()
        assert 'total_observations' in summary
        assert 'violation_rate' in summary


class TestEmotionIndexCalculator:
    """测试 EmotionIndexCalculator 类"""

    def test_initialization(self):
        """测试初始化"""
        calc = EmotionIndexCalculator(target=100, upper_limit=110, lower_limit=90)
        assert calc.target == 100

    def test_perfect_index(self):
        """测试完美状态"""
        calc = EmotionIndexCalculator()
        result = calc.calculate(ewma_value=100)
        assert result['index'] >= 95
        assert result['level'] == 'perfect'

    def test_warning_index(self):
        """测试警告状态"""
        calc = EmotionIndexCalculator()
        result = calc.calculate(ewma_value=60)  # 严重偏低
        assert result['index'] < 40
        assert result['level'] in ['danger', 'critical']

    def test_trend_calculation(self):
        """测试趋势计算"""
        calc = EmotionIndexCalculator()

        # 填充历史
        for _ in range(10):
            calc.calculate(100)

        calc.emotion_history.extend([100, 100, 100, 100, 90])

        trend = calc._compute_trend()
        assert trend == 'worsening'

    def test_average(self):
        """测试平均指数"""
        calc = EmotionIndexCalculator()

        for _ in range(5):
            calc.calculate(100)

        avg = calc.get_average()
        assert 90 <= avg <= 100


if __name__ == '__main__':
    pytest.main([__file__, '-v'])