"""
Heartbeat Manager - 心跳保活管理器

检测连接断开，维护客户端活跃状态
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Set, Optional, Any
from dataclasses import dataclass, field

from .websocket_server import WebSocketServer

logger = logging.getLogger(__name__)


@dataclass
class ClientInfo:
    """客户端信息"""
    client_id: int
    last_heartbeat: datetime
    connected_at: datetime
    subscribed_topics: Set[str] = field(default_factory=set)
    metadata: Dict[str, Any] = field(default_factory=dict)


class HeartbeatManager:
    """心跳保活管理器"""

    def __init__(
        self,
        websocket_server: WebSocketServer,
        heartbeat_interval: float = 30.0,
        timeout: float = 90.0
    ):
        """
        初始化心跳管理器

        Args:
            websocket_server: WebSocket 服务器实例
            heartbeat_interval: 心跳发送间隔（秒）
            timeout: 客户端超时时间（秒），超过此时间未响应则视为断开
        """
        self.ws_server = websocket_server
        self.heartbeat_interval = heartbeat_interval
        self.timeout = timeout
        self._clients: Dict[int, ClientInfo] = {}
        self._monitor_task: Optional[asyncio.Task] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self):
        """启动心跳管理器"""
        self._running = True
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        logger.info(f"HeartbeatManager started (interval={self.heartbeat_interval}s, timeout={self.timeout}s)")

    async def stop(self):
        """停止心跳管理器"""
        self._running = False
        for task in [self._monitor_task, self._heartbeat_task]:
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        logger.info("HeartbeatManager stopped")

    async def register_client(self, client_id: int, metadata: Optional[Dict[str, Any]] = None):
        """注册新客户端"""
        now = datetime.now()
        self._clients[client_id] = ClientInfo(
            client_id=client_id,
            last_heartbeat=now,
            connected_at=now,
            metadata=metadata or {}
        )
        logger.debug(f"Client {client_id} registered")

    async def unregister_client(self, client_id: int):
        """注销客户端"""
        if client_id in self._clients:
            del self._clients[client_id]
            logger.debug(f"Client {client_id} unregistered")

    async def record_heartbeat(self, client_id: int):
        """记录客户端心跳"""
        if client_id in self._clients:
            self._clients[client_id].last_heartbeat = datetime.now()
            logger.debug(f"Heartbeat from client {client_id}")

    async def subscribe_topic(self, client_id: int, topic: str):
        """订阅主题"""
        if client_id in self._clients:
            self._clients[client_id].subscribed_topics.add(topic)

    async def unsubscribe_topic(self, client_id: int, topic: str):
        """取消订阅主题"""
        if client_id in self._clients:
            self._clients[client_id].subscribed_topics.discard(topic)

    async def _monitor_loop(self):
        """监控循环：检查超时的客户端"""
        while self._running:
            try:
                await asyncio.sleep(10)  # 每10秒检查一次
                await self._check_timeouts()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")

    async def _heartbeat_loop(self):
        """心跳循环：向所有客户端发送心跳"""
        while self._running:
            try:
                await asyncio.sleep(self.heartbeat_interval)
                await self._send_heartbeats()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")

    async def _check_timeouts(self):
        """检查超时的客户端"""
        now = datetime.now()
        timeout_clients = []

        for client_id, client_info in self._clients.items():
            elapsed = (now - client_info.last_heartbeat).total_seconds()
            if elapsed > self.timeout:
                timeout_clients.append(client_id)

        for client_id in timeout_clients:
            logger.warning(f"Client {client_id} heartbeat timeout ({self.timeout}s)")
            await self.unregister_client(client_id)
            # 通知服务器该客户端已断开
            # 注意：实际的断开处理在 WebSocketServer 的 _handle_client 中

    async def _send_heartbeats(self):
        """向所有活跃客户端发送心跳"""
        heartbeat = {
            "type": "heartbeat",
            "timestamp": datetime.now().isoformat(),
            "server_time": datetime.now().isoformat(),
            "active_clients": len(self._clients)
        }
        await self.ws_server.broadcast(heartbeat)

    def get_active_clients(self) -> Dict[int, ClientInfo]:
        """获取所有活跃客户端"""
        return self._clients.copy()

    def get_client_count(self) -> int:
        """获取活跃客户端数量"""
        return len(self._clients)

    def is_client_active(self, client_id: int) -> bool:
        """检查客户端是否活跃"""
        if client_id not in self._clients:
            return False
        elapsed = (datetime.now() - self._clients[client_id].last_heartbeat).total_seconds()
        return elapsed <= self.timeout