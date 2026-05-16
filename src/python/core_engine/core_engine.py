"""
CoreEngine - 核心引擎主类

整合数据适配、EWMA 引擎、前驱检测、推送模块
"""

import asyncio
import logging
import yaml
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from pathlib import Path

from .device_monitor import DeviceMonitor, DeviceStatus
from .monitor_cluster import MonitorCluster, ClusterSummary
from .alert_generator import AlertGenerator, Alert
from .emotion_index_calculator import EmotionIndexCalculator

logger = logging.getLogger(__name__)


class CoreEngine:
    """核心引擎主类

    整合所有模块，提供统一的设备监控接口
    """

    def __init__(
        self,
        config_path: Optional[str] = None,
        enable_push: bool = False,
        push_server=None
    ):
        """
        初始化核心引擎

        Args:
            config_path: 配置文件路径（可选）
            enable_push: 是否启用推送
            push_server: WebSocket 推送服务器（可选）
        """
        self.config_path = config_path
        self.enable_push = enable_push
        self.push_server = push_server

        # 核心组件
        self.cluster = MonitorCluster(cluster_id="main")
        self.alert_generator = AlertGenerator()

        # 推送相关
        self._push_enabled = False
        self._alert_publisher = None

        # 状态
        self._running = False
        self._processing_task: Optional[asyncio.Task] = None

        # 回调
        self._on_alert_callbacks: List[Callable[[Alert], None]] = []
        self._on_status_callbacks: List[Callable[[List[DeviceStatus]], None]] = []

        # 加载配置
        self._config: Dict[str, Any] = {}
        if config_path:
            self.load_config(config_path)

    def load_config(self, config_path: str) -> bool:
        """
        从文件加载配置

        Args:
            config_path: 配置文件路径

        Returns:
            bool: 是否成功加载
        """
        try:
            path = Path(config_path)
            if not path.exists():
                logger.warning(f"配置文件不存在: {config_path}")
                return False

            with open(path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}

            logger.info(f"已加载配置: {config_path}")
            return True
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            return False

    def setup_push(self, alert_publisher) -> None:
        """
        设置推送模块

        Args:
            alert_publisher: AlertPublisher 实例
        """
        self._alert_publisher = alert_publisher
        self._push_enabled = True

        # 注册全局预警回调
        self.cluster.register_global_alert_callback(self._on_cluster_alert)

    def register_device(
        self,
        device_id: str,
        device_type: str,
        device_name: Optional[str] = None,
        target: Optional[float] = None,
        sigma: Optional[float] = None,
        lambda_: float = 0.3,
        k: float = 3.0
    ) -> DeviceMonitor:
        """
        注册设备

        Args:
            device_id: 设备ID
            device_type: 设备类型
            device_name: 设备名称（可选）
            target: 目标值（可选）
            sigma: 标准差（可选）
            lambda_: EWMA 平滑系数
            k: 控制限系数

        Returns:
            DeviceMonitor: 设备监控器
        """
        monitor = DeviceMonitor(
            device_id=device_id,
            device_type=device_type,
            device_name=device_name,
            target=target,
            sigma=sigma,
            lambda_=lambda_,
            k=k
        )

        self.cluster.add_monitor(monitor)
        logger.info(f"注册设备: {device_id} ({device_type})")

        return monitor

    def register_devices_from_config(self, devices_config: List[Dict[str, Any]]) -> int:
        """
        从配置注册多个设备

        Args:
            devices_config: 设备配置列表

        Returns:
            int: 注册成功的设备数量
        """
        count = 0
        for device_cfg in devices_config:
            try:
                self.register_device(
                    device_id=device_cfg['device_id'],
                    device_type=device_cfg['device_type'],
                    device_name=device_cfg.get('name'),
                    target=device_cfg.get('target'),
                    sigma=device_cfg.get('sigma'),
                    lambda_=device_cfg.get('lambda_', 0.3),
                    k=device_cfg.get('k', 3.0)
                )
                count += 1
            except Exception as e:
                logger.error(f"注册设备失败: {device_cfg.get('device_id')}, {e}")

        return count

    def process_value(
        self,
        device_id: str,
        value: float,
        timestamp: Optional[datetime] = None
    ) -> Optional[DeviceStatus]:
        """
        处理设备数据值

        Args:
            device_id: 设备ID
            value: 数据值
            timestamp: 时间戳（可选）

        Returns:
            DeviceStatus 或 None
        """
        return self.cluster.process_device_value(device_id, value, timestamp)

    def get_device_status(self, device_id: str) -> Optional[DeviceStatus]:
        """
        获取设备状态

        Args:
            device_id: 设备ID

        Returns:
            DeviceStatus 或 None
        """
        monitor = self.cluster.get_monitor(device_id)
        if monitor:
            return monitor.get_last_status()
        return None

    def get_all_statuses(self) -> List[DeviceStatus]:
        """
        获取所有设备状态

        Returns:
            List[DeviceStatus]: 设备状态列表
        """
        return self.cluster.get_all_statuses()

    def get_cluster_summary(self) -> ClusterSummary:
        """
        获取集群摘要

        Returns:
            ClusterSummary: 集群摘要
        """
        return self.cluster.get_summary()

    def get_critical_devices(self, min_level: str = 'WARNING') -> List[DeviceStatus]:
        """
        获取临界设备列表

        Args:
            min_level: 最小预警级别

        Returns:
            List[DeviceStatus]: 临界设备列表
        """
        return self.cluster.get_critical_devices(min_level)

    def generate_alerts(self, statuses: Optional[List[DeviceStatus]] = None) -> List[Alert]:
        """
        生成预警消息

        Args:
            statuses: 设备状态列表（可选，默认使用所有设备状态）

        Returns:
            List[Alert]: 预警消息列表
        """
        if statuses is None:
            statuses = self.get_all_statuses()
        return self.alert_generator.generate_batch(statuses)

    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息

        Returns:
            Dict: 统计信息
        """
        return self.cluster.get_statistics()

    def register_alert_callback(self, callback: Callable[[Alert], None]):
        """注册预警回调"""
        self._on_alert_callbacks.append(callback)

    def register_status_callback(self, callback: Callable[[List[DeviceStatus]], None]):
        """注册状态更新回调"""
        self._on_status_callbacks.append(callback)

    async def start(self) -> bool:
        """
        启动引擎

        Returns:
            bool: 是否成功启动
        """
        if self._running:
            logger.warning("引擎已在运行")
            return False

        self._running = True
        logger.info("核心引擎已启动")
        return True

    async def stop(self):
        """停止引擎"""
        self._running = False
        if self._processing_task:
            self._processing_task.cancel()
            try:
                await self._processing_task
            except asyncio.CancelledError:
                pass
        logger.info("核心引擎已停止")

    def _on_cluster_alert(self, status: DeviceStatus, all_statuses: List[DeviceStatus]):
        """集群预警回调"""
        # 生成预警
        alert = self.alert_generator.generate(status)

        # 推送
        if self._push_enabled and self._alert_publisher:
            asyncio.create_task(
                self._alert_publisher.publish_alert(
                    device_id=alert.device_id,
                    device_type=alert.device_type,
                    device_name=alert.device_name,
                    level=alert.level.lower(),
                    emotion_index=alert.emotion_index,
                    message=alert.message,
                    precursor_signals=alert.precursor_signals
                )
            )

        # 调用回调
        for callback in self._on_alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"预警回调执行失败: {e}")

        # 调用状态回调
        for callback in self._on_status_callbacks:
            try:
                callback(all_statuses)
            except Exception as e:
                logger.error(f"状态回调执行失败: {e}")

    async def run_demo(self, duration_seconds: int = 60, interval: float = 1.0):
        """
        运行演示模式

        Args:
            duration_seconds: 演示持续时间（秒）
            interval: 数据间隔（秒）
        """
        import random

        logger.info(f"开始演示模式，持续 {duration_seconds} 秒")

        # 生成测试数据
        devices = [
            ('pump_001', 'infusion_pump', '输液泵01', 50.0, 5.0),
            ('pump_002', 'infusion_pump', '输液泵02', 50.0, 5.0),
            ('monitor_001', 'monitor', '监护仪01', 75.0, 8.0),
            ('monitor_002', 'monitor', '监护仪02', 75.0, 8.0),
            ('anesthesia_001', 'anesthesia_machine', '麻醉机01', 60.0, 6.0),
        ]

        for device_id, device_type, device_name, target, sigma in devices:
            self.register_device(device_id, device_type, device_name, target, sigma)

        start_time = datetime.now()
        iteration = 0

        while self._running and (datetime.now() - start_time).total_seconds() < duration_seconds:
            iteration += 1

            for device_id, device_type, device_name, target, sigma in devices:
                # 生成模拟数据（正常波动 + 偶尔异常）
                if iteration % 20 == 0 and random.random() < 0.3:
                    # 注入异常
                    value = target + random.uniform(-3*sigma, 3*sigma)
                else:
                    # 正常波动
                    value = target + random.gauss(0, sigma * 0.5)

                self.process_value(device_id, value)

            # 打印状态
            summary = self.get_cluster_summary()
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 集群状态:")
            print(f"  总设备: {summary.total_devices}, 平均心情指数: {summary.average_emotion_index:.1f}")
            print(f"  正常: {summary.normal_count}, 关注: {summary.attention_count}, 警告: {summary.warning_count}, 紧急: {summary.urgent_count}")

            if summary.critical_devices:
                print("  临界设备:")
                for dev in summary.critical_devices:
                    print(f"    - {dev['device_name']}: {dev['warning_level']} (心情指数: {dev['emotion_index']:.1f})")

            await asyncio.sleep(interval)

        logger.info("演示模式结束")

    @property
    def is_running(self) -> bool:
        """引擎是否正在运行"""
        return self._running

    @property
    def device_count(self) -> int:
        """监控设备数量"""
        return len(self.cluster)


if __name__ == '__main__':
    # 测试代码
    async def test():
        engine = CoreEngine()

        # 注册设备
        engine.register_device('pump_001', 'infusion_pump', '输液泵01', 50.0, 5.0)
        engine.register_device('monitor_001', 'monitor', '监护仪01', 75.0, 8.0)

        # 模拟数据
        import random
        for i in range(10):
            engine.process_value('pump_001', 50.0 + random.gauss(0, 2.5))
            engine.process_value('monitor_001', 75.0 + random.gauss(0, 4.0))
            await asyncio.sleep(0.1)

        # 输出结果
        print("\n设备状态:")
        for status in engine.get_all_statuses():
            print(f"  {status.device_name}: 心情指数={status.emotion_index:.1f}, 预警={status.warning_level}")

        print("\n集群统计:")
        stats = engine.get_statistics()
        print(f"  {stats}")

    asyncio.run(test())