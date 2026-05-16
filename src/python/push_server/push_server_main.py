"""
Push Server Main - 推送服务器主程序

整合 WebSocket 服务器、预警发布器、心跳管理器、客户端注册表
"""

import asyncio
import logging
from typing import Optional, Dict, Any

from .websocket_server import WebSocketServer
from .alert_publisher import AlertPublisher
from .heartbeat_manager import HeartbeatManager
from .client_registry import ClientRegistry

logger = logging.getLogger(__name__)


class PushServer:
    """推送服务器主类"""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 8765,
        auth_token: Optional[str] = None,
        heartbeat_interval: float = 30.0,
        heartbeat_timeout: float = 90.0
    ):
        """
        初始化推送服务器

        Args:
            host: 服务器主机地址
            port: 服务器端口
            auth_token: 认证令牌（可选）
            heartbeat_interval: 心跳发送间隔（秒）
            heartbeat_timeout: 客户端心跳超时时间（秒）
        """
        self.host = host
        self.port = port
        self.auth_token = auth_token

        # 初始化各组件
        self.ws_server = WebSocketServer(
            host=host,
            port=port,
            auth_token=auth_token
        )
        self.alert_publisher = AlertPublisher(self.ws_server)
        self.heartbeat_manager = HeartbeatManager(
            websocket_server=self.ws_server,
            heartbeat_interval=heartbeat_interval,
            timeout=heartbeat_timeout
        )
        self.client_registry = ClientRegistry()

        self._running = False

    async def start(self):
        """启动推送服务器"""
        if self._running:
            logger.warning("PushServer is already running")
            return

        logger.info(f"Starting PushServer on {self.host}:{self.port}")

        # 启动各组件
        await self.ws_server.start()
        await self.alert_publisher.start()
        await self.heartbeat_manager.start()

        self._running = True
        logger.info(f"PushServer started on ws://{self.host}:{self.port}")

    async def stop(self):
        """停止推送服务器"""
        if not self._running:
            return

        logger.info("Stopping PushServer")

        # 停止各组件
        await self.alert_publisher.stop()
        await self.heartbeat_manager.stop()
        await self.ws_server.stop()

        self._running = False
        logger.info("PushServer stopped")

    async def publish_alert(
        self,
        device_id: str,
        device_type: str,
        device_name: str,
        level: str,
        emotion_index: float,
        message: str,
        precursor_signals: Optional[list] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        发布设备预警

        Args:
            device_id: 设备ID
            device_type: 设备类型
            device_name: 设备名称
            level: 预警级别
            emotion_index: 心情指数
            message: 预警消息
            precursor_signals: 前驱信号列表
            metadata: 附加元数据

        Returns:
            str: 预警ID
        """
        return await self.alert_publisher.publish_alert(
            device_id=device_id,
            device_type=device_type,
            device_name=device_name,
            level=level,
            emotion_index=emotion_index,
            message=message,
            precursor_signals=precursor_signals,
            metadata=metadata
        )

    async def publish_device_status(
        self,
        device_id: str,
        device_type: str,
        device_name: str,
        emotion_index: float,
        status: str,
        metrics: Optional[Dict[str, Any]] = None
    ):
        """发布设备状态更新"""
        await self.alert_publisher.publish_device_status(
            device_id=device_id,
            device_type=device_type,
            device_name=device_name,
            emotion_index=emotion_index,
            status=status,
            metrics=metrics
        )

    async def run_forever(self):
        """运行服务器直到被停止"""
        try:
            await asyncio.Future()  # 永久等待
        except asyncio.CancelledError:
            logger.info("PushServer run_forever cancelled")

    @property
    def is_running(self) -> bool:
        """服务器是否正在运行"""
        return self._running

    @property
    def client_count(self) -> int:
        """当前连接的客户端数量"""
        return self.ws_server.client_count

    def get_server_info(self) -> Dict[str, Any]:
        """获取服务器信息"""
        return {
            "host": self.host,
            "port": self.port,
            "running": self._running,
            "client_count": self.client_count,
            "auth_enabled": self.auth_token is not None
        }


async def create_push_server(
    host: str = "localhost",
    port: int = 8765,
    auth_token: Optional[str] = None
) -> PushServer:
    """
    创建并启动推送服务器

    Args:
        host: 服务器主机地址
        port: 服务器端口
        auth_token: 认证令牌（可选）

    Returns:
        PushServer: 推送服务器实例
    """
    server = PushServer(host=host, port=port, auth_token=auth_token)
    await server.start()
    return server