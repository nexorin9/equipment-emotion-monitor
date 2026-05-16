"""
AlertGenerator - 预警消息生成器

生成规范的预警消息
"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
import json

from .device_monitor import DeviceStatus


@dataclass
class Alert:
    """预警消息"""
    alert_id: str
    device_id: str
    device_type: str
    device_name: str
    level: str
    emotion_index: float
    title: str
    message: str
    timestamp: datetime
    time_to_violation: Optional[int] = None
    precursor_signals: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'alert_id': self.alert_id,
            'device_id': self.device_id,
            'device_type': self.device_type,
            'device_name': self.device_name,
            'level': self.level,
            'emotion_index': self.emotion_index,
            'title': self.title,
            'message': self.message,
            'timestamp': self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else self.timestamp,
            'time_to_violation': self.time_to_violation,
            'precursor_signals': self.precursor_signals,
            'metadata': self.metadata
        }

    def to_json(self) -> str:
        """转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @staticmethod
    def from_device_status(status: DeviceStatus, level_override: Optional[str] = None) -> 'Alert':
        """从设备状态创建预警"""
        level = level_override or status.warning_level
        title, message = Alert._generate_message(
            level=level,
            device_name=status.device_name,
            emotion_index=status.emotion_index,
            time_to_violation=status.time_to_violation,
            warning_message=status.warning_message
        )

        alert_id = f"ALERT-{status.device_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        return Alert(
            alert_id=alert_id,
            device_id=status.device_id,
            device_type=status.device_type,
            device_name=status.device_name,
            level=level,
            emotion_index=status.emotion_index,
            title=title,
            message=message,
            timestamp=status.timestamp,
            time_to_violation=status.time_to_violation,
            precursor_signals=status.precursor_signals
        )

    @staticmethod
    def _generate_message(
        level: str,
        device_name: str,
        emotion_index: float,
        time_to_violation: Optional[int],
        warning_message: str
    ) -> tuple:
        """生成预警标题和消息"""
        level_text = {
            'NORMAL': '正常',
            'ATTENTION': '关注',
            'WARNING': '警告',
            'URGENT': '紧急'
        }.get(level.upper(), '未知')

        if level == 'NORMAL':
            title = f"【正常】{device_name}"
            message = f"{device_name}设备运行正常，心情指数 {emotion_index:.0f}，无需处理。"
        elif level == 'ATTENTION':
            title = f"【关注】{device_name}"
            message = f"{device_name}设备需要关注，心情指数 {emotion_index:.0f}，建议检查设备状态。"
            if time_to_violation:
                message += f"预计 {time_to_violation} 分钟后可能需要处理。"
        elif level == 'WARNING':
            title = f"【警告】{device_name}"
            message = f"{device_name}设备状态异常，心情指数 {emotion_index:.0f}，请及时检查！"
            if warning_message:
                message += f" 原因：{warning_message}"
            if time_to_violation:
                message += f" 预计 {time_to_violation} 分钟后可能超出控制限。"
        else:  # URGENT
            title = f"【紧急】{device_name}"
            message = f"{device_name}设备急需处理，心情指数 {emotion_index:.0f}，请立即检查！"
            if warning_message:
                message += f" 原因：{warning_message}"
            if time_to_violation:
                message += f" 预计 {time_to_violation} 分钟后将超出控制限！"

        return title, message


class AlertGenerator:
    """预警消息生成器"""

    # 预警级别常量
    LEVEL_NORMAL = "NORMAL"
    LEVEL_ATTENTION = "ATTENTION"
    LEVEL_WARNING = "WARNING"
    LEVEL_URGENT = "URGENT"

    def __init__(self, include_metadata: bool = True):
        """
        初始化预警生成器

        Args:
            include_metadata: 是否包含元数据
        """
        self.include_metadata = include_metadata

    def generate(self, status: DeviceStatus) -> Alert:
        """
        生成预警消息

        Args:
            status: 设备状态

        Returns:
            Alert: 预警消息
        """
        return Alert.from_device_status(status)

    def generate_batch(self, statuses: List[DeviceStatus]) -> List[Alert]:
        """
        批量生成预警消息

        Args:
            statuses: 设备状态列表

        Returns:
            List[Alert]: 预警消息列表
        """
        return [self.generate(status) for status in statuses]

    def generate_critical_alerts(
        self,
        statuses: List[DeviceStatus],
        min_level: str = "WARNING"
    ) -> List[Alert]:
        """
        生成临界设备预警

        Args:
            statuses: 设备状态列表
            min_level: 最小预警级别

        Returns:
            List[Alert]: 临界设备预警列表
        """
        level_priority = {
            'NORMAL': 0,
            'ATTENTION': 1,
            'WARNING': 2,
            'URGENT': 3
        }
        min_priority = level_priority.get(min_level, 0)

        critical = [
            status for status in statuses
            if level_priority.get(status.warning_level, 0) >= min_priority
        ]

        return self.generate_batch(critical)

    def create_heartbeat_alert(self) -> Dict[str, Any]:
        """
        创建心跳消息

        Returns:
            Dict: 心跳消息
        """
        return {
            'type': 'heartbeat',
            'timestamp': datetime.now().isoformat(),
            'server_time': datetime.now().isoformat()
        }

    def create_status_summary(self, statuses: List[DeviceStatus]) -> Dict[str, Any]:
        """
        创建状态摘要消息

        Args:
            statuses: 设备状态列表

        Returns:
            Dict: 状态摘要
        """
        level_counts = {
            'NORMAL': 0,
            'ATTENTION': 0,
            'WARNING': 0,
            'URGENT': 0
        }

        total_emotion = 0.0

        for status in statuses:
            level_counts[status.warning_level] = level_counts.get(status.warning_level, 0) + 1
            total_emotion += status.emotion_index

        avg_emotion = total_emotion / len(statuses) if statuses else 0.0

        return {
            'type': 'status_summary',
            'timestamp': datetime.now().isoformat(),
            'device_count': len(statuses),
            'level_counts': level_counts,
            'average_emotion_index': round(avg_emotion, 2),
            'critical_count': level_counts.get('WARNING', 0) + level_counts.get('URGENT', 0)
        }