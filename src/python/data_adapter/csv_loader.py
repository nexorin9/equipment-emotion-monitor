"""
CSV 数据加载器
从 CSV 文件加载历史设备时序数据
"""

import csv
import os
from typing import Iterator, Dict, List, Optional, Any
from datetime import datetime


class CSVDataLoader:
    """从 CSV 文件加载设备时序数据"""

    def __init__(self, file_path: str, device_id_col: str = 'device_id',
                 timestamp_col: str = 'timestamp', value_cols: Optional[List[str]] = None):
        """
        初始化 CSV 数据加载器

        Args:
            file_path: CSV 文件路径
            device_id_col: 设备 ID 列名
            timestamp_col: 时间戳列名
            value_cols: 数值列名列表（None 表示所有列）
        """
        self.file_path = file_path
        self.device_id_col = device_id_col
        self.timestamp_col = timestamp_col
        self.value_cols = value_cols
        self._headers: Optional[List[str]] = None
        self._validate_file()

    def _validate_file(self) -> None:
        """验证文件是否存在且可读"""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"CSV 文件不存在: {self.file_path}")
        if not self.file_path.endswith('.csv'):
            raise ValueError(f"文件不是 CSV 格式: {self.file_path}")

    def _read_headers(self) -> List[str]:
        """读取 CSV 表头"""
        if self._headers is not None:
            return self._headers
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            self._headers = next(reader)
        return self._headers

    def load_all(self) -> List[Dict[str, Any]]:
        """
        加载所有数据

        Returns:
            包含所有行的字典列表
        """
        data = []
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(self._parse_row(row))
        return data

    def load_by_device(self, device_id: str) -> List[Dict[str, Any]]:
        """
        按设备 ID 加载数据

        Args:
            device_id: 设备 ID

        Returns:
            该设备的数据列表
        """
        data = []
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get(self.device_id_col) == device_id:
                    data.append(self._parse_row(row))
        return data

    def load_by_timerange(self, start_time: datetime, end_time: datetime,
                          device_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        按时间范围加载数据

        Args:
            start_time: 开始时间
            end_time: 结束时间
            device_id: 可选的设备 ID 过滤

        Returns:
            时间范围内的数据列表
        """
        data = []
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                parsed = self._parse_row(row)
                if device_id and parsed.get(self.device_id_col) != device_id:
                    continue
                ts = parsed.get(self.timestamp_col)
                if isinstance(ts, str):
                    try:
                        ts = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    except ValueError:
                        continue
                if ts and start_time <= ts <= end_time:
                    data.append(parsed)
        return data

    def iterate(self, batch_size: int = 1000) -> Iterator[List[Dict[str, Any]]]:
        """
        迭代加载数据（分批）

        Args:
            batch_size: 每批数据行数

        Yields:
            每批数据的字典列表
        """
        batch = []
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                batch.append(self._parse_row(row))
                if len(batch) >= batch_size:
                    yield batch
                    batch = []
            if batch:
                yield batch

    def get_devices(self) -> List[str]:
        """获取所有设备 ID"""
        devices = set()
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                devices.add(row.get(self.device_id_col, ''))
        return sorted(list(devices))

    def get_columns(self) -> List[str]:
        """获取所有列名"""
        return self._read_headers()

    def _parse_row(self, row: Dict[str, str]) -> Dict[str, Any]:
        """解析一行数据，转换数值列"""
        parsed = dict(row)
        # 转换数值列
        for col in self._read_headers():
            if col not in [self.device_id_col, self.timestamp_col]:
                try:
                    parsed[col] = float(row.get(col, 0))
                except (ValueError, TypeError):
                    pass
        # 转换时间戳
        ts_str = parsed.get(self.timestamp_col, '')
        if ts_str:
            try:
                parsed[self.timestamp_col] = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
            except ValueError:
                pass
        return parsed

    def get_summary(self) -> Dict[str, Any]:
        """获取数据摘要"""
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        devices = set()
        min_ts = None
        max_ts = None

        for row in rows:
            devices.add(row.get(self.device_id_col, ''))
            ts_str = row.get(self.timestamp_col, '')
            if ts_str:
                try:
                    ts = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
                    if min_ts is None or ts < min_ts:
                        min_ts = ts
                    if max_ts is None or ts > max_ts:
                        max_ts = ts
                except ValueError:
                    pass

        return {
            'total_rows': len(rows),
            'device_count': len(devices),
            'devices': sorted(list(devices)),
            'time_range': (min_ts, max_ts),
            'columns': self._read_headers()
        }