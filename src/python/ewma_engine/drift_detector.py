"""
Drift Detector - 漂移检测器

检测 EWMA 值超出控制限的异常漂移
"""

from enum import Enum
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass
import numpy as np
from .ewma_chart import EWMAChart
from .control_limit import ControlLimitCalculator


class DriftType(Enum):
    """漂移类型"""
    NONE = "none"
    POSITIVE = "positive"  # 向上漂移
    NEGATIVE = "negative"  # 向下漂移
    BOTH = "both"  # 双向漂移


class Severity(Enum):
    """严重程度"""
    NORMAL = 0
    WARNING = 1
    VIOLATION = 2
    CRITICAL = 3


@dataclass
class DriftEvent:
    """漂移事件"""
    timestamp: int
    value: float
    drift_type: DriftType
    severity: Severity
    distance_to_ucl: float
    distance_to_lcl: float
    message: str


class DriftDetector:
    """EWMA 漂移检测器"""

    def __init__(
        self,
        lambda_: float = 0.3,
        target: Optional[float] = None,
        sigma: Optional[float] = None,
        k: float = 3.0
    ):
        """
        初始化漂移检测器

        Args:
            lambda_: EWMA 平滑系数
            target: 目标值/中心线
            sigma: 标准差
            k: 控制限系数（默认 3）
        """
        self.lambda_ = lambda_
        self.target = target
        self.k = k

        self.ewma_chart = EWMAChart(lambda_=lambda_, target=target)
        self.control_limit_calc = ControlLimitCalculator(lambda_=lambda_, sigma=sigma)

        # 漂移事件记录
        self.drift_events: List[DriftEvent] = []
        self._current_drift_type: DriftType = DriftType.NONE

    def set_baseline(self, target: float, sigma: float):
        """
        设置基线参数

        Args:
            target: 目标值
            sigma: 标准差
        """
        self.target = target
        self.control_limit_calc.sigma = sigma
        self.control_limit_calc.compute_steady_state_limits(target=target, k=self.k)

    def detect(self, value: float, timestamp: int = 0) -> Tuple[DriftType, Severity]:
        """
        检测漂移

        Args:
            value: 新的观测值
            timestamp: 时间戳

        Returns:
            Tuple[DriftType, Severity]: 漂移类型和严重程度
        """
        # 更新 EWMA
        ewma_value = self.ewma_chart.update(value)

        # 获取控制限
        ucl = self.control_limit_calc.get_ucl()
        lcl = self.control_limit_calc.get_lcl()

        if ucl is None or lcl is None:
            return DriftType.NONE, Severity.NORMAL

        # 检测漂移类型
        drift_type = DriftType.NONE
        severity = Severity.NORMAL
        message = "正常"

        if ewma_value > ucl:
            drift_type = DriftType.POSITIVE
            distance_to_ucl = ewma_value - ucl

            if distance_to_ucl > 2 * (ucl - self.target):
                severity = Severity.CRITICAL
                message = f"严重超限：EWMA={ewma_value:.2f} > UCL={ucl:.2f}"
            else:
                severity = Severity.VIOLATION
                message = f"超出上限：EWMA={ewma_value:.2f} > UCL={ucl:.2f}"

        elif ewma_value < lcl:
            drift_type = DriftType.NEGATIVE
            distance_to_lcl = lcl - ewma_value

            if distance_to_lcl > 2 * (self.target - lcl):
                severity = Severity.CRITICAL
                message = f"严重超限：EWMA={ewma_value:.2f} < LCL={lcl:.2f}"
            else:
                severity = Severity.VIOLATION
                message = f"超出下限：EWMA={ewma_value:.2f} < LCL={lcl:.2f}"

        else:
            # 在控制限内，检查是否接近控制限
            warning_threshold = 0.5  # 50% 的控制限范围

            if ewma_value > ucl - (ucl - self.target) * warning_threshold:
                severity = Severity.WARNING
                message = f"接近上限警告：EWMA={ewma_value:.2f}"
                drift_type = DriftType.POSITIVE
            elif ewma_value < lcl + (self.target - lcl) * warning_threshold:
                severity = Severity.WARNING
                message = f"接近下限警告：EWMA={ewma_value:.2f}"
                drift_type = DriftType.NEGATIVE

        # 记录漂移事件
        if severity != Severity.NORMAL:
            event = DriftEvent(
                timestamp=timestamp,
                value=ewma_value,
                drift_type=drift_type,
                severity=severity,
                distance_to_ucl=ucl - ewma_value if ewma_value > ucl else 0.0,
                distance_to_lcl=ewma_value - lcl if ewma_value < lcl else 0.0,
                message=message
            )
            self.drift_events.append(event)
            self._current_drift_type = drift_type

        return drift_type, severity

    def get_latest_drift(self) -> Optional[DriftEvent]:
        """获取最新的漂移事件"""
        return self.drift_events[-1] if self.drift_events else None

    def get_drift_count(self, severity: Optional[Severity] = None) -> int:
        """
        获取漂移事件数量

        Args:
            severity: 筛选严重程度（可选）

        Returns:
            int: 漂移事件数量
        """
        if severity is None:
            return len(self.drift_events)
        return sum(1 for e in self.drift_events if e.severity == severity)

    def get_drift_series(self) -> List[DriftEvent]:
        """获取所有漂移事件"""
        return self.drift_events.copy()

    def get_current_drift_type(self) -> DriftType:
        """获取当前漂移状态"""
        return self._current_drift_type

    def reset(self):
        """重置检测器"""
        self.ewma_chart.reset()
        self.drift_events = []
        self._current_drift_type = DriftType.NONE

    def is_oscillating(self, window_size: int = 10) -> bool:
        """
        检测是否在振荡（频繁穿越中心线）

        Args:
            window_size: 检验窗口大小

        Returns:
            bool: True 如果检测到振荡
        """
        if len(self.ewma_chart.ewma_values) < window_size:
            return False

        recent = self.ewma_chart.ewma_values[-window_size:]
        target = self.target or np.mean(recent)

        # 统计穿越次数
        crossings = 0
        for i in range(1, len(recent)):
            if (recent[i-1] - target) * (recent[i] - target) < 0:
                crossings += 1

        # 超过 40% 的点穿越中心线视为振荡
        return crossings / len(recent) > 0.4

    def get_violation_rate(self) -> float:
        """
        计算违规率

        Returns:
            float: 违规比例
        """
        if len(self.ewma_chart.ewma_values) == 0:
            return 0.0

        return sum(1 for e in self.drift_events if e.severity.value >= Severity.VIOLATION.value) / len(self.ewma_chart.ewma_values)

    def get_summary(self) -> Dict:
        """
        获取检测摘要

        Returns:
            dict: 摘要信息
        """
        return {
            'total_observations': len(self.ewma_chart.ewma_values),
            'drift_count': self.get_drift_count(),
            'violation_count': self.get_drift_count(Severity.VIOLATION),
            'critical_count': self.get_drift_count(Severity.CRITICAL),
            'violation_rate': self.get_violation_rate(),
            'current_drift_type': self._current_drift_type.value,
            'is_oscillating': self.is_oscillating()
        }