"""
Precursor Detector - 前驱特征检测主类

综合 EWMA + 趋势 + 模式匹配，检测前驱预警信号
"""

from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import yaml
import json

import sys
import os

# Add parent directory to path for absolute-style imports within package
_package_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _package_dir not in sys.path:
    sys.path.insert(0, _package_dir)

# Import from same package using absolute import style
from precursor_detector.trend_analyzer import TrendAnalyzer, TrendDirection
from precursor_detector.pattern_matcher import PrecursorPatternMatcher, PatternType, PatternMatch
from precursor_detector.early_warning_calculator import (
    EarlyWarningCalculator,
    WarningLevel,
    WarningSignal
)
from ewma_engine.ewma_chart import EWMAChart
from ewma_engine.control_limit import ControlLimitCalculator
from ewma_engine.control_limit import ControlLimitCalculator


@dataclass
class PrecursorResult:
    """前驱检测结果"""
    device_id: str
    timestamp: datetime
    current_value: float
    ewma_value: float
    trend_direction: TrendDirection
    trend_strength: float
    pattern_match: PatternMatch
    warning_signal: WarningSignal
    distance_to_limit: float
    acceleration: Optional[float] = None


class PrecursorDetector:
    """前驱特征检测器"""

    def __init__(
        self,
        device_id: str,
        lambda_: float = 0.3,
        target: Optional[float] = None,
        sigma: Optional[float] = None,
        k: float = 3.0
    ):
        """
        初始化前驱检测器

        Args:
            device_id: 设备ID
            lambda_: EWMA 平滑系数
            target: 目标值
            sigma: 标准差
            k: 控制限系数
        """
        self.device_id = device_id
        self.lambda_ = lambda_
        self.k = k  # Store control limit factor for use in set_baseline

        # 初始化组件
        self.ewma_chart = EWMAChart(lambda_=lambda_, target=target)
        self.control_limit_calc = ControlLimitCalculator(lambda_=lambda_, sigma=sigma)
        self.trend_analyzer = TrendAnalyzer(window_size=5)
        self.pattern_matcher = PrecursorPatternMatcher()
        self.warning_calculator = EarlyWarningCalculator()

        # 设置基线
        if target is not None and sigma is not None:
            self.set_baseline(target, sigma)

        # 检测历史
        self.history: List[PrecursorResult] = []

        # 当前预警等级
        self.current_warning_level = WarningLevel.NORMAL

    def set_baseline(self, target: float, sigma: float):
        """
        设置基线参数

        Args:
            target: 目标值
            sigma: 标准差
        """
        self.control_limit_calc.sigma = sigma
        self.control_limit_calc.compute_steady_state_limits(target=target, k=self.k)

        ucl = self.control_limit_calc.get_ucl()
        lcl = self.control_limit_calc.get_lcl()

        if ucl is not None and lcl is not None:
            self.pattern_matcher.set_control_limits(target, ucl, lcl)
            self.warning_calculator.set_control_limits(target, ucl, lcl)

    def detect(self, value: float, timestamp: Optional[datetime] = None) -> PrecursorResult:
        """
        执行前驱检测

        Args:
            value: 新的观测值
            timestamp: 时间戳（可选）

        Returns:
            PrecursorResult: 前驱检测结果
        """
        if timestamp is None:
            timestamp = datetime.now()

        # 更新 EWMA
        ewma_value = self.ewma_chart.update(value)

        # 分析趋势
        trend_direction = self.trend_analyzer.update(value)
        trend_strength = self.trend_analyzer.get_trend_strength()
        acceleration = self.trend_analyzer.get_acceleration()

        # 模式匹配
        pattern_match = self.pattern_matcher.update(value)

        # 计算到控制限的距离
        distance_to_limit = self.warning_calculator.calculate_distance_to_limit(ewma_value)

        # 计算预警
        warning_signal = self.warning_calculator.calculate(
            current_value=value,
            ewma_value=ewma_value,
            trend_strength=trend_strength,
            pattern_confidence=pattern_match.confidence,
            distance_to_limit=distance_to_limit,
            acceleration=acceleration
        )

        # 更新当前预警等级
        self.current_warning_level = warning_signal.level

        # 创建结果
        result = PrecursorResult(
            device_id=self.device_id,
            timestamp=timestamp,
            current_value=value,
            ewma_value=ewma_value,
            trend_direction=trend_direction,
            trend_strength=trend_strength,
            pattern_match=pattern_match,
            warning_signal=warning_signal,
            distance_to_limit=distance_to_limit,
            acceleration=acceleration
        )

        self.history.append(result)

        # 保持历史长度
        max_history = 1000
        if len(self.history) > max_history:
            self.history = self.history[-max_history:]

        return result

    def get_current_status(self) -> Dict:
        """
        获取当前状态摘要

        Returns:
            Dict: 状态摘要
        """
        if not self.history:
            return {
                'device_id': self.device_id,
                'status': 'no_data',
                'warning_level': 'NORMAL'
            }

        latest = self.history[-1]

        return {
            'device_id': self.device_id,
            'current_value': latest.current_value,
            'ewma_value': latest.ewma_value,
            'warning_level': latest.warning_signal.level.name,
            'warning_score': latest.warning_signal.score,
            'time_to_violation': latest.warning_signal.time_to_violation,
            'trend': latest.trend_direction.value,
            'pattern': latest.pattern_match.pattern_type.value,
            'message': latest.warning_signal.message
        }

    def get_warning_history(self, level: Optional[WarningLevel] = None) -> List[WarningSignal]:
        """
        获取预警历史

        Args:
            level: 筛选预警等级（可选）

        Returns:
            List[WarningSignal]: 预警信号列表
        """
        if level is None:
            return [r.warning_signal for r in self.history]

        return [
            r.warning_signal for r in self.history
            if r.warning_signal.level == level
        ]

    def is_pre_critical(self) -> bool:
        """
        检查是否处于即将超出控制限的状态

        Returns:
            bool: True 如果处于前驱预警状态
        """
        return self.current_warning_level in [
            WarningLevel.ATTENTION,
            WarningLevel.WARNING,
            WarningLevel.URGENT
        ]

    def get_time_to_violation(self) -> Optional[int]:
        """
        获取预计超出控制限的时间

        Returns:
            Optional[int]: 分钟数，None 表示不会超出
        """
        if self.history:
            return self.history[-1].warning_signal.time_to_violation
        return None

    def predict_values(self, n: int = 3) -> List[float]:
        """
        预测未来 n 个值

        Args:
            n: 预测数量

        Returns:
            List[float]: 预测值列表
        """
        return self.trend_analyzer.predict_next_values(n)

    def reset(self):
        """重置检测器"""
        self.ewma_chart.reset()
        self.trend_analyzer.reset()
        self.pattern_matcher.reset()
        self.history = []
        self.current_warning_level = WarningLevel.NORMAL

    def save_config(self, filepath: str):
        """
        保存配置到文件

        Args:
            filepath: 配置文件路径
        """
        config = {
            'device_id': self.device_id,
            'lambda_': self.lambda_,
            'warning_thresholds': self.warning_calculator.get_warning_threshold_config()
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            if filepath.endswith('.yaml') or filepath.endswith('.yml'):
                yaml.dump(config, f, allow_unicode=True)
            else:
                json.dump(config, f, ensure_ascii=False, indent=2)

    def load_config(self, filepath: str):
        """
        从文件加载配置

        Args:
            filepath: 配置文件路径
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            if filepath.endswith('.yaml') or filepath.endswith('.yml'):
                config = yaml.safe_load(f)
            else:
                config = json.load(f)

        self.device_id = config.get('device_id', self.device_id)
        self.lambda_ = config.get('lambda_', self.lambda_)

        thresholds = config.get('warning_thresholds', {})
        if thresholds:
            self.warning_calculator.set_thresholds(
                attention=thresholds.get('attention_threshold'),
                warning=thresholds.get('warning_threshold'),
                urgent=thresholds.get('urgent_threshold')
            )

    def get_summary(self) -> Dict:
        """
        获取检测摘要

        Returns:
            Dict: 摘要信息
        """
        if not self.history:
            return {
                'device_id': self.device_id,
                'total_observations': 0,
                'current_warning_level': 'NORMAL'
            }

        warning_counts = {
            'NORMAL': 0,
            'ATTENTION': 0,
            'WARNING': 0,
            'URGENT': 0
        }

        for result in self.history:
            level_name = result.warning_signal.level.name
            warning_counts[level_name] += 1

        return {
            'device_id': self.device_id,
            'total_observations': len(self.history),
            'warning_counts': warning_counts,
            'current_warning_level': self.current_warning_level.name,
            'is_pre_critical': self.is_pre_critical(),
            'time_to_violation': self.get_time_to_violation()
        }