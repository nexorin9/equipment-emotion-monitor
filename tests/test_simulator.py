"""
测试数据模拟器模块
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_simulator import (
    DeviceSimulator, InfusionPumpSimulator, MonitorSimulator,
    AnesthesiaMachineSimulator, DataSimulator, SimulatorParams, DeviceConfig
)


class TestDeviceSimulator:
    """测试设备模拟器基类"""

    def test_generate_single_reading(self):
        """测试生成单个读数"""
        config = DeviceConfig(
            device_id="TEST001",
            device_type="test",
            device_name="测试设备",
            params={
                'value': SimulatorParams(mean=100, std=10, period=60, amplitude=5, noise_level=0.1)
            },
            sample_interval=60
        )
        simulator = DeviceSimulator(config)
        reading = simulator.generate_single_reading(0)

        assert 'value' in reading
        assert isinstance(reading['value'], float)

    def test_generate_stream(self):
        """测试流式数据生成"""
        config = DeviceConfig(
            device_id="TEST001",
            device_type="test",
            device_name="测试设备",
            params={
                'value': SimulatorParams(mean=100, std=10, period=0, amplitude=0, noise_level=0.1)
            },
            sample_interval=60
        )
        simulator = DeviceSimulator(config)

        readings = list(simulator.generate_stream(180))  # 3分钟数据
        assert len(readings) == 3
        assert 'timestamp' in readings[0]
        assert 'device_id' in readings[0]


class TestInfusionPumpSimulator:
    """测试输液泵模拟器"""

    def test_create_default(self):
        """测试创建默认输液泵"""
        pump = InfusionPumpSimulator.create_default("PUMP001")
        assert pump.config.device_id == "PUMP001"
        assert pump.config.device_type == "infusion_pump"
        assert 'drip_rate' in pump.config.params
        assert 'pressure' in pump.config.params

    def test_generate_data(self):
        """测试数据生成"""
        pump = InfusionPumpSimulator.create_default("PUMP001")
        reading = pump.generate_single_reading(0)

        assert 'drip_rate' in reading
        assert 'remaining_volume' in reading
        assert 'pressure' in reading
        # 滴速应该接近60
        assert 40 < reading['drip_rate'] < 80


class TestMonitorSimulator:
    """测试监护仪模拟器"""

    def test_create_default(self):
        """测试创建默认监护仪"""
        monitor = MonitorSimulator.create_default("MON001")
        assert monitor.config.device_id == "MON001"
        assert monitor.config.device_type == "monitor"
        assert 'heart_rate' in monitor.config.params
        assert 'spo2' in monitor.config.params

    def test_generate_data(self):
        """测试数据生成"""
        monitor = MonitorSimulator.create_default("MON001")
        reading = monitor.generate_single_reading(0)

        assert 'heart_rate' in reading
        assert 'spo2' in reading
        # 血氧应该接近98
        assert 90 < reading['spo2'] < 100


class TestAnesthesiaMachineSimulator:
    """测试麻醉机模拟器"""

    def test_create_default(self):
        """测试创建默认麻醉机"""
        machine = AnesthesiaMachineSimulator.create_default("ANE001")
        assert machine.config.device_id == "ANE001"
        assert machine.config.device_type == "anesthesia_machine"
        assert 'airflow' in machine.config.params
        assert 'pressure' in machine.config.params

    def test_generate_data(self):
        """测试数据生成"""
        machine = AnesthesiaMachineSimulator.create_default("ANE001")
        reading = machine.generate_single_reading(0)

        assert 'airflow' in reading
        assert 'pressure' in reading
        assert 'oxygen_concentration' in reading


class TestDataSimulator:
    """测试数据模拟器主类"""

    def test_add_device(self):
        """测试添加设备"""
        simulator = DataSimulator()
        pump = InfusionPumpSimulator.create_default()
        simulator.add_device(pump)

        assert len(simulator.devices) == 1
        assert simulator.devices[0].config.device_id == "INF001"

    def test_get_device_configs(self):
        """测试获取设备配置"""
        simulator = DataSimulator()
        simulator.add_device(InfusionPumpSimulator.create_default())
        simulator.add_device(MonitorSimulator.create_default())

        configs = simulator.get_device_configs()
        assert len(configs) == 2
        assert configs[0]['device_type'] == 'infusion_pump'
        assert configs[1]['device_type'] == 'monitor'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])