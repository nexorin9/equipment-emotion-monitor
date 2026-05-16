"""
EWMA Chart - 指数加权移动平均计算

EWMA t = λ * x_t + (1-λ) * EWMA_{t-1}
λ: 平滑系数 (0 < λ ≤ 1)，通常使用 0.2-0.3
"""

import numpy as np
from typing import Optional, List


class EWMAChart:
    """指数加权移动平均控制图"""

    def __init__(self, lambda_: float = 0.3, target: Optional[float] = None):
        """
        初始化 EWMA 控制图

        Args:
            lambda_: 平滑系数，控制对历史数据的权重衰减
            target: 目标值/中心线（可选）
        """
        if not 0 < lambda_ <= 1:
            raise ValueError("lambda_ must be in (0, 1]")
        self.lambda_ = lambda_
        self.target = target
        self.ewma_values: List[float] = []
        self.raw_values: List[float] = []

    def reset(self):
        """重置 EWMA 状态"""
        self.ewma_values = []
        self.raw_values = []

    def update(self, value: float) -> float:
        """
        添加新值并计算 EWMA

        Args:
            value: 新的观测值

        Returns:
            float: 最新的 EWMA 值
        """
        self.raw_values.append(value)

        if len(self.ewma_values) == 0:
            # 第一个值，初始化 EWMA
            ewma_t = value if self.target is None else self.target
        else:
            # EWMA_t = λ * x_t + (1-λ) * EWMA_{t-1}
            ewma_t = self.lambda_ * value + (1 - self.lambda_) * self.ewma_values[-1]

        self.ewma_values.append(ewma_t)
        return ewma_t

    def update_batch(self, values: List[float]) -> List[float]:
        """
        批量更新 EWMA 值

        Args:
            values: 观测值列表

        Returns:
            List[float]: 所有 EWMA 值
        """
        for value in values:
            self.update(value)
        return self.ewma_values

    def get_latest_ewma(self) -> Optional[float]:
        """获取最新的 EWMA 值"""
        return self.ewma_values[-1] if self.ewma_values else None

    def get_latest_raw(self) -> Optional[float]:
        """获取最新的原始值"""
        return self.raw_values[-1] if self.raw_values else None

    def get_ewma_series(self) -> List[float]:
        """获取完整的 EWMA 序列"""
        return self.ewma_values.copy()

    def get_raw_series(self) -> List[float]:
        """获取完整的原始值序列"""
        return self.raw_values.copy()

    def get_variance(self) -> float:
        """
        计算 EWMA 的时变方差

        Var(EWMA_t) = (λ / (2 - λ)) * σ² * (1 - (1-λ)^(2t))

        Returns:
            float: EWMA 方差估计
        """
        if len(self.raw_values) < 2:
            return 0.0

        # 使用原始值的样本标准差作为 σ 估计
        sigma_sq = np.var(self.raw_values, ddof=1)
        t = len(self.ewma_values)

        # 方差公式
        variance = (self.lambda_ / (2 - self.lambda_)) * sigma_sq * (
            1 - (1 - self.lambda_) ** (2 * t)
        )
        return variance

    def get_std_dev(self) -> float:
        """获取 EWMA 标准差"""
        return np.sqrt(self.get_variance())

    def compute_z_score(self, value: Optional[float] = None) -> Optional[float]:
        """
        计算 Z-score（标准分数）

        Args:
            value: 要计算的值，默认使用最新的 EWMA 值

        Returns:
            Optional[float]: Z-score
        """
        if value is None:
            value = self.get_latest_ewma()
        if value is None or len(self.ewma_values) < 10:
            return None

        mean_ewma = np.mean(self.ewma_values)
        std_ewma = np.std(self.ewma_values, ddof=1)

        if std_ewma == 0:
            return None

        return (value - mean_ewma) / std_ewma

    def get_trend(self) -> str:
        """
        判断当前趋势

        Returns:
            str: 'rising', 'falling', 'stable'
        """
        if len(self.ewma_values) < 3:
            return 'stable'

        recent = self.ewma_values[-3:]
        diff = recent[-1] - recent[0]

        if abs(diff) < 0.5:
            return 'stable'
        elif diff > 0:
            return 'rising'
        else:
            return 'falling'