"""
Alert Publisher - 预警消息发布器

将预警消息发布到 WebSocket 频道
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

from .websocket_server import WebSocketServer

logger = logging.getLogger(__name__)


class AlertPublisher:
    """预警消息发布器"""

    # 预警级别常量
    LEVEL_NORMAL = "normal"       # 正常
    LEVEL_NOTICE = "notice"       # 关注
    LEVEL_WARNING = "warning"     # 警告
    LEVEL_URGENT = "urgent"       # 紧急

    def __init__(self, websocket_server: WebSocketServer):
        """
        初始化预警发布器

        Args:
            websocket_server: WebSocket 服务器实例
        """
        self.ws_server = websocket_server
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._publisher_task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self):
        """启动预警发布器"""
        self._running = True
        self._publisher_task = asyncio.create_task(self._publish_loop())
        logger.info("AlertPublisher started")

    async def stop(self):
        """停止预警发布器"""
        self._running = False
        if self._publisher_task:
            self._publisher_task.cancel()
            try:
                await self._publisher_task
            except asyncio.CancelledError:
                pass
        logger.info("AlertPublisher stopped")

    async def _publish_loop(self):
        """消息发布循环"""
        while self._running:
            try:
                message = await asyncio.wait_for(
                    self._message_queue.get(),
                    timeout=1.0
                )
                await self._do_publish(message)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in publish loop: {e}")

    async def _do_publish(self, message: Dict[str, Any]):
        """执行实际发布"""
        # 添加时间戳
        if "timestamp" not in message:
            message["timestamp"] = datetime.now().isoformat()

        # 添加消息类型
        if "type" not in message:
            message["type"] = "alert"

        # 广播到所有客户端
        await self.ws_server.broadcast(message)

        logger.debug(f"Published alert: {message.get('alert_id', 'unknown')}")

    async def publish_alert(
        self,
        device_id: str,
        device_type: str,
        device_name: str,
        level: str,
        emotion_index: float,
        message: str,
        precursor_signals: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        发布设备预警

        Args:
            device_id: 设备ID
            device_type: 设备类型（infusion_pump/monitor/anesthesia_machine）
            device_name: 设备名称
            level: 预警级别（normal/notice/warning/urgent）
            emotion_index: 设备心情指数（0-100）
            message: 预警消息
            precursor_signals: 前驱信号列表
            metadata: 附加元数据

        Returns:
            str: 预警ID
        """
        alert_id = f"ALERT-{device_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        alert_data = {
            "type": "alert",
            "alert_id": alert_id,
            "device": {
                "id": device_id,
                "type": device_type,
                "name": device_name
            },
            "level": level,
            "emotion_index": emotion_index,
            "message": message,
            "precursor_signals": precursor_signals or [],
            "metadata": metadata or {}
        }

        # 加入队列
        await self._message_queue.put(alert_data)

        logger.info(f"Alert queued: {alert_id} [{level}] {device_name} - {message}")
        return alert_id

    async def publish_heartbeat(self):
        """发布心跳消息"""
        heartbeat = {
            "type": "heartbeat",
            "timestamp": datetime.now().isoformat(),
            "server_time": datetime.now().isoformat()
        }
        await self.ws_server.broadcast(heartbeat)

    async def publish_device_status(
        self,
        device_id: str,
        device_type: str,
        device_name: str,
        emotion_index: float,
        status: str,
        metrics: Optional[Dict[str, Any]] = None
    ):
        """
        发布设备状态更新

        Args:
            device_id: 设备ID
            device_type: 设备类型
            device_name: 设备名称
            emotion_index: 心情指数
            status: 状态（normal/warning/critical）
            metrics: 指标数据
        """
        status_data = {
            "type": "device_status",
            "device": {
                "id": device_id,
                "type": device_type,
                "name": device_name
            },
            "emotion_index": emotion_index,
            "status": status,
            "metrics": metrics or {},
            "timestamp": datetime.now().isoformat()
        }

        await self.ws_server.broadcast(status_data)

    @staticmethod
    def get_level_color(level: str) -> str:
        """获取预警级别对应的颜色"""
        colors = {
            AlertPublisher.LEVEL_NORMAL: "#4CAF50",   # 绿色
            AlertPublisher.LEVEL_NOTICE: "#2196F3",   # 蓝色
            AlertPublisher.LEVEL_WARNING: "#FF9800",  # 橙色
            AlertPublisher.LEVEL_URGENT: "#F44336"    # 红色
        }
        return colors.get(level, "#9E9E9E")

    @staticmethod
    def get_level_text(level: str) -> str:
        """获取预警级别对应的中文文本"""
        texts = {
            AlertPublisher.LEVEL_NORMAL: "正常",
            AlertPublisher.LEVEL_NOTICE: "关注",
            AlertPublisher.LEVEL_WARNING: "警告",
            AlertPublisher.LEVEL_URGENT: "紧急"
        }
        return texts.get(level, "未知")

    @staticmethod
    def compare_levels(level1: str, level2: str) -> int:
        """
        比较两个预警级别的大小

        Returns:
            -1: level1 < level2
            0: level1 == level2
            1: level1 > level2
        """
        order = {
            AlertPublisher.LEVEL_NORMAL: 0,
            AlertPublisher.LEVEL_NOTICE: 1,
            AlertPublisher.LEVEL_WARNING: 2,
            AlertPublisher.LEVEL_URGENT: 3
        }
        return (order.get(level1, 0) > order.get(level2, 0)) - (order.get(level1, 0) < order.get(level2, 0))