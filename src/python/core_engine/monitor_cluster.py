"""
MonitorCluster - 多设备集群监控

管理多个设备监控器
"""

from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from datetime import datetime
import logging

from .device_monitor import DeviceMonitor, DeviceStatus

logger = logging.getLogger(__name__)


@dataclass
class ClusterSummary:
    """集群摘要"""
    total_devices: int
    normal_count: int
    attention_count: int
    warning_count: int
    urgent_count: int
    critical_devices: List[Dict[str, Any]]
    average_emotion_index: float
    timestamp: datetime


class MonitorCluster:
    """多设备集群监控器"""

    def __init__(self, cluster_id: str = "default"):
        """
        初始化集群监控器

        Args:
            cluster_id: 集群ID
        """
        self.cluster_id = cluster_id
        self._monitors: Dict[str, DeviceMonitor] = {}
        self._alert_callbacks: List[Callable[[DeviceStatus], None]] = []
        self._global_alert_callbacks: List[Callable[[DeviceStatus, List[DeviceStatus]], None]] = []

    def add_monitor(self, monitor: DeviceMonitor) -> None:
        """
        添加设备监控器

        Args:
            monitor: DeviceMonitor 实例
        """
        self._monitors[monitor.device_id] = monitor
        monitor.register_alert_callback(self._on_device_alert)
        logger.info(f"添加设备监控器: {monitor.device_id} ({monitor.device_name})")

    def remove_monitor(self, device_id: str) -> bool:
        """
        移除设备监控器

        Args:
            device_id: 设备ID

        Returns:
            bool: 是否成功移除
        """
        if device_id in self._monitors:
            del self._monitors[device_id]
            logger.info(f"移除设备监控器: {device_id}")
            return True
        return False

    def get_monitor(self, device_id: str) -> Optional[DeviceMonitor]:
        """
        获取设备监控器

        Args:
            device_id: 设备ID

        Returns:
            DeviceMonitor 或 None
        """
        return self._monitors.get(device_id)

    def process_device_value(
        self,
        device_id: str,
        value: float,
        timestamp: Optional[datetime] = None
    ) -> Optional[DeviceStatus]:
        """
        处理设备数据值

        Args:
            device_id: 设备ID
            value: 设备数据值
            timestamp: 时间戳（可选）

        Returns:
            DeviceStatus 或 None
        """
        monitor = self._monitors.get(device_id)
        if monitor is None:
            logger.warning(f"未找到设备监控器: {device_id}")
            return None

        return monitor.process_value(value, timestamp)

    def get_all_statuses(self) -> List[DeviceStatus]:
        """
        获取所有设备状态

        Returns:
            List[DeviceStatus]: 设备状态列表
        """
        statuses = []
        for monitor in self._monitors.values():
            status = monitor.get_last_status()
            if status:
                statuses.append(status)
        return statuses

    def get_summary(self) -> ClusterSummary:
        """
        获取集群摘要

        Returns:
            ClusterSummary: 集群摘要
        """
        statuses = self.get_all_statuses()

        normal_count = 0
        attention_count = 0
        warning_count = 0
        urgent_count = 0
        critical_devices = []
        total_emotion = 0.0

        for status in statuses:
            level = status.warning_level
            total_emotion += status.emotion_index

            if level == 'NORMAL':
                normal_count += 1
            elif level == 'ATTENTION':
                attention_count += 1
            elif level == 'WARNING':
                warning_count += 1
            elif level == 'URGENT':
                urgent_count += 1

            if level in ['WARNING', 'URGENT']:
                critical_devices.append({
                    'device_id': status.device_id,
                    'device_name': status.device_name,
                    'warning_level': level,
                    'warning_message': status.warning_message,
                    'emotion_index': status.emotion_index,
                    'time_to_violation': status.time_to_violation
                })

        avg_emotion = total_emotion / len(statuses) if statuses else 0.0

        return ClusterSummary(
            total_devices=len(self._monitors),
            normal_count=normal_count,
            attention_count=attention_count,
            warning_count=warning_count,
            urgent_count=urgent_count,
            critical_devices=critical_devices,
            average_emotion_index=avg_emotion,
            timestamp=datetime.now()
        )

    def get_critical_devices(self, min_level: str = 'WARNING') -> List[DeviceStatus]:
        """
        获取临界设备列表

        Args:
            min_level: 最小预警级别（ATTENTION/WARNING/URGENT）

        Returns:
            List[DeviceStatus]: 临界设备列表
        """
        level_priority = {'ATTENTION': 0, 'WARNING': 1, 'URGENT': 2}
        min_priority = level_priority.get(min_level, 0)

        critical = []
        for status in self.get_all_statuses():
            priority = level_priority.get(status.warning_level, -1)
            if priority >= min_priority:
                critical.append(status)

        return sorted(critical, key=lambda s: level_priority.get(s.warning_level, 0), reverse=True)

    def get_devices_by_type(self, device_type: str) -> List[DeviceMonitor]:
        """
        按类型获取设备监控器

        Args:
            device_type: 设备类型

        Returns:
            List[DeviceMonitor]: 设备监控器列表
        """
        return [m for m in self._monitors.values() if m.device_type == device_type]

    def register_alert_callback(self, callback: Callable[[DeviceStatus], None]):
        """注册单个设备预警回调"""
        self._alert_callbacks.append(callback)

    def register_global_alert_callback(
        self,
        callback: Callable[[DeviceStatus, List[DeviceStatus]], None]
    ):
        """
        注册全局预警回调

        全局回调会在设备预警时被调用，并传入该设备状态和所有设备状态列表

        Args:
            callback: 回调函数
        """
        self._global_alert_callbacks.append(callback)

    def _on_device_alert(self, status: DeviceStatus):
        """设备预警回调"""
        # 调用单个设备回调
        for callback in self._alert_callbacks:
            try:
                callback(status)
            except Exception as e:
                logger.error(f"设备预警回调执行失败: {e}")

        # 调用全局回调
        all_statuses = self.get_all_statuses()
        for callback in self._global_alert_callbacks:
            try:
                callback(status, all_statuses)
            except Exception as e:
                logger.error(f"全局预警回调执行失败: {e}")

    def get_statistics(self) -> Dict[str, Any]:
        """
        获取集群统计信息

        Returns:
            Dict: 统计信息
        """
        summary = self.get_summary()

        return {
            'cluster_id': self.cluster_id,
            'total_devices': summary.total_devices,
            'device_count': {
                'total': summary.total_devices,
                'normal': summary.normal_count,
                'attention': summary.attention_count,
                'warning': summary.warning_count,
                'urgent': summary.urgent_count
            },
            'average_emotion_index': round(summary.average_emotion_index, 2),
            'critical_device_count': len(summary.critical_devices),
            'monitored_device_types': list(set(m.device_type for m in self._monitors.values()))
        }

    def list_devices(self) -> List[Dict[str, Any]]:
        """
        列出所有设备信息

        Returns:
            List[Dict]: 设备信息列表
        """
        return [
            {
                'device_id': monitor.device_id,
                'device_type': monitor.device_type,
                'device_name': monitor.device_name,
                'target': monitor.target,
                'sigma': monitor.sigma,
                'is_online': monitor.get_last_status() is not None
            }
            for monitor in self._monitors.values()
        ]

    def __len__(self) -> int:
        """获取监控设备数量"""
        return len(self._monitors)

    def __contains__(self, device_id: str) -> bool:
        """检查设备是否在集群中"""
        return device_id in self._monitors