"""
REST API 数据客户端
从 REST API 获取设备数据
"""

import httpx
import json
from typing import Dict, List, Any, Optional, Iterator
from datetime import datetime, timedelta
import asyncio
import logging

logger = logging.getLogger(__name__)


class APIDataClient:
    """从 REST API 获取设备数据"""

    def __init__(self, base_url: str, api_key: Optional[str] = None,
                 timeout: float = 30.0):
        """
        初始化 API 数据客户端

        Args:
            base_url: API 基础 URL
            api_key: 可选的 API 密钥
            timeout: 请求超时时间（秒）
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        self._stats = {
            'requests': 0,
            'errors': 0,
            'total_bytes': 0
        }

    async def _get_client(self) -> httpx.AsyncClient:
        """获取或创建 HTTP 客户端"""
        if self._client is None:
            headers = {}
            if self.api_key:
                headers['X-API-Key'] = self.api_key

            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=self.timeout
            )
        return self._client

    async def close(self) -> None:
        """关闭 HTTP 客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def get_devices(self) -> List[Dict[str, Any]]:
        """
        获取所有设备列表

        Returns:
            设备列表
        """
        try:
            client = await self._get_client()
            response = await client.get('/api/devices')
            response.raise_for_status()
            self._stats['requests'] += 1
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"获取设备列表失败: {e}")
            self._stats['errors'] += 1
            return []

    async def get_device_data(self, device_id: str,
                               start_time: Optional[datetime] = None,
                               end_time: Optional[datetime] = None,
                               limit: int = 1000) -> List[Dict[str, Any]]:
        """
        获取设备时序数据

        Args:
            device_id: 设备 ID
            start_time: 开始时间
            end_time: 结束时间
            limit: 返回条数限制

        Returns:
            设备数据列表
        """
        try:
            client = await self._get_client()
            params = {'limit': limit}

            if start_time:
                params['start'] = start_time.isoformat()
            if end_time:
                params['end'] = end_time.isoformat()

            response = await client.get(f'/api/devices/{device_id}/data', params=params)
            response.raise_for_status()
            self._stats['requests'] += 1
            self._stats['total_bytes'] += len(response.content)
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"获取设备数据失败: {e}")
            self._stats['errors'] += 1
            return []

    async def get_device_status(self, device_id: str) -> Dict[str, Any]:
        """
        获取设备状态

        Args:
            device_id: 设备 ID

        Returns:
            设备状态
        """
        try:
            client = await self._get_client()
            response = await client.get(f'/api/devices/{device_id}/status')
            response.raise_for_status()
            self._stats['requests'] += 1
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"获取设备状态失败: {e}")
            self._stats['errors'] += 1
            return {}

    async def get_alerts(self, device_id: Optional[str] = None,
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None,
                          level: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        获取预警列表

        Args:
            device_id: 可选的设备 ID 过滤
            start_time: 开始时间
            end_time: 结束时间
            level: 预警级别

        Returns:
            预警列表
        """
        try:
            client = await self._get_client()
            params = {}
            if device_id:
                params['device_id'] = device_id
            if start_time:
                params['start'] = start_time.isoformat()
            if end_time:
                params['end'] = end_time.isoformat()
            if level:
                params['level'] = level

            response = await client.get('/api/alerts', params=params)
            response.raise_for_status()
            self._stats['requests'] += 1
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"获取预警列表失败: {e}")
            self._stats['errors'] += 1
            return []

    async def acknowledge_alert(self, alert_id: str) -> bool:
        """
        确认预警

        Args:
            alert_id: 预警 ID

        Returns:
            是否成功
        """
        try:
            client = await self._get_client()
            response = await client.post(f'/api/alerts/{alert_id}/acknowledge')
            response.raise_for_status()
            self._stats['requests'] += 1
            return True
        except httpx.HTTPError as e:
            logger.error(f"确认预警失败: {e}")
            self._stats['errors'] += 1
            return False

    async def poll_device_data(self, device_id: str,
                                interval: float = 1.0,
                                duration: Optional[float] = None) -> Iterator[Dict[str, Any]]:
        """
        轮询设备数据

        Args:
            device_id: 设备 ID
            interval: 轮询间隔（秒）
            duration: 持续时间（秒），None 表示无限

        Yields:
            设备数据
        """
        start = datetime.now()
        while True:
            data = await self.get_device_data(device_id, limit=10)
            for item in data:
                yield item

            if duration and (datetime.now() - start).total_seconds() >= duration:
                break

            await asyncio.sleep(interval)

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return dict(self._stats)

    async def health_check(self) -> bool:
        """
        健康检查

        Returns:
            是否健康
        """
        try:
            client = await self._get_client()
            response = await client.get('/health')
            return response.status_code == 200
        except Exception:
            return False