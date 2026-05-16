"""
流式数据消费者
消费模拟器产生的实时流式数据
"""

import asyncio
import json
from typing import Iterator, Dict, Any, Callable, Optional, Awaitable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class StreamDataConsumer:
    """消费模拟器流式数据"""

    def __init__(self, buffer_size: int = 1000):
        """
        初始化流式数据消费者

        Args:
            buffer_size: 内部缓冲区大小
        """
        self.buffer_size = buffer_size
        self._buffer: asyncio.Queue = asyncio.Queue(maxsize=buffer_size)
        self._running = False
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Awaitable[None]]] = {}
        self._stats = {
            'received': 0,
            'processed': 0,
            'errors': 0
        }

    async def start(self) -> None:
        """启动消费者"""
        self._running = True
        logger.info("流式数据消费者已启动")

    async def stop(self) -> None:
        """停止消费者"""
        self._running = False
        logger.info("流式数据消费者已停止")

    async def push(self, data: Dict[str, Any]) -> None:
        """
        推送数据到消费者缓冲区

        Args:
            data: 数据字典
        """
        try:
            # 添加接收时间戳
            data['_received_at'] = datetime.now()
            await self._buffer.put(data)
            self._stats['received'] += 1
        except asyncio.QueueFull:
            logger.warning("缓冲区已满，丢弃数据")
            self._stats['errors'] += 1

    async def consume(self) -> Iterator[Dict[str, Any]]:
        """
        消费数据迭代器

        Yields:
            数据字典
        """
        while self._running:
            try:
                data = await asyncio.wait_for(self._buffer.get(), timeout=1.0)
                self._stats['processed'] += 1
                yield data

                # 执行注册的处理程序
                device_id = data.get('device_id', 'unknown')
                if device_id in self._handlers:
                    await self._handlers[device_id](data)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"消费数据时出错: {e}")
                self._stats['errors'] += 1

    def register_handler(self, device_id: str,
                         handler: Callable[[Dict[str, Any]], Awaitable[None]]) -> None:
        """
        注册设备数据处理程序

        Args:
            device_id: 设备 ID（'*' 表示所有设备）
            handler: 异步处理函数
        """
        self._handlers[device_id] = handler
        logger.info(f"已注册处理程序: device_id={device_id}")

    def unregister_handler(self, device_id: str) -> None:
        """取消注册处理程序"""
        if device_id in self._handlers:
            del self._handlers[device_id]
            logger.info(f"已取消注册处理程序: device_id={device_id}")

    async def consume_from_generator(self, generator: Callable[[], Iterator[Dict[str, Any]]]) -> None:
        """
        从生成器消费数据

        Args:
            generator: 数据生成器
        """
        for data in generator():
            if not self._running:
                break
            await self.push(data)
            await asyncio.sleep(0.01)  # 避免过快

    async def simulate_stream(self, device_ids: list,
                               interval: float = 0.1) -> None:
        """
        模拟流式数据（用于测试）

        Args:
            device_ids: 设备 ID 列表
            interval: 数据间隔（秒）
        """
        import random
        await self.start()

        try:
            while self._running:
                for device_id in device_ids:
                    data = {
                        'device_id': device_id,
                        'timestamp': datetime.now().isoformat(),
                        'value': random.gauss(100, 10),
                        'status': 'normal'
                    }
                    await self.push(data)
                await asyncio.sleep(interval)
        finally:
            await self.stop()

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self._stats,
            'buffer_size': self._buffer.qsize(),
            'handlers_count': len(self._handlers)
        }

    async def clear_buffer(self) -> None:
        """清空缓冲区"""
        while not self._buffer.empty():
            try:
                self._buffer.get_nowait()
            except asyncio.QueueEmpty:
                break