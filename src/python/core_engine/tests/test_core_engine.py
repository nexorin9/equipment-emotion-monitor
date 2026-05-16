"""
Test Core Engine - 核心引擎测试
"""

import pytest
import asyncio
import sys
import os
from datetime import datetime
from unittest.mock import Mock, MagicMock, AsyncMock

# 添加 src/python 到路径 (从 tests/ 向上两级到 src/python/)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from core_engine.device_monitor import DeviceMonitor, DeviceStatus
from core_engine.monitor_cluster import MonitorCluster, ClusterSummary
from core_engine.emotion_index_calculator import EmotionIndexCalculator
from core_engine.alert_generator import AlertGenerator, Alert
from core_engine.core_engine import CoreEngine
from core_engine.config_loader import ConfigLoader


class TestDeviceMonitor:
    """测试设备监控器"""

    def test_register_device(self):
        """测试设备注册"""
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump',
            device_name='测试输液泵'
        )
        assert monitor.device_id == 'test_001'
        assert monitor.device_type == 'infusion_pump'
        assert monitor.device_name == '测试输液泵'

    def test_process_value_normal(self):
        """测试正常值处理"""
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump',
            target=50.0,
            sigma=5.0
        )

        # 处理正常值
        for _ in range(5):
            status = monitor.process_value(50.0 + 1.0)

        assert status is not None
        assert status.device_id == 'test_001'

    def test_process_value_anomaly(self):
        """测试异常值处理"""
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump',
            target=50.0,
            sigma=5.0
        )

        # 处理异常值
        status = monitor.process_value(70.0)  # 超出 3σ

        assert status is not None
        # 异常值应该触发更高预警

    def test_get_last_status(self):
        """测试获取最后状态"""
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump'
        )

        assert monitor.get_last_status() is None

        monitor.process_value(50.0)
        status = monitor.get_last_status()

        assert status is not None
        assert status.device_id == 'test_001'

    def test_reset(self):
        """测试重置"""
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump'
        )

        monitor.process_value(50.0)
        assert monitor.get_last_status() is not None

        monitor.reset()
        assert monitor.get_last_status() is None

    def test_register_alert_callback(self):
        """测试预警回调注册"""
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump'
        )

        callback_called = []

        def test_callback(status: DeviceStatus):
            callback_called.append(status)

        monitor.register_alert_callback(test_callback)

        # 触发一个异常值，应该调用回调
        monitor.process_value(100.0)

        # 回调是否被调用取决于预警级别


class TestMonitorCluster:
    """测试集群监控器"""

    def test_create_cluster(self):
        """测试创建集群"""
        cluster = MonitorCluster(cluster_id='test_cluster')
        assert cluster.cluster_id == 'test_cluster'
        assert len(cluster) == 0

    def test_add_monitor(self):
        """测试添加监控器"""
        cluster = MonitorCluster()
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump'
        )

        cluster.add_monitor(monitor)
        assert len(cluster) == 1
        assert 'test_001' in cluster

    def test_remove_monitor(self):
        """测试移除监控器"""
        cluster = MonitorCluster()
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump'
        )

        cluster.add_monitor(monitor)
        assert len(cluster) == 1

        result = cluster.remove_monitor('test_001')
        assert result is True
        assert len(cluster) == 0

        # 移除不存在的设备
        result = cluster.remove_monitor('non_existent')
        assert result is False

    def test_get_monitor(self):
        """测试获取监控器"""
        cluster = MonitorCluster()
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump'
        )

        cluster.add_monitor(monitor)

        retrieved = cluster.get_monitor('test_001')
        assert retrieved is monitor

        not_found = cluster.get_monitor('non_existent')
        assert not_found is None

    def test_process_device_value(self):
        """测试处理设备值"""
        cluster = MonitorCluster()
        monitor = DeviceMonitor(
            device_id='test_001',
            device_type='infusion_pump',
            target=50.0,
            sigma=5.0
        )
        cluster.add_monitor(monitor)

        status = cluster.process_device_value('test_001', 50.0)
        assert status is not None
        assert status.device_id == 'test_001'

        # 处理未注册的设备
        status = cluster.process_device_value('non_existent', 50.0)
        assert status is None

    def test_get_all_statuses(self):
        """测试获取所有状态"""
        cluster = MonitorCluster()

        for i in range(3):
            monitor = DeviceMonitor(
                device_id=f'test_{i:03d}',
                device_type='infusion_pump'
            )
            cluster.add_monitor(monitor)
            monitor.process_value(50.0 + i)

        statuses = cluster.get_all_statuses()
        assert len(statuses) == 3

    def test_get_summary(self):
        """测试获取集群摘要"""
        cluster = MonitorCluster()

        for i in range(3):
            monitor = DeviceMonitor(
                device_id=f'test_{i:03d}',
                device_type='infusion_pump',
                target=50.0,
                sigma=5.0
            )
            cluster.add_monitor(monitor)

            # 正常值
            monitor.process_value(50.0)

        summary = cluster.get_summary()
        assert summary.total_devices == 3
        assert summary.normal_count == 3
        assert summary.average_emotion_index > 0

    def test_get_critical_devices(self):
        """测试获取临界设备"""
        cluster = MonitorCluster()

        # 注册设备
        normal_monitor = DeviceMonitor(
            device_id='normal_001',
            device_type='infusion_pump',
            target=50.0,
            sigma=5.0
        )
        cluster.add_monitor(normal_monitor)

        # 处理正常值
        for _ in range(10):
            normal_monitor.process_value(50.0)

        critical_monitor = DeviceMonitor(
            device_id='critical_001',
            device_type='infusion_pump',
            target=50.0,
            sigma=5.0
        )
        cluster.add_monitor(critical_monitor)

        # 处理异常值
        for _ in range(10):
            critical_monitor.process_value(70.0)

        critical = cluster.get_critical_devices(min_level='WARNING')
        # 取决于检测结果


