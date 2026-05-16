"""
WebSocket Server - WebSocket 服务器基础

基于 asyncio 和 websockets 实现 WebSocket 服务器
"""

import asyncio
import json
import logging
from typing import Optional, Set, Dict, Any
from datetime import datetime

try:
    import websockets
    from websockets.server import WebSocketServerProtocol
except ImportError:
    websockets = None

logger = logging.getLogger(__name__)


class WebSocketServer:
    """WebSocket 服务器"""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 8765,
        auth_token: Optional[str] = None
    ):
        """
        初始化 WebSocket 服务器

        Args:
            host: 服务器主机地址
            port: 服务器端口
            auth_token: 认证令牌（可选）
        """
        self.host = host
        self.port = port
        self.auth_token = auth_token
        self.clients: Set[WebSocketServerProtocol] = set()
        self._server: Optional[Any] = None
        self._running = False
        self._lock = asyncio.Lock()

    async def start(self):
        """启动 WebSocket 服务器"""
        if websockets is None:
            raise ImportError("websockets library is required: pip install websockets")

        self._running = True
        logger.info(f"Starting WebSocket server on {self.host}:{self.port}")

        self._server = await websockets.serve(
            self._handle_client,
            self.host,
            self.port
        )

        logger.info(f"WebSocket server started on ws://{self.host}:{self.port}")

    async def stop(self):
        """停止 WebSocket 服务器"""
        self._running = False
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            logger.info("WebSocket server stopped")

    async def _handle_client(self, websocket: WebSocketServerProtocol):
        """处理客户端连接"""
        # 添加客户端
        async with self._lock:
            self.clients.add(websocket)

        client_id = id(websocket)
        logger.info(f"Client connected: {client_id}, total clients: {len(self.clients)}")

        try:
            # 认证（如果设置了 auth_token）
            if self.auth_token:
                auth_message = await asyncio.wait_for(
                    websocket.recv(),
                    timeout=10.0
                )
                auth_data = json.loads(auth_message)
                if auth_data.get("token") != self.auth_token:
                    await websocket.close(code=4001, reason="Unauthorized")
                    return

            # 发送连接成功消息
            await self._send_json(websocket, {
                "type": "connected",
                "client_id": client_id,
                "timestamp": datetime.now().isoformat()
            })

            # 处理客户端消息
            async for message in websocket:
                try:
                    data = json.loads(message)
                    await self._process_message(websocket, data)
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON from client {client_id}")
                    await self._send_json(websocket, {
                        "type": "error",
                        "message": "Invalid JSON format"
                    })

        except asyncio.CancelledError:
            logger.info(f"Client {client_id} disconnected (cancelled)")
        except Exception as e:
            logger.error(f"Error handling client {client_id}: {e}")
        finally:
            # 移除客户端
            async with self._lock:
                self.clients.discard(websocket)
            logger.info(f"Client disconnected: {client_id}, remaining: {len(self.clients)}")

    async def _process_message(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """处理客户端消息"""
        msg_type = data.get("type", "")
        if msg_type == "ping":
            await self._send_json(websocket, {"type": "pong", "timestamp": datetime.now().isoformat()})
        elif msg_type == "subscribe":
            # 客户端订阅主题（后续扩展）
            await self._send_json(websocket, {
                "type": "subscribed",
                "topics": data.get("topics", []),
                "timestamp": datetime.now().isoformat()
            })
        elif msg_type == "unsubscribe":
            await self._send_json(websocket, {
                "type": "unsubscribed",
                "topics": data.get("topics", []),
                "timestamp": datetime.now().isoformat()
            })

    async def _send_json(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """发送 JSON 消息到客户端"""
        try:
            await websocket.send(json.dumps(data))
        except Exception as e:
            logger.error(f"Error sending message: {e}")

    async def broadcast(self, message: Dict[str, Any]):
        """
        广播消息到所有已连接的客户端

        Args:
            message: 要广播的消息（dict，会被序列化为 JSON）
        """
        if not self.clients:
            return

        message_json = json.dumps(message)
        disconnected = set()

        async with self._lock:
            for client in self.clients:
                try:
                    await client.send(message_json)
                except Exception as e:
                    logger.warning(f"Failed to send to client {id(client)}: {e}")
                    disconnected.add(client)

            # 清理断开的客户端
            for client in disconnected:
                self.clients.discard(client)

    async def send_to_client(self, client_id: int, message: Dict[str, Any]):
        """向指定客户端发送消息（需要遍历查找）"""
        async with self._lock:
            for client in self.clients:
                if id(client) == client_id:
                    await self._send_json(client, message)
                    break

    @property
    def is_running(self) -> bool:
        """服务器是否正在运行"""
        return self._running

    @property
    def client_count(self) -> int:
        """当前连接的客户端数量"""
        return len(self.clients)