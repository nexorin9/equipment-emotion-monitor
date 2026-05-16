"""
Client Registry - 客户端注册表

管理已连接的客户端，维护客户端元数据
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Optional, Any, Set
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ClientRecord:
    """客户端记录"""
    client_id: int
    connected_at: datetime
    last_active: datetime
    client_type: str  # cli / web / mobile / other
    subscribed_devices: Set[str] = field(default_factory=set)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ClientRegistry:
    """客户端注册表"""

    def __init__(self):
        """初始化客户端注册表"""
        self._clients: Dict[int, ClientRecord] = {}
        self._lock = asyncio.Lock()

    async def register(
        self,
        client_id: int,
        client_type: str = "unknown",
        metadata: Optional[Dict[str, Any]] = None
    ) -> ClientRecord:
        """
        注册新客户端

        Args:
            client_id: 客户端ID
            client_type: 客户端类型（cli/web/mobile/other）
            metadata: 附加元数据

        Returns:
            ClientRecord: 客户端记录
        """
        async with self._lock:
            now = datetime.now()
            record = ClientRecord(
                client_id=client_id,
                connected_at=now,
                last_active=now,
                client_type=client_type,
                metadata=metadata or {}
            )
            self._clients[client_id] = record
            logger.info(f"Client registered: {client_id} ({client_type})")
            return record

    async def unregister(self, client_id: int) -> bool:
        """
        注销客户端

        Args:
            client_id: 客户端ID

        Returns:
            bool: 是否成功注销
        """
        async with self._lock:
            if client_id in self._clients:
                del self._clients[client_id]
                logger.info(f"Client unregistered: {client_id}")
                return True
            return False

    async def update_activity(self, client_id: int):
        """更新客户端最后活跃时间"""
        async with self._lock:
            if client_id in self._clients:
                self._clients[client_id].last_active = datetime.now()

    async def subscribe_device(self, client_id: int, device_id: str):
        """订阅设备"""
        async with self._lock:
            if client_id in self._clients:
                self._clients[client_id].subscribed_devices.add(device_id)
                logger.debug(f"Client {client_id} subscribed to device {device_id}")

    async def unsubscribe_device(self, client_id: int, device_id: str):
        """取消订阅设备"""
        async with self._lock:
            if client_id in self._clients:
                self._clients[client_id].subscribed_devices.discard(device_id)
                logger.debug(f"Client {client_id} unsubscribed from device {device_id}")

    async def get_client(self, client_id: int) -> Optional[ClientRecord]:
        """获取客户端记录"""
        async with self._lock:
            return self._clients.get(client_id)

    async def get_all_clients(self) -> Dict[int, ClientRecord]:
        """获取所有客户端"""
        async with self._lock:
            return self._clients.copy()

    async def get_clients_by_type(self, client_type: str) -> Dict[int, ClientRecord]:
        """按类型获取客户端"""
        async with self._lock:
            return {
                cid: rec
                for cid, rec in self._clients.items()
                if rec.client_type == client_type
            }

    async def get_clients_by_device(self, device_id: str) -> Dict[int, ClientRecord]:
        """获取订阅了指定设备的客户端"""
        async with self._lock:
            return {
                cid: rec
                for cid, rec in self._clients.items()
                if device_id in rec.subscribed_devices
            }

    async def get_client_count(self) -> int:
        """获取客户端总数"""
        async with self._lock:
            return len(self._clients)

    async def get_clients_by_type_count(self, client_type: str) -> int:
        """获取指定类型客户端数量"""
        async with self._lock:
            return sum(1 for rec in self._clients.values() if rec.client_type == client_type)

    def get_summary(self) -> Dict[str, Any]:
        """获取注册表摘要"""
        summary = {
            "total": len(self._clients),
            "by_type": {}
        }
        for rec in self._clients.values():
            if rec.client_type not in summary["by_type"]:
                summary["by_type"][rec.client_type] = 0
            summary["by_type"][rec.client_type] += 1
        return summary