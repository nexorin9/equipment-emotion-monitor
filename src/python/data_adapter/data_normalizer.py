"""
数据标准化器
统一不同数据源的字段格式
"""

from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DataNormalizer:
    """统一不同数据源的字段格式"""

    # 标准字段映射
    STANDARD_FIELDS = {
        'device_id': ['device_id', 'deviceId', 'id', 'equipment_id', 'equipmentId'],
        'timestamp': ['timestamp', 'time', 'datetime', 'dateTime', 'ts', 'created_at'],
        'value': ['value', 'reading', 'measurement', 'data_value', 'dataValue'],
        'status': ['status', 'state', 'device_status', 'deviceStatus'],
        'device_type': ['device_type', 'deviceType', 'type', 'device_type_code']
    }

    def __init__(self, custom_mapping: Optional[Dict[str, str]] = None):
        """
        初始化数据标准化器

        Args:
            custom_mapping: 自定义字段映射
        """
        self.custom_mapping = custom_mapping or {}
        self._field_cache: Dict[str, Dict[str, str]] = {}
        self._stats = {
            'normalized': 0,
            'errors': 0,
            'missing_fields': set()
        }

    def normalize(self, data: Dict[str, Any], source: str = 'default') -> Dict[str, Any]:
        """
        标准化单条数据

        Args:
            data: 原始数据
            source: 数据源标识

        Returns:
            标准化后的数据
        """
        try:
            normalized = {}

            # 首先应用自定义映射
            for key, value in data.items():
                mapped_key = self.custom_mapping.get(key, key)
                normalized[mapped_key] = value

            # 然后应用标准字段映射
            for std_field, aliases in self.STANDARD_FIELDS.items():
                if std_field not in normalized:
                    for alias in aliases:
                        if alias in data:
                            normalized[std_field] = data[alias]
                            break

            # 转换时间戳
            if 'timestamp' in normalized and isinstance(normalized['timestamp'], str):
                normalized['timestamp'] = self._parse_timestamp(normalized['timestamp'])

            # 转换数值
            if 'value' in normalized:
                normalized['value'] = self._parse_number(normalized['value'])

            self._stats['normalized'] += 1
            return normalized
        except Exception as e:
            logger.error(f"标准化数据失败: {e}")
            self._stats['errors'] += 1
            return data

    def normalize_batch(self, data_list: List[Dict[str, Any]],
                        source: str = 'default') -> List[Dict[str, Any]]:
        """
        批量标准化数据

        Args:
            data_list: 原始数据列表
            source: 数据源标识

        Returns:
            标准化后的数据列表
        """
        return [self.normalize(data, source) for data in data_list]

    def infer_schema(self, data_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        从数据列表推断字段模式

        Args:
            data_list: 数据列表

        Returns:
            字段模式
        """
        field_counts: Dict[str, int] = {}
        numeric_fields = set()
        timestamp_fields = set()

        for data in data_list:
            for key in data.keys():
                field_counts[key] = field_counts.get(key, 0) + 1

                # 检测数值字段
                if key in data:
                    value = data[key]
                    if isinstance(value, (int, float)):
                        numeric_fields.add(key)
                    elif isinstance(value, str):
                        try:
                            float(value)
                            numeric_fields.add(key)
                        except ValueError:
                            pass

                # 检测时间字段
                if key in self.STANDARD_FIELDS['timestamp']:
                    timestamp_fields.add(key)

        return {
            'field_counts': field_counts,
            'numeric_fields': list(numeric_fields),
            'timestamp_fields': list(timestamp_fields),
            'total_fields': len(field_counts)
        }

    def add_field_transform(self, field: str,
                             transform: Callable[[Any], Any]) -> None:
        """
        添加字段转换函数

        Args:
            field: 字段名
            transform: 转换函数
        """
        self._field_cache[field] = transform
        logger.info(f"已添加字段转换: {field}")

    def _parse_timestamp(self, value: str) -> Optional[datetime]:
        """解析时间戳"""
        if not value:
            return None

        formats = [
            '%Y-%m-%dT%H:%M:%S.%fZ',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%d %H:%M:%S',
            '%Y/%m/%d %H:%M:%S',
            '%Y-%m-%d'
        ]

        for fmt in formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue

        # 尝试 ISO 格式
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            pass

        return None

    def _parse_number(self, value: Any) -> Optional[float]:
        """解析数值"""
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                pass
        return None

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self._stats,
            'missing_fields': list(self._stats['missing_fields'])
        }

    def reset_stats(self) -> None:
        """重置统计信息"""
        self._stats = {
            'normalized': 0,
            'errors': 0,
            'missing_fields': set()
        }