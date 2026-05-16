"""
Precursor Pattern Matcher - 前驱模式匹配器

匹配前驱模式：持续偏离、加速偏离、周期性异常
"""

from enum import Enum
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass
import numpy as np


class PatternType(Enum):
    """前驱模式类型"""
    NONE = "none"
    SUSTAINED_DEVIATION = "sustained_deviation"  # 持续偏离
    ACCELERATING_DEVIATION = "accelerating_deviation"  # 加速偏离
    CYCLIC_ANOMALY = "cyclic_anomaly"  # 周期性异常
    GRADUAL_DRIFT = "gradual_drift"  # 渐进漂移
    MOMENTUM_BUILDUP = "momentum_buildup"  # 动量积累


@dataclass
class PatternMatch:
    """模式匹配结果"""
    pattern_type: PatternType
    confidence: float  # 0-1
    description: str
    details: Dict


class PrecursorPatternMatcher:
    """前驱模式匹配器"""

    def __init__(
        self,
        sustained_threshold: int = 5,  # 持续偏离阈值（连续多少个点）
        sustained_deviation: float = 0.5,  # 偏离阈值（相对于控制限的比例）
        acceleration_window: int = 3,  # 加速检测窗口
        cyclic_period: int = 6,  # 周期检测默认窗口
        cyclic_threshold: float = 0.3  # 周期性判定阈值
    ):
        """
        初始化前驱模式匹配器

        Args:
            sustained_threshold: 持续偏离判定点数
            sustained_deviation: 持续偏离阈值（相对于目标值的比例）
            acceleration_window: 加速偏离检测窗口
            cyclic_period: 周期检测默认窗口
            cyclic_threshold: 周期性判定阈值
        """
        self.sustained_threshold = sustained_threshold
        self.sustained_deviation = sustained_deviation
        self.acceleration_window = acceleration_window
        self.cyclic_period = cyclic_period
        self.cyclic_threshold = cyclic_threshold

        self.values: List[float] = []
        self.target: Optional[float] = None
        self.ucl: Optional[float] = None
        self.lcl: Optional[float] = None

    def set_control_limits(self, target: float, ucl: float, lcl: float):
        """
        设置控制限

        Args:
            target: 目标值
            ucl: 上控制限
            lcl: 下控制限
        """
        self.target = target
        self.ucl = ucl
        self.lcl = lcl

    def update(self, value: float) -> PatternMatch:
        """
        添加新值并匹配模式

        Args:
            value: 新的观测值

        Returns:
            PatternMatch: 模式匹配结果
        """
        self.values.append(value)

        # 保持历史长度
        max_history = 100
        if len(self.values) > max_history:
            self.values = self.values[-max_history:]

        return self.match()

    def match(self) -> PatternMatch:
        """
        匹配前驱模式

        Returns:
            PatternMatch: 模式匹配结果
        """
        if len(self.values) < self.sustained_threshold:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="数据点不足",
                details={}
            )

        # 检查各种模式
        sustained = self._check_sustained_deviation()
        if sustained.confidence > 0.7:
            return sustained

        accelerating = self._check_accelerating_deviation()
        if accelerating.confidence > 0.7:
            return accelerating

        cyclic = self._check_cyclic_anomaly()
        if cyclic.confidence > 0.7:
            return cyclic

        gradual = self._check_gradual_drift()
        if gradual.confidence > 0.7:
            return gradual

        momentum = self._check_momentum_buildup()
        if momentum.confidence > 0.7:
            return momentum

        return PatternMatch(
            pattern_type=PatternType.NONE,
            confidence=0.0,
            description="未检测到明显前驱模式",
            details={}
        )

    def _check_sustained_deviation(self) -> PatternMatch:
        """
        检查持续偏离模式
        连续多个点朝同一方向偏离目标值
        """
        if self.target is None or len(self.values) < self.sustained_threshold:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="目标值未设置或数据不足",
                details={}
            )

        recent = self.values[-self.sustained_threshold:]

        # 计算偏离方向
        deviations = [v - self.target for v in recent]
        positive_count = sum(1 for d in deviations if d > 0)
        negative_count = sum(1 for d in deviations if d < 0)

        # 判断是否持续朝同一方向偏离
        if positive_count == len(deviations) or negative_count == len(deviations):
            avg_deviation = np.mean([abs(d) for d in deviations])
            deviation_ratio = avg_deviation / abs(self.target) if self.target != 0 else 0

            confidence = min(1.0, deviation_ratio / self.sustained_deviation)
            direction = "正向" if positive_count == len(deviations) else "负向"

            return PatternMatch(
                pattern_type=PatternType.SUSTAINED_DEVIATION,
                confidence=confidence,
                description=f"检测到{direction}持续偏离，已持续{len(recent)}个点",
                details={
                    'count': len(recent),
                    'direction': direction,
                    'avg_deviation': avg_deviation,
                    'deviation_ratio': deviation_ratio
                }
            )

        return PatternMatch(
            pattern_type=PatternType.NONE,
            confidence=0.0,
            description="未检测到持续偏离",
            details={}
        )

    def _check_accelerating_deviation(self) -> PatternMatch:
        """
        检查加速偏离模式
        偏离速度越来越快
        """
        if len(self.values) < self.acceleration_window * 2:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="数据不足",
                details={}
            )

        recent = self.values[-self.acceleration_window * 2:]

        # 计算每段的平均偏离
        first_half = recent[:self.acceleration_window]
        second_half = recent[self.acceleration_window:]

        first_deviations = [v - self.target for v in first_half] if self.target else []
        second_deviations = [v - self.target for v in second_half] if self.target else []

        if not first_deviations or not second_deviations:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="目标值未设置",
                details={}
            )

        first_avg = np.mean([abs(d) for d in first_deviations])
        second_avg = np.mean([abs(d) for d in second_deviations])

        # 第二段偏离大于第一段
        if second_avg > first_avg:
            acceleration_ratio = (second_avg - first_avg) / first_avg if first_avg != 0 else 0
            confidence = min(1.0, acceleration_ratio)

            return PatternMatch(
                pattern_type=PatternType.ACCELERATING_DEVIATION,
                confidence=confidence,
                description=f"检测到加速偏离，加速比={acceleration_ratio:.2f}",
                details={
                    'first_half_avg': first_avg,
                    'second_half_avg': second_avg,
                    'acceleration_ratio': acceleration_ratio
                }
            )

        return PatternMatch(
            pattern_type=PatternType.NONE,
            confidence=0.0,
            description="未检测到加速偏离",
            details={}
        )

    def _check_cyclic_anomaly(self) -> PatternMatch:
        """
        检查周期性异常模式
        数据显示出周期性波动但振幅异常
        """
        if len(self.values) < self.cyclic_period * 2:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="数据不足",
                details={}
            )

        # 计算自相关来检测周期性
        values = np.array(self.values[-self.cyclic_period * 2:])
        target_val = self.target or np.mean(values)

        # 去趋势
        detrended = values - target_val

        # 计算半周期自相关
        half = len(detrended) // 2
        if half < 2:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="窗口太小",
                details={}
            )

        corr_first = np.corrcoef(detrended[:half], detrended[half:])[0, 1] if half > 1 else 0

        # 检测周期性（正相关意味着有周期性）
        if corr_first > self.cyclic_threshold:
            # 检查振幅是否异常
            amplitude = np.max(detrended) - np.min(detrended)

            if self.ucl and self.lcl:
                limit_range = self.ucl - self.lcl
                # 振幅超过控制限范围的 50% 视为异常
                if amplitude > limit_range * 0.5:
                    return PatternMatch(
                        pattern_type=PatternType.CYCLIC_ANOMALY,
                        confidence=min(1.0, corr_first),
                        description=f"检测到周期性异常，振幅={amplitude:.2f}",
                        details={
                            'amplitude': amplitude,
                            'correlation': corr_first,
                            'period': half
                        }
                    )

        return PatternMatch(
            pattern_type=PatternType.NONE,
            confidence=0.0,
            description="未检测到周期性异常",
            details={}
        )

    def _check_gradual_drift(self) -> PatternMatch:
        """
        检查渐进漂移模式
        小幅度但持续的偏离
        """
        if len(self.values) < self.sustained_threshold:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="数据不足",
                details={}
            )

        recent = self.values[-self.sustained_threshold:]

        # 线性回归
        x = np.arange(len(recent))
        y = np.array(recent)

        # 简单线性回归斜率
        if len(x) > 1:
            slope = (len(x) * np.sum(x * y) - np.sum(x) * np.sum(y)) / (
                len(x) * np.sum(x * x) - np.sum(x) ** 2
            )

            # 斜率标准化
            if self.target is not None and self.target != 0:
                normalized_slope = slope / abs(self.target)
            else:
                normalized_slope = 0

            if abs(normalized_slope) > 0.02:  # 持续的小幅度漂移
                confidence = min(1.0, abs(normalized_slope) * 10)

                return PatternMatch(
                    pattern_type=PatternType.GRADUAL_DRIFT,
                    confidence=confidence,
                    description=f"检测到渐进漂移，斜率={slope:.4f}",
                    details={
                        'slope': slope,
                        'normalized_slope': normalized_slope
                    }
                )

        return PatternMatch(
            pattern_type=PatternType.NONE,
            confidence=0.0,
            description="未检测到渐进漂移",
            details={}
        )

    def _check_momentum_buildup(self) -> PatternMatch:
        """
        检查动量积累模式
        偏离幅度虽小但在逐渐增大
        """
        if len(self.values) < self.acceleration_window:
            return PatternMatch(
                pattern_type=PatternType.NONE,
                confidence=0.0,
                description="数据不足",
                details={}
            )

        recent = self.values[-self.acceleration_window:]

        # 计算偏离幅度
        deviations = [abs(v - self.target) for v in recent] if self.target else [0]

        # 检查偏离是否在逐渐增大
        increasing = all(
            deviations[i] <= deviations[i + 1]
            for i in range(len(deviations) - 1)
        )

        if increasing and deviations[-1] > deviations[0]:
            # 计算动量
            momentum = (deviations[-1] - deviations[0]) / deviations[0] if deviations[0] != 0 else 0

            return PatternMatch(
                pattern_type=PatternType.MOMENTUM_BUILDUP,
                confidence=min(1.0, momentum),
                description=f"检测到动量积累，增长率={momentum:.2f}",
                details={
                    'initial_deviation': deviations[0],
                    'current_deviation': deviations[-1],
                    'momentum': momentum
                }
            )

        return PatternMatch(
            pattern_type=PatternType.NONE,
            confidence=0.0,
            description="未检测到动量积累",
            details={}
        )

    def get_pattern_probability(self) -> Dict[PatternType, float]:
        """
        获取各模式的概率

        Returns:
            Dict[PatternType, float]: 模式及其概率
        """
        result = {}

        for pattern_type in PatternType:
            result[pattern_type] = 0.0

        if self.target is None:
            return result

        # 计算各模式的匹配程度
        sustained = self._check_sustained_deviation()
        result[PatternType.SUSTAINED_DEVIATION] = sustained.confidence

        accelerating = self._check_accelerating_deviation()
        result[PatternType.ACCELERATING_DEVIATION] = accelerating.confidence

        cyclic = self._check_cyclic_anomaly()
        result[PatternType.CYCLIC_ANOMALY] = cyclic.confidence

        gradual = self._check_gradual_drift()
        result[PatternType.GRADUAL_DRIFT] = gradual.confidence

        momentum = self._check_momentum_buildup()
        result[PatternType.MOMENTUM_BUILDUP] = momentum.confidence

        return result

    def reset(self):
        """重置匹配器"""
        self.values = []