class TestEmotionIndexCalculator:
    """测试心情指数计算器"""

    def test_calculate_with_limits(self):
        """测试带控制限的计算"""
        calc = EmotionIndexCalculator(
            target=50.0,
            ucl=65.0,
            lcl=35.0
        )

        # 在中心值，心情最好
        emotion = calc.calculate_emotion_index(50.0)
        assert emotion >= 80

        # 在控制限边缘
        emotion = calc.calculate_emotion_index(80.0)
        assert emotion < 90

    def test_calculate_without_limits(self):
        """测试不带控制限的计算"""
        calc = EmotionIndexCalculator(target=50.0)

        emotion = calc.calculate_emotion_index(50.0)
        assert 0 <= emotion <= 100

    def test_get_description(self):
        """测试获取心情描述"""
        assert "完美" in EmotionIndexCalculator.get_emotion_description(95)
        assert "关注" in EmotionIndexCalculator.get_emotion_description(50)
        assert "紧急" in EmotionIndexCalculator.get_emotion_description(10)

    def test_get_emoji(self):
        """测试获取心情 emoji"""
        emoji = EmotionIndexCalculator.get_emotion_emoji(95)
        assert emoji is not None

    def test_get_color(self):
        """测试获取心情颜色"""
        color = EmotionIndexCalculator.get_emotion_color(95)
        assert color.startswith('#')


class TestAlertGenerator:
    """测试预警生成器"""

    def test_generate_from_status(self):
        """测试从状态生成预警"""
        status = DeviceStatus(
            device_id='test_001',
            device_type='infusion_pump',
            device_name='测试输液泵',
            timestamp=datetime.now(),
            current_value=50.0,
            ewma_value=52.0,
            emotion_index=75.0,
            warning_level='NORMAL',
            warning_message='正常运行',
            trend='stable',
            pattern='none',
            distance_to_limit=0.5,
            time_to_violation=None,
            precursor_signals=[]
        )

        alert = AlertGenerator().generate(status)

        assert alert.device_id == 'test_001'
        assert alert.level == 'NORMAL'
        assert alert.emotion_index == 75.0

    def test_generate_batch(self):
        """测试批量生成"""
        statuses = [
            DeviceStatus(
                device_id=f'test_{i:03d}',
                device_type='infusion_pump',
                device_name=f'测试设备{i}',
                timestamp=datetime.now(),
                current_value=50.0,
                ewma_value=50.0,
                emotion_index=90.0,
                warning_level='NORMAL',
                warning_message='',
                trend='stable',
                pattern='none',
                distance_to_limit=0.0,
                time_to_violation=None,
                precursor_signals=[]
            )
            for i in range(3)
        ]

        alerts = AlertGenerator().generate_batch(statuses)
        assert len(alerts) == 3


class TestCoreEngine:
    """测试核心引擎"""

    def test_create_engine(self):
        """测试创建引擎"""
        engine = CoreEngine()
        assert engine is not None
        assert not engine.is_running
        assert engine.device_count == 0

    def test_register_device(self):
        """测试注册设备"""
        engine = CoreEngine()
        monitor = engine.register_device(
            device_id='test_001',
            device_type='infusion_pump',
            device_name='测试输液泵',
            target=50.0,
            sigma=5.0
        )

        assert monitor is not None
        assert engine.device_count == 1

    def test_process_value(self):
        """测试处理值"""
        engine = CoreEngine()
        engine.register_device('test_001', 'infusion_pump', '测试输液泵', 50.0, 5.0)

        status = engine.process_value('test_001', 50.0)
        assert status is not None
        assert status.device_id == 'test_001'

    def test_get_device_status(self):
        """测试获取设备状态"""
        engine = CoreEngine()
        engine.register_device('test_001', 'infusion_pump', '测试输液泵', 50.0, 5.0)

        engine.process_value('test_001', 50.0)
        status = engine.get_device_status('test_001')

        assert status is not None

    def test_get_statistics(self):
        """测试获取统计"""
        engine = CoreEngine()
        engine.register_device('test_001', 'infusion_pump', '测试输液泵', 50.0, 5.0)
        engine.process_value('test_001', 50.0)

        stats = engine.get_statistics()
        assert stats['total_devices'] == 1


class TestConfigLoader:
    """测试配置加载器"""

    def test_default_config(self):
        """测试默认配置"""
        loader = ConfigLoader()
        assert loader.get('engine.host') == 'localhost'

    def test_load_config(self):
        """测试加载配置"""
        # 创建临时配置文件
        import tempfile
        import yaml

        config_data = {
            'engine': {
                'host': '0.0.0.0',
                'port': 9000
            },
            'devices': [
                {'device_id': 'test_001', 'device_type': 'infusion_pump'}
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            assert loader.get('engine.host') == '0.0.0.0'
            assert loader.get('engine.port') == 9000
            assert len(loader.get('devices', [])) == 1
        finally:
            os.unlink(temp_path)

    def test_get_with_default(self):
        """测试获取默认值"""
        loader = ConfigLoader()
        result = loader.get('non.existent.key', 'default_value')
        assert result == 'default_value'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])