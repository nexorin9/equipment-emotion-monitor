"""
DeviceMonitor - 单设备监控器

负责单个设备的监控逻辑
"""

from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass
from datetime import datetime

import sys
import os

# Add parent directory to path for sibling package imports
_parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from ewma_engine.ewma_chart import EWMAChart
from ewma_engine.control_limit import ControlLimitCalculator
from ewma_engine.emotion_index import EmotionIndexCalculator as BaseEmotionIndexCalculator
from precursor_detector.precursor_detector import PrecursorDetector, PrecursorResult


@dataclass
class DeviceStatus:
    """设备状态"""
    device_id: str
    device_type: str
    device_name: str
    timestamp: datetime
    current_value: float
    ewma_value: float
    emotion_index: float
    warning_level: str
    warning_message: str
    trend: str
    pattern: str
    distance_to_limit: float
    time_to_violation: Optional[int]
    precursor_signals: list


class DeviceMonitor:
    """单设备监控器"""

    # 设备类型到默认配置的映射
    DEVICE_DEFAULTS = {
        'infusion_pump': {
            'target': 50.0,
            'sigma': 5.0,
            'lambda_': 0.3,
            'k': 3.0,
            'name': '输液泵'
        },
        'monitor': {
            'target': 75.0,
            'sigma': 8.0,
            'lambda_': 0.3,
            'k': 3.0,
            'name': '监护仪'
        },
        'anesthesia_machine': {
            'target': 60.0,
            'sigma': 6.0,
            'lambda_': 0.3,
            'k': 3.0,
            'name': '麻醉机'
        }
    }

    def __init__(
        self,
        device_id: str,
        device_type: str,
        device_name: Optional[str] = None,
        target: Optional[float] = None,
        sigma: Optional[float] = None,
        lambda_: float = 0.3,
        k: float = 3.0,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化设备监控器

        Args:
            device_id: 设备ID
            device_type: 设备类型
            device_name: 设备名称（可选）
            target: 目标值（可选）
            sigma: 标准差（可选）
            lambda_: EWMA 平滑系数
            k: 控制限系数
            config: 自定义配置（可选）
        """
        self.device_id = device_id
        self.device_type = device_type

        # 获取默认值
        defaults = self.DEVICE_DEFAULTS.get(device_type, self.DEVICE_DEFAULTS['monitor'])
        self.device_name = device_name or defaults.get('name', device_type)
        self.target = target if target is not None else defaults.get('target', 50.0)
        self.sigma = sigma if sigma is not None else defaults.get('sigma', 5.0)
        self.lambda_ = lambda_
        self.k = k

        # 应用自定义配置
        if config:
            self.target = config.get('target', self.target)
            self.sigma = config.get('sigma', self.sigma)
            self.lambda_ = config.get('lambda_', self.lambda_)
            self.k = config.get('k', self.k)
            self.device_name = config.get('name', self.device_name)

        # 初始化组件
        self.precursor_detector = PrecursorDetector(
            device_id=device_id,
            lambda_=self.lambda_,
            target=self.target,
            sigma=self.sigma,
            k=self.k
        )

        # 状态
        self._last_status: Optional[DeviceStatus] = None
        self._alert_callbacks: list = []

    def process_value(self, value: float, timestamp: Optional[datetime] = None) -> DeviceStatus:
        """
        处理设备数据值

        Args:
            value: 设备数据值
            timestamp: 时间戳（可选）

        Returns:
            DeviceStatus: 设备状态
        """
        if timestamp is None:
            timestamp = datetime.now()

        # 执行前驱检测
        result = self.precursor_detector.detect(value, timestamp)

        # 计算心情指数
        base_emotion_calc = BaseEmotionIndexCalculator(target=self.target)
        ucl = self.precursor_detector.control_limit_calc.get_ucl()
        lcl = self.precursor_detector.control_limit_calc.get_lcl()
        if ucl is not None and lcl is not None:
            emotion_result = base_emotion_calc.calculate(
                ewma_value=result.ewma_value,
                ucl=ucl,
                lcl=lcl
            )
            emotion_index = emotion_result.get('index', 75.0)
        else:
            emotion_index = base_emotion_calc.calculate(ewma_value=result.ewma_value).get('index', 75.0)

        # 构建状态
        status = DeviceStatus(
            device_id=self.device_id,
            device_type=self.device_type,
            device_name=self.device_name,
            timestamp=timestamp,
            current_value=result.current_value,
            ewma_value=result.ewma_value,
            emotion_index=emotion_index,
            warning_level=result.warning_signal.level.name if hasattr(result.warning_signal.level, 'name') else str(result.warning_signal.level),
            warning_message=result.warning_signal.message or '',
            trend=result.trend_direction.value if hasattr(result.trend_direction, 'value') else str(result.trend_direction),
            pattern=result.pattern_match.pattern_type.value if hasattr(result.pattern_match.pattern_type, 'value') else str(result.pattern_match.pattern_type),
            distance_to_limit=result.distance_to_limit,
            time_to_violation=result.warning_signal.time_to_violation,
            precursor_signals=self._collect_precursor_signals(result)
        )

        self._last_status = status

        # 检查是否需要触发预警回调
        if status.warning_level in ['ATTENTION', 'WARNING', 'URGENT']:
            self._trigger_alert_callbacks(status)

        return status

    def _collect_precursor_signals(self, result: PrecursorResult) -> list:
        """收集前驱信号"""
        signals = []

        # 趋势信号
        if result.trend_direction.value != 'stable':
            signals.append({
                'type': 'trend',
                'direction': result.trend_direction.value,
                'strength': result.trend_strength
            })

        # 模式信号
        if result.pattern_match.pattern_type.value != 'none':
            signals.append({
                'type': 'pattern',
                'pattern': result.pattern_match.pattern_type.value,
                'confidence': result.pattern_match.confidence
            })

        # 加速信号
        if result.acceleration is not None and abs(result.acceleration) > 0.1:
            signals.append({
                'type': 'acceleration',
                'value': result.acceleration
            })

        return signals

    def _trigger_alert_callbacks(self, status: DeviceStatus):
        """触发预警回调"""
        for callback in self._alert_callbacks:
            try:
                callback(status)
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"预警回调执行失败: {e}")

    def register_alert_callback(self, callback: Callable[[DeviceStatus], None]):
        """注册预警回调"""
        self._alert_callbacks.append(callback)

    def get_last_status(self) -> Optional[DeviceStatus]:
        """获取最后状态"""
        return self._last_status

    def get_summary(self) -> Dict[str, Any]:
        """获取监控摘要"""
        detector_summary = self.precursor_detector.get_summary()

        return {
            'device_id': self.device_id,
            'device_type': self.device_type,
            'device_name': self.device_name,
            'target': self.target,
            'sigma': self.sigma,
            'lambda_': self.lambda_,
            'is_pre_critical': detector_summary.get('is_pre_critical', False),
            'current_warning_level': detector_summary.get('current_warning_level', 'NORMAL'),
            'time_to_violation': detector_summary.get('time_to_violation'),
            'total_observations': detector_summary.get('total_observations', 0)
        }

    def reset(self):
        """重置监控器"""
        self.precursor_detector.reset()
        self._last_status = None

    def set_baseline(self, target: float, sigma: float):
        """
        设置新的基线

        Args:
            target: 目标值
            sigma: 标准差
        """
        self.target = target
        self.sigma = sigma
        self.precursor_detector.set_baseline(target, sigma)