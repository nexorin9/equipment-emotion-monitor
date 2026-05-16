"""
时序数据缓存
支持滑动窗口的时序数据缓存
"""

from typing import Dict, List, Any, Optional
from collections import deque
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class DataBuffer:
    """时序数据缓存，支持滑动窗口"""

    def __init__(self, max_size: int = 1000, window_seconds: Optional[float] = None):
        """
        初始化数据缓存

        Args:
            max_size: 最大缓存条数
            window_seconds: 可选的滑动窗口时间（秒）
        """
        self.max_size = max_size
        self.window_seconds = window_seconds
        self._buffers: Dict[str, deque] = {}
        self._timestamps: Dict[str, deque] = {}
        self._stats = {
            'added': 0,
            'dropped': 0,
            'evicted': 0
        }

    def add(self, device_id: str, data: Dict[str, Any],
            timestamp: Optional[datetime] = None) -> None:
        """
        添加数据到缓存

        Args:
            device_id: 设备 ID
            data: 数据字典
            timestamp: 时间戳（None 则使用当前时间）
        """
        if device_id not in self._buffers:
            self._buffers[device_id] = deque(maxlen=self.max_size)
            self._timestamps[device_id] = deque(maxlen=self.max_size)

        ts = timestamp or data.get('timestamp') or datetime.now()
        if isinstance(ts, str):
            try:
                ts = datetime.fromisoformat(ts.replace('Z', '+00:00'))
            except ValueError:
                ts = datetime.now()

        self._buffers[device_id].append(data)
        self._timestamps[device_id].append(ts)
        self._stats['added'] += 1

        # 滑动窗口清理
        if self.window_seconds:
            self._evict_old(device_id)

    def _evict_old(self, device_id: str) -> None:
        """清理过期数据"""
        if device_id not in self._timestamps:
            return

        cutoff = datetime.now() - timedelta(seconds=self.window_seconds)
        buf = self._buffers[device_id]
        ts_buf = self._timestamps[device_id]

        while ts_buf and ts_buf[0] < cutoff:
            ts_buf.popleft()
            buf.popleft()
            self._stats['evicted'] += 1

    def get(self, device_id: str, count: Optional[int] = None,
            since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        获取缓存数据

        Args:
            device_id: 设备 ID
            count: 返回条数（None 返回全部）
            since: 返回指定时间之后的数据

        Returns:
            数据列表
        """
        if device_id not in self._buffers:
            return []

        data = list(self._buffers[device_id])
        timestamps = list(self._timestamps[device_id])

        if since:
            filtered = []
            for i, ts in enumerate(timestamps):
                if ts >= since:
                    filtered.append(data[i])
            return filtered

        if count:
            return data[-count:]

        return data

    def get_latest(self, device_id: str) -> Optional[Dict[str, Any]]:
        """
        获取最新数据

        Args:
            device_id: 设备 ID

        Returns:
            最新数据或 None
        """
        if device_id not in self._buffers or not self._buffers[device_id]:
            return None
        return self._buffers[device_id][-1]

    def get_range(self, device_id: str,
                  start: datetime, end: datetime) -> List[Dict[str, Any]]:
        """
        获取指定时间范围的数据

        Args:
            device_id: 设备 ID
            start: 开始时间
            end: 结束时间

        Returns:
            时间范围内的数据
        """
        if device_id not in self._buffers:
            return []

        result = []
        for i, ts in enumerate(self._timestamps[device_id]):
            if start <= ts <= end:
                result.append(self._buffers[device_id][i])
        return result

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self._stats,
            'device_count': len(self._buffers),
            'buffer_sizes': {
                device_id: len(buf)
                for device_id, buf in self._buffers.items()
            }
        }

    def clear(self, device_id: Optional[str] = None) -> None:
        """
        清空缓存

        Args:
            device_id: 设备 ID（None 则清空所有）
        """
        if device_id:
            if device_id in self._buffers:
                self._buffers[device_id].clear()
                self._timestamps[device_id].clear()
        else:
            self._buffers.clear()
            self._timestamps.clear()

    def size(self, device_id: Optional[str] = None) -> int:
        """
        获取缓存大小

        Args:
            device_id: 设备 ID（None 则返回总大小）

        Returns:
            缓存条数
        """
        if device_id:
            return len(self._buffers.get(device_id, []))
        return sum(len(buf) for buf in self._buffers.values())

    def get_all_devices(self) -> List[str]:
        """获取所有设备 ID"""
        return list(self._buffers.keys())

    def calculate_moving_average(self, device_id: str,
                                  field: str, window: int = 10) -> Optional[float]:
        """
        计算移动平均

        Args:
            device_id: 设备 ID
            field: 字段名
            window: 窗口大小

        Returns:
            移动平均值
        """
        data = self.get(device_id, count=window)
        if not data:
            return None

        values = []
        for item in data:
            if field in item:
                try:
                    values.append(float(item[field]))
                except (ValueError, TypeError):
                    pass

        if not values:
            return None
        return sum(values) / len(values)

    def calculate_moving_std(self, device_id: str,
                              field: str, window: int = 10) -> Optional[float]:
        """
        计算移动标准差

        Args:
            device_id: 设备 ID
            field: 字段名
            window: 窗口大小

        Returns:
            移动标准差
        """
        data = self.get(device_id, count=window)
        if not data:
            return None

        values = []
        for item in data:
            if field in item:
                try:
                    values.append(float(item[field]))
                except (ValueError, TypeError):
                    pass

        if len(values) < 2:
            return None

        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance ** 0.5