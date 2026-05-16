"""
EmotionIndexCalculator - 设备心情指数计算器

将 EWMA 值和设备状态映射为 0-100 的心情指数
"""

from typing import Optional
from enum import Enum


class WarningLevel(Enum):
    """预警级别枚举"""
    NORMAL = "normal"
    ATTENTION = "attention"
    WARNING = "warning"
    URGENT = "urgent"


class EmotionIndexCalculator:
    """设备心情指数计算器

    将设备运行数据映射为 0-100 的心情指数：
    - 100: 设备运行完美，心情舒畅
    - 80-99: 正常运行，轻微波动
    - 60-79: 正常但需要关注
    - 40-59: 需要检查
    - 20-39: 警告状态
    - 0-19: 紧急状态
    """

    def __init__(
        self,
        target: float,
        ucl: Optional[float] = None,
        lcl: Optional[float] = None,
        good_range: float = 1.5,
        warning_range: float = 2.5
    ):
        """
        初始化心情指数计算器

        Args:
            target: 目标值/中心线
            ucl: 上控制限
            lcl: 下控制限
            good_range: 正常波动范围（以标准差为单位）
            warning_range: 警告范围（以标准差为单位）
        """
        self.target = target
        self.ucl = ucl
        self.lcl = lcl
        self.good_range = good_range
        self.warning_range = warning_range

    def calculate_emotion_index(
        self,
        ewma_value: float,
        raw_value: Optional[float] = None,
        warning_level: Optional[str] = None
    ) -> float:
        """
        计算设备心情指数

        Args:
            ewma_value: 当前的 EWMA 值
            raw_value: 原始值（可选）
            warning_level: 预警级别（可选）

        Returns:
            float: 心情指数 (0-100)
        """
        if warning_level:
            return self._calculate_from_warning_level(warning_level)

        return self._calculate_from_ewma(ewma_value, raw_value)

    def _calculate_from_warning_level(self, warning_level: str) -> float:
        """根据预警级别计算心情指数"""
        level_scores = {
            'NORMAL': 95,
            'NORMAL': 90,
            'ATTENTION': 65,
            'attention': 65,
            'WARNING': 40,
            'warning': 40,
            'URGENT': 15,
            'urgent': 15
        }
        return level_scores.get(warning_level.upper(), 50.0)

    def _calculate_from_ewma(self, ewma_value: float, raw_value: Optional[float] = None) -> float:
        """根据 EWMA 值计算心情指数"""
        if self.ucl is None or self.lcl is None:
            return self._calculate_without_limits(ewma_value)

        # 计算到控制限的距离
        center = (self.ucl + self.lcl) / 2
        range_ = (self.ucl - self.lcl) / 2

        if range_ == 0:
            return 50.0

        # 标准化偏移（0 = 中心, 1 = 控制限边缘）
        deviation = abs(ewma_value - center) / range_

        # 心情指数计算
        if deviation <= self.good_range:
            # 在正常范围内，心情愉快
            base_score = 90.0
            extra = (self.good_range - deviation) / self.good_range * 10.0
            return min(100.0, base_score + extra)
        elif deviation <= self.warning_range:
            # 超出正常范围，需要关注
            score_range = 90.0 - 50.0
            deviation_in_range = deviation - self.good_range
            range_size = self.warning_range - self.good_range
            score = 90.0 - (deviation_in_range / range_size) * score_range
            return max(50.0, score)
        else:
            # 接近或超出控制限，心情不好
            score_range = 50.0 - 0.0
            deviation_in_range = deviation - self.warning_range
            max_deviation = self.warning_range * 2  # 假设最大偏移是 warning_range 的两倍
            score = 50.0 - (deviation_in_range / max_deviation) * score_range
            return max(0.0, min(50.0, score))

    def _calculate_without_limits(self, ewma_value: float) -> float:
        """在无法计算范围时的降级计算"""
        if self.target == 0:
            return 50.0

        deviation = abs(ewma_value - self.target) / abs(self.target)

        if deviation <= 0.05:
            return 95.0
        elif deviation <= 0.10:
            return 80.0
        elif deviation <= 0.20:
            return 65.0
        elif deviation <= 0.35:
            return 50.0
        elif deviation <= 0.50:
            return 35.0
        else:
            return 20.0

    def calculate_batch(self, ewma_values: list, raw_values: Optional[list] = None) -> list:
        """
        批量计算心情指数

        Args:
            ewma_values: EWMA 值列表
            raw_values: 原始值列表（可选）

        Returns:
            List[float]: 心情指数列表
        """
        results = []
        for i, ewma in enumerate(ewma_values):
            raw = raw_values[i] if raw_values and i < len(raw_values) else None
            results.append(self.calculate_emotion_index(ewma, raw))
        return results

    @staticmethod
    def get_emotion_description(emotion_index: float) -> str:
        """
        获取心情描述

        Args:
            emotion_index: 心情指数

        Returns:
            str: 心情描述
        """
        if emotion_index >= 95:
            return "设备运行完美，心情舒畅"
        elif emotion_index >= 80:
            return "设备运行正常，心情愉悦"
        elif emotion_index >= 60:
            return "设备运行平稳，稍有波动"
        elif emotion_index >= 40:
            return "设备需要关注，请检查"
        elif emotion_index >= 20:
            return "设备状态异常，请尽快处理"
        else:
            return "设备紧急，请立即处理"

    @staticmethod
    def get_emotion_emoji(emotion_index: float) -> str:
        """
        获取心情 Emoji

        Args:
            emotion_index: 心情指数

        Returns:
            str: 心情 Emoji
        """
        if emotion_index >= 95:
            return "😄"
        elif emotion_index >= 80:
            return "🙂"
        elif emotion_index >= 60:
            return "😐"
        elif emotion_index >= 40:
            return "😟"
        elif emotion_index >= 20:
            return "😰"
        else:
            return "😱"

    @staticmethod
    def get_emotion_color(emotion_index: float) -> str:
        """
        获取心情对应的颜色

        Args:
            emotion_index: 心情指数

        Returns:
            str: 十六进制颜色代码
        """
        if emotion_index >= 80:
            return "#4CAF50"  # 绿色
        elif emotion_index >= 60:
            return "#8BC34A"  # 浅绿
        elif emotion_index >= 40:
            return "#FF9800"  # 橙色
        elif emotion_index >= 20:
            return "#FF5722"  # 深橙
        else:
            return "#F44336"  # 红色