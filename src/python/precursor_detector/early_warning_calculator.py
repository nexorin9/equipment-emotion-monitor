"""
Early Warning Calculator - 前驱预警等级计算器

计算前驱预警等级：正常/关注/警告/紧急
"""

from enum import Enum
from typing import Optional, Dict, List
from dataclasses import dataclass
import numpy as np


class WarningLevel(Enum):
    """预警等级"""
    NORMAL = 0  # 正常
    ATTENTION = 1  # 关注
    WARNING = 2  # 警告
    URGENT = 3  # 紧急


@dataclass
class WarningSignal:
    """预警信号"""
    level: WarningLevel
    score: float  # 0-100
    message: str
    time_to_violation: Optional[int]  # 预计多少分钟后超出控制限
    confidence: float  # 预警置信度
    factors: Dict[str, float]  # 各因子贡献


class EarlyWarningCalculator:
    """前驱预警等级计算器"""

    def __init__(
        self,
        attention_threshold: float = 0.6,  # 关注阈值（距离控制限的比例）
        warning_threshold: float = 0.8,  # 警告阈值
        urgent_threshold: float = 0.9,  # 紧急阈值
        max_lead_time: int = 30  # 最大预警提前时间（分钟）
    ):
        """
        初始化前驱预警等级计算器

        Args:
            attention_threshold: 关注阈值（0-1）
            warning_threshold: 警告阈值（0-1）
            urgent_threshold: 紧急阈值（0-1）
            max_lead_time: 最大预警提前时间（分钟）
        """
        self.attention_threshold = attention_threshold
        self.warning_threshold = warning_threshold
        self.urgent_threshold = urgent_threshold
        self.max_lead_time = max_lead_time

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

    def calculate(
        self,
        current_value: float,
        ewma_value: float,
        trend_strength: float,
        pattern_confidence: float,
        distance_to_limit: float,
        acceleration: Optional[float] = None
    ) -> WarningSignal:
        """
        计算预警等级

        Args:
            current_value: 当前原始值
            ewma_value: 当前 EWMA 值
            trend_strength: 趋势强度 (0-1)
            pattern_confidence: 模式匹配置信度 (0-1)
            distance_to_limit: 到控制限的距离（正值表示远离，负值表示接近）
            acceleration: 加速度（可选）

        Returns:
            WarningSignal: 预警信号
        """
        if self.ucl is None or self.lcl is None or self.target is None:
            return WarningSignal(
                level=WarningLevel.NORMAL,
                score=0.0,
                message="控制限未设置",
                time_to_violation=None,
                confidence=0.0,
                factors={}
            )

        # 计算到控制限的接近程度
        # distance_to_limit > 0 表示远离控制限（安全）
        # distance_to_limit < 0 表示接近控制限（危险）
        limit_range = (self.ucl - self.lcl) / 2
        target_to_ucl = self.ucl - self.target
        target_to_lcl = self.target - self.lcl

        # 计算当前值到最近控制限的距离比例
        if ewma_value > self.target:
            # 向上控制限逼近
            remaining_distance = self.ucl - ewma_value
            normalized_distance = remaining_distance / target_to_ucl if target_to_ucl != 0 else 0
        else:
            # 向下控制限逼近
            remaining_distance = ewma_value - self.lcl
            normalized_distance = remaining_distance / target_to_lcl if target_to_lcl != 0 else 0

        # 反转：越接近控制限，值越小
        proximity_score = 1.0 - normalized_distance if normalized_distance <= 1.0 else 0.0

        # 计算综合评分
        # 权重分配
        proximity_weight = 0.4
        trend_weight = 0.25
        pattern_weight = 0.2
        acceleration_weight = 0.15

        # 归一化加速度
        accel_score = 0.0
        if acceleration is not None:
            # 加速度越大，危险越大
            accel_score = min(1.0, abs(acceleration) / 0.1)  # 假设 0.1 为阈值

        factors = {
            'proximity': proximity_score * proximity_weight,
            'trend': trend_strength * trend_weight,
            'pattern': pattern_confidence * pattern_weight,
            'acceleration': accel_score * acceleration_weight
        }

        total_score = sum(factors.values()) * 100

        # 确定预警等级
        level = WarningLevel.NORMAL
        message = "设备运行正常"

        if total_score >= self.urgent_threshold * 100:
            level = WarningLevel.URGENT
            message = "设备即将超出控制限，请立即关注！"
        elif total_score >= self.warning_threshold * 100:
            level = WarningLevel.WARNING
            message = "设备状态异常，可能超出控制限"
        elif total_score >= self.attention_threshold * 100:
            level = WarningLevel.ATTENTION
            message = "设备状态需要关注"
        elif total_score >= self.attention_threshold * 100 * 0.5:
            message = "设备状态暂时稳定"

        # 计算预计超出时间
        time_to_violation = self._estimate_time_to_violation(
            ewma_value, trend_strength, proximity_score
        )

        # 计算置信度
        confidence = self._calculate_confidence(
            proximity_score, trend_strength, pattern_confidence
        )

        return WarningSignal(
            level=level,
            score=total_score,
            message=message,
            time_to_violation=time_to_violation,
            confidence=confidence,
            factors=factors
        )

    def _estimate_time_to_violation(
        self,
        ewma_value: float,
        trend_strength: float,
        proximity_score: float
    ) -> Optional[int]:
        """
        估算到超出控制限的时间

        Args:
            ewma_value: 当前 EWMA 值
            trend_strength: 趋势强度
            proximity_score: 接近控制限程度

        Returns:
            Optional[int]: 预计分钟数，None 表示不会超出
        """
        if self.ucl is None or self.lcl is None or self.target is None:
            return None

        # 如果当前在控制限内且趋势稳定，不会超出
        if trend_strength < 0.2:
            return None

        # 计算到控制限的距离
        if ewma_value > self.target:
            limit = self.ucl
            remaining = self.ucl - ewma_value
        else:
            limit = self.lcl
            remaining = ewma_value - self.lcl

        if remaining <= 0:
            return 0  # 已经超出

        # 基于趋势强度估算时间
        # 趋势越强，超出越快
        # 接近控制限时，趋势会加速（假设）

        # 简单估算：假设趋势导致单位时间内移动 distance_to_limit * trend_strength
        # 注意：这里简化处理，实际情况可能需要更复杂的模型
        if trend_strength > 0:
            # 每分钟移动的距离（基于趋势强度，假设最大移动速度为 limit_range * 0.1）
            movement_per_minute = remaining * trend_strength * 0.1

            if movement_per_minute > 0:
                estimated_time = int(remaining / movement_per_minute)
                return min(self.max_lead_time, max(1, estimated_time))

        return None

    def _calculate_confidence(
        self,
        proximity_score: float,
        trend_strength: float,
        pattern_confidence: float
    ) -> float:
        """
        计算预警置信度

        Args:
            proximity_score: 接近控制限程度
            trend_strength: 趋势强度
            pattern_confidence: 模式匹配置信度

        Returns:
            float: 置信度 (0-1)
        """
        # 置信度基于多个因素
        # 越接近控制限、趋势越强、模式越确定，置信度越高
        confidence = (
            proximity_score * 0.3 +
            trend_strength * 0.3 +
            pattern_confidence * 0.4
        )

        return min(1.0, confidence)

    def get_warning_threshold_config(self) -> Dict[str, float]:
        """
        获取预警阈值配置

        Returns:
            Dict[str, float]: 阈值配置
        """
        return {
            'attention_threshold': self.attention_threshold,
            'warning_threshold': self.warning_threshold,
            'urgent_threshold': self.urgent_threshold,
            'max_lead_time': float(self.max_lead_time)
        }

    def set_thresholds(
        self,
        attention: Optional[float] = None,
        warning: Optional[float] = None,
        urgent: Optional[float] = None
    ):
        """
        设置预警阈值

        Args:
            attention: 关注阈值
            warning: 警告阈值
            urgent: 紧急阈值
        """
        if attention is not None:
            self.attention_threshold = attention
        if warning is not None:
            self.warning_threshold = warning
        if urgent is not None:
            self.urgent_threshold = urgent

    def calculate_distance_to_limit(self, ewma_value: float) -> float:
        """
        计算到控制限的距离

        Args:
            ewma_value: EWMA 值

        Returns:
            float: 距离（正值=远离，负值=接近）
        """
        if self.ucl is None or self.lcl is None or self.target is None:
            return 0.0

        limit_range = (self.ucl - self.lcl) / 2

        if ewma_value > self.target:
            remaining = self.ucl - ewma_value
        else:
            remaining = ewma_value - self.lcl

        # 归一化到 -1 到 1
        return remaining / limit_range if limit_range != 0 else 0.0