"""
Emotion Index Calculator - 设备心情指数计算器

将 EWMA 漂移程度映射为 0-100 的「心情指数」

心情指数设计：
- 100: 完美状态，设备运行平稳
- 80-99: 正常状态，有轻微波动但在控制限内
- 60-79: 关注状态，接近控制限或有小幅漂移
- 40-59: 警告状态，明显偏离基线
- 20-39: 危险状态，接近或超出控制限
- 0-19: 紧急状态，严重超出控制限
"""

import numpy as np
from typing import Optional, Dict
from enum import Enum


class EmotionLevel(Enum):
    """心情等级"""
    PERFECT = "perfect"
    NORMAL = "normal"
    ATTENTION = "attention"
    WARNING = "warning"
    DANGER = "danger"
    CRITICAL = "critical"


class EmotionIndexCalculator:
    """设备心情指数计算器"""

    # 心情指数等级阈值
    THRESHOLDS = {
        'perfect': 95,
        'normal': 75,
        'attention': 55,
        'warning': 35,
        'danger': 15,
    }

    # 颜色映射（用于大屏展示）
    COLORS = {
        'perfect': '#00FF00',   # 绿色
        'normal': '#7FFF00',    # 黄绿色
        'attention': '#FFFF00', # 黄色
        'warning': '#FF7F00',   # 橙色
        'danger': '#FF0000',    # 红色
        'critical': '#8B0000',  # 深红色
    }

    def __init__(
        self,
        target: float = 100.0,
        upper_limit: float = 120.0,
        lower_limit: float = 80.0,
        critical_upper: float = 130.0,
        critical_lower: float = 70.0
    ):
        """
        初始化心情指数计算器

        Args:
            target: 目标值（正常值）
            upper_limit: 上限值（进入关注状态）
            lower_limit: 下限值（进入关注状态）
            critical_upper: 紧急上限（进入紧急状态）
            critical_lower: 紧急下限（进入紧急状态）
        """
        self.target = target
        self.upper_limit = upper_limit
        self.lower_limit = lower_limit
        self.critical_upper = critical_upper
        self.critical_lower = critical_lower

        # 历史记录
        self.emotion_history: list[float] = []
        self.level_history: list[EmotionLevel] = []

    def calculate(
        self,
        ewma_value: float,
        ucl: Optional[float] = None,
        lcl: Optional[float] = None
    ) -> Dict:
        """
        计算设备心情指数

        Args:
            ewma_value: 当前的 EWMA 值
            ucl: 上控制限（可选）
            lcl: 下控制限（可选）

        Returns:
            dict: 包含 index, level, color, trend 的字典
        """
        # 计算心情指数
        index = self._compute_index(ewma_value)
        level = self._get_level(index)

        # 获取颜色
        color = self.COLORS.get(level.value, '#808080')

        # 计算趋势
        trend = self._compute_trend()

        # 记录历史
        self.emotion_history.append(index)
        self.level_history.append(level)

        return {
            'index': index,
            'level': level.value,
            'color': color,
            'trend': trend,
            'ewma_value': ewma_value,
            'deviation': ewma_value - self.target
        }

    def _compute_index(self, ewma_value: float, ucl: Optional[float] = None, lcl: Optional[float] = None) -> float:
        """
        计算心情指数 (0-100)

        算法：
        - 基于 EWMA 值相对于 target 的偏移
        - 正常波动范围映射到 75-95
        - 接近控制限但未超出映射到 55-75
        - 超出控制限但未达紧急上限/下限制映射到 35-55
        - 严重超限映射到 0-35

        Args:
            ewma_value: 当前的 EWMA 值
            ucl: 上控制限（可选）
            lcl: 下控制限（可选）
        """
        # 计算偏离度（相对于控制限范围）
        if ucl is not None and lcl is not None:
            control_range = ucl - lcl
            deviation = abs(ewma_value - self.target)
            normalized_deviation = deviation / (control_range / 2) if control_range > 0 else 0
        else:
            # 基于预设的上下限计算
            upper_range = self.upper_limit - self.target
            lower_range = self.target - self.lower_limit
            avg_range = (upper_range + lower_range) / 2

            if ewma_value >= self.target:
                deviation = ewma_value - self.target
                normalized_deviation = deviation / upper_range if upper_range > 0 else 0
            else:
                deviation = self.target - ewma_value
                normalized_deviation = deviation / lower_range if lower_range > 0 else 0

        # 指数计算
        if normalized_deviation <= 0.3:
            # 正常波动 (0.3 以内): 80-100
            index = 100 - normalized_deviation * (100 / 0.3) * (100 - 80)
        elif normalized_deviation <= 0.7:
            # 轻度偏离 (0.3-0.7): 60-80
            index = 80 - (normalized_deviation - 0.3) * (80 - 60) / 0.4
        elif normalized_deviation <= 1.0:
            # 中度偏离 (0.7-1.0): 40-60
            index = 60 - (normalized_deviation - 0.7) * (60 - 40) / 0.3
        else:
            # 严重偏离 (>1.0): 0-40
            index = max(0, 40 - (normalized_deviation - 1.0) * 20)

        return max(0, min(100, index))

    def _get_level(self, index: float) -> EmotionLevel:
        """根据心情指数获取等级"""
        if index >= self.THRESHOLDS['perfect']:
            return EmotionLevel.PERFECT
        elif index >= self.THRESHOLDS['normal']:
            return EmotionLevel.NORMAL
        elif index >= self.THRESHOLDS['attention']:
            return EmotionLevel.ATTENTION
        elif index >= self.THRESHOLDS['warning']:
            return EmotionLevel.WARNING
        elif index >= self.THRESHOLDS['danger']:
            return EmotionLevel.DANGER
        else:
            return EmotionLevel.CRITICAL

    def _compute_trend(self) -> str:
        """
        计算心情趋势

        Returns:
            str: 'improving', 'stable', 'worsening'
        """
        if len(self.emotion_history) < 5:
            return 'stable'

        recent = self.emotion_history[-5:]
        if len(recent) < 2:
            return 'stable'

        # 线性回归斜率
        x = np.arange(len(recent))
        y = np.array(recent)

        # 简单计算斜率
        slope = (y[-1] - y[0]) / (len(recent) - 1)

        if slope > 1:
            return 'improving'
        elif slope < -1:
            return 'worsening'
        else:
            return 'stable'

    def get_latest(self) -> Optional[Dict]:
        """获取最新的心情指数状态"""
        if not self.emotion_history:
            return None

        return {
            'index': self.emotion_history[-1],
            'level': self.level_history[-1].value,
            'trend': self._compute_trend()
        }

    def get_average(self, window: Optional[int] = None) -> float:
        """
        获取平均心情指数

        Args:
            window: 窗口大小（可选，默认全部）

        Returns:
            float: 平均心情指数
        """
        if not self.emotion_history:
            return 100.0

        if window is None:
            return float(np.mean(self.emotion_history))

        recent = self.emotion_history[-window:]
        return float(np.mean(recent)) if recent else 100.0

    def get_history(self, window: Optional[int] = None) -> list[float]:
        """
        获取心情指数历史

        Args:
            window: 窗口大小（可选）

        Returns:
            list: 历史记录
        """
        if window is None:
            return self.emotion_history.copy()

        return self.emotion_history[-window:]

    def reset(self):
        """重置计算器"""
        self.emotion_history = []
        self.level_history = []

    @staticmethod
    def get_color_for_level(level: EmotionLevel) -> str:
        """获取等级对应的颜色"""
        return EmotionIndexCalculator.COLORS.get(level.value, '#808080')

    @staticmethod
    def get_description_for_level(level: EmotionLevel) -> str:
        """获取等级对应的中文描述"""
        descriptions = {
            'perfect': '设备状态完美，运行平稳',
            'normal': '设备状态正常，无异常波动',
            'attention': '设备需要注意，存在轻微异常',
            'warning': '设备发出警告，存在明显异常',
            'danger': '设备处于危险状态，需要立即关注',
            'critical': '设备紧急异常，需要立即处理'
        }
        return descriptions.get(level.value, '未知状态')