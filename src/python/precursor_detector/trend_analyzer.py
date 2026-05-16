"""
Trend Analyzer - 趋势分析器

分析时序数据的趋势：上升/下降/平稳
"""

from enum import Enum
from typing import List, Optional, Tuple
import numpy as np


class TrendDirection(Enum):
    """趋势方向"""
    RISING = "rising"
    FALLING = "falling"
    STABLE = "stable"


class TrendAnalyzer:
    """时序数据趋势分析器"""

    def __init__(self, window_size: int = 5, stable_threshold: float = 0.015):
        """
        初始化趋势分析器

        Args:
            window_size: 分析窗口大小
            stable_threshold: 稳定阈值（变化率低于此值视为稳定）
        """
        self.window_size = window_size
        self.stable_threshold = stable_threshold
        self.history: List[float] = []

    def update(self, value: float) -> TrendDirection:
        """
        添加新值并分析趋势

        Args:
            value: 新的观测值

        Returns:
            TrendDirection: 趋势方向
        """
        self.history.append(value)

        # 保持历史长度不超过 window_size
        if len(self.history) > self.window_size * 2:
            self.history = self.history[-self.window_size * 2:]

        return self.analyze()

    def analyze(self, values: Optional[List[float]] = None) -> TrendDirection:
        """
        分析趋势

        Args:
            values: 要分析的值列表（可选，默认使用历史）

        Returns:
            TrendDirection: 趋势方向
        """
        data = values if values is not None else self.history

        if len(data) < self.window_size:
            return TrendDirection.STABLE

        # 取最近 window_size 个值
        recent = data[-self.window_size:]

        # 计算平均变化率
        changes = []
        for i in range(1, len(recent)):
            if recent[i - 1] != 0:
                change_rate = (recent[i] - recent[i - 1]) / abs(recent[i - 1])
                changes.append(change_rate)

        if not changes:
            return TrendDirection.STABLE

        avg_change_rate = np.mean(changes)
        std_change_rate = np.std(changes) if len(changes) > 1 else 0.0

        # 根据平均变化率和稳定性判断趋势
        if abs(avg_change_rate) <= self.stable_threshold:
            return TrendDirection.STABLE
        elif avg_change_rate > 0:
            return TrendDirection.RISING
        else:
            return TrendDirection.FALLING

    def get_trend_strength(self) -> float:
        """
        获取趋势强度

        Returns:
            float: 趋势强度 (0-1)，0 表示稳定，1 表示强趋势
        """
        if len(self.history) < self.window_size:
            return 0.0

        recent = self.history[-self.window_size:]

        changes = []
        for i in range(1, len(recent)):
            if recent[i - 1] != 0:
                change_rate = (recent[i] - recent[i - 1]) / abs(recent[i - 1])
                changes.append(change_rate)

        if not changes:
            return 0.0

        avg_change_rate = np.mean(changes)
        return min(1.0, abs(avg_change_rate) / self.stable_threshold * 0.5)

    def get_acceleration(self) -> Optional[float]:
        """
        计算加速度（变化率的变化）

        Returns:
            Optional[float]: 加速度，正值表示加速偏离，负值表示减速
        """
        if len(self.history) < self.window_size * 2:
            return None

        recent = self.history[-self.window_size * 2:]

        # 计算前半段和后半段的平均变化率
        first_half = recent[:self.window_size]
        second_half = recent[self.window_size:]

        first_changes = []
        for i in range(1, len(first_half)):
            if first_half[i - 1] != 0:
                change_rate = (first_half[i] - first_half[i - 1]) / abs(first_half[i - 1])
                first_changes.append(change_rate)

        second_changes = []
        for i in range(1, len(second_half)):
            if second_half[i - 1] != 0:
                change_rate = (second_half[i] - second_half[i - 1]) / abs(second_half[i - 1])
                second_changes.append(change_rate)

        if not first_changes or not second_changes:
            return None

        first_avg = np.mean(first_changes)
        second_avg = np.mean(second_changes)

        return second_avg - first_avg

    def predict_next_values(self, n: int = 3) -> List[float]:
        """
        预测未来 n 个值（基于当前趋势）

        Args:
            n: 预测数量

        Returns:
            List[float]: 预测值列表
        """
        if len(self.history) < self.window_size:
            return self.history[-1:] * n if self.history else [0.0] * n

        recent = self.history[-self.window_size:]

        # 计算平均变化
        changes = []
        for i in range(1, len(recent)):
            changes.append(recent[i] - recent[i - 1])

        avg_change = np.mean(changes) if changes else 0.0

        # 预测
        last_value = recent[-1]
        predictions = []
        for i in range(n):
            prediction = last_value + avg_change * (1 - i / n)  # 衰减
            predictions.append(prediction)

        return predictions

    def is_trend_reversing(self) -> bool:
        """
        检测趋势是否即将反转

        Returns:
            bool: True 如果检测到趋势反转迹象
        """
        if len(self.history) < self.window_size * 2:
            return False

        recent = self.history[-self.window_size:]

        # 计算最近的变化
        changes = []
        for i in range(1, len(recent)):
            changes.append(recent[i] - recent[i - 1])

        if not changes:
            return False

        # 检查符号变化
        positive_count = sum(1 for c in changes if c > 0)
        negative_count = sum(1 for c in changes if c < 0)

        # 如果变化方向在最近几个点中发生反转
        return (positive_count > 0 and negative_count > 0 and
                min(positive_count, negative_count) >= 2)

    def get_moving_average(self, window: Optional[int] = None) -> Optional[float]:
        """
        获取移动平均值

        Args:
            window: 窗口大小（默认使用 self.window_size）

        Returns:
            Optional[float]: 移动平均值
        """
        w = window or self.window_size
        if len(self.history) < w:
            return None

        return np.mean(self.history[-w:])

    def get_change_rate(self) -> float:
        """
        获取当前变化率（相对于移动平均）

        Returns:
            float: 变化率
        """
        ma = self.get_moving_average()
        if ma is None or ma == 0:
            return 0.0

        latest = self.history[-1] if self.history else 0.0
        return (latest - ma) / abs(ma)

    def reset(self):
        """重置分析器"""
        self.history = []