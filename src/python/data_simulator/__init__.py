"""
设备时序数据模拟器 - 生成输液泵、监护仪、麻醉机的模拟时序数据
支持 CSV 文件输出和实时流式输出两种模式
"""
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable, Iterator
from datetime import datetime, timedelta
import csv
import os


@dataclass
class SimulatorParams:
    """模拟器参数配置"""
    mean: float = 0.0
    std: float = 1.0
    period: float = 0.0  # 周期性波动周期（秒），0表示无周期
    amplitude: float = 0.0  # 周期性波动幅度
    noise_level: float = 0.1  # 噪声水平


@dataclass
class DeviceConfig:
    """设备配置"""
    device_id: str
    device_type: str
    device_name: str
    params: Dict[str, SimulatorParams]
    sample_interval: int = 60  # 采样间隔（秒）


class DeviceSimulator:
    """设备模拟器基类"""

    def __init__(self, config: DeviceConfig):
        self.config = config
        self.timestamps: List[datetime] = []
        self.data: Dict[str, List[float]] = {k: [] for k in config.params.keys()}
        self.start_time = datetime.now()

    def generate_single_reading(self, t: float) -> Dict[str, float]:
        """生成单个时间点的数据"""
        result = {}
        for param_name, params in self.config.params.items():
            # 基础值
            value = params.mean
            # 添加周期性波动
            if params.period > 0:
                value += params.amplitude * np.sin(2 * np.pi * t / params.period)
            # 添加噪声
            value += np.random.normal(0, params.noise_level * params.std)
            result[param_name] = value
        return result

    def generate_stream(self, duration_seconds: int, callback: Optional[Callable] = None) -> Iterator[Dict]:
        """生成流式数据"""
        t = 0
        while t < duration_seconds:
            reading = self.generate_single_reading(t)
            reading['timestamp'] = (self.start_time + timedelta(seconds=t)).isoformat()
            reading['device_id'] = self.config.device_id
            reading['device_type'] = self.config.device_type
            reading['device_name'] = self.config.device_name

            if callback:
                callback(reading)
            yield reading
            t += self.config.sample_interval

    def generate_to_csv(self, output_path: str, duration_days: int = 7):
        """生成数据并保存到CSV文件"""
        total_seconds = duration_days * 24 * 3600
        num_records = total_seconds // self.config.sample_interval

        fieldnames = ['timestamp', 'device_id', 'device_type', 'device_name'] + list(self.config.params.keys())

        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for t in range(0, total_seconds, self.config.sample_interval):
                reading = self.generate_single_reading(t)
                reading['timestamp'] = (self.start_time + timedelta(seconds=t)).isoformat()
                reading['device_id'] = self.config.device_id
                reading['device_type'] = self.config.device_type
                reading['device_name'] = self.config.device_name
                writer.writerow(reading)


class InfusionPumpSimulator(DeviceSimulator):
    """输液泵模拟器

    参数:
    - drip_rate: 滴速 (滴/分钟)
    - remaining_volume: 剩余液量 (mL)
    - pressure: 压力传感器读数 (mmHg)
    """

    @classmethod
    def create_default(cls, device_id: str = "INF001") -> 'InfusionPumpSimulator':
        config = DeviceConfig(
            device_id=device_id,
            device_type="infusion_pump",
            device_name="输液泵",
            params={
                'drip_rate': SimulatorParams(mean=60, std=5, period=0, amplitude=0, noise_level=0.1),
                'remaining_volume': SimulatorParams(mean=500, std=0, period=0, amplitude=0, noise_level=0.05),
                'pressure': SimulatorParams(mean=150, std=10, period=300, amplitude=20, noise_level=0.15),
            },
            sample_interval=60
        )
        return cls(config)


class MonitorSimulator(DeviceSimulator):
    """监护仪模拟器

    参数:
    - heart_rate: 心率 (次/分钟)
    - spo2: 血氧饱和度 (%)
    - blood_pressure_sys: 收缩压 (mmHg)
    - blood_pressure_dia: 舒张压 (mmHg)
    - respiratory_rate: 呼吸率 (次/分钟)
    """

    @classmethod
    def create_default(cls, device_id: str = "MON001") -> 'MonitorSimulator':
        config = DeviceConfig(
            device_id=device_id,
            device_type="monitor",
            device_name="监护仪",
            params={
                'heart_rate': SimulatorParams(mean=75, std=8, period=60, amplitude=5, noise_level=0.1),
                'spo2': SimulatorParams(mean=98, std=1, period=0, amplitude=0, noise_level=0.02),
                'blood_pressure_sys': SimulatorParams(mean=120, std=10, period=600, amplitude=8, noise_level=0.08),
                'blood_pressure_dia': SimulatorParams(mean=80, std=8, period=600, amplitude=5, noise_level=0.08),
                'respiratory_rate': SimulatorParams(mean=18, std=2, period=120, amplitude=1, noise_level=0.1),
            },
            sample_interval=30
        )
        return cls(config)


class AnesthesiaMachineSimulator(DeviceSimulator):
    """麻醉机模拟器

    参数:
    - airflow: 气流量 (L/min)
    - pressure: 气道压力 (cmH2O)
    - oxygen_concentration: 氧气浓度 (%)
    - tidal_volume: 潮气量 (mL)
    """

    @classmethod
    def create_default(cls, device_id: str = "ANE001") -> 'AnesthesiaMachineSimulator':
        config = DeviceConfig(
            device_id=device_id,
            device_type="anesthesia_machine",
            device_name="麻醉机",
            params={
                'airflow': SimulatorParams(mean=5, std=0.5, period=120, amplitude=1, noise_level=0.1),
                'pressure': SimulatorParams(mean=15, std=2, period=60, amplitude=3, noise_level=0.12),
                'oxygen_concentration': SimulatorParams(mean=50, std=2, period=0, amplitude=0, noise_level=0.03),
                'tidal_volume': SimulatorParams(mean=450, std=30, period=60, amplitude=20, noise_level=0.08),
            },
            sample_interval=30
        )
        return cls(config)


class DataSimulator:
    """数据模拟器主类 - 统一调度多设备模拟"""

    def __init__(self):
        self.devices: List[DeviceSimulator] = []
        self.output_dir = "data"

    def add_device(self, device: DeviceSimulator):
        """添加设备"""
        self.devices.append(device)

    def generate_all_to_csv(self, output_dir: Optional[str] = None, duration_days: int = 7):
        """生成所有设备的数据到CSV"""
        if output_dir:
            self.output_dir = output_dir

        for device in self.devices:
            device_type = device.config.device_type
            device_id = device.config.device_id
            filename = f"{device_type}_{device_id}_{duration_days}days.csv"
            output_path = os.path.join(self.output_dir, filename)
            device.generate_to_csv(output_path, duration_days)
            print(f"Generated: {output_path}")

    def generate_all_stream(self, duration_seconds: int, callback: Optional[Callable] = None):
        """生成所有设备的流式数据"""
        for device in self.devices:
            for reading in device.generate_stream(duration_seconds, callback):
                yield {
                    **reading,
                    'source_device_id': device.config.device_id
                }

    def get_device_configs(self) -> List[Dict]:
        """获取所有设备配置"""
        return [
            {
                'device_id': d.config.device_id,
                'device_type': d.config.device_type,
                'device_name': d.config.device_name,
                'params': list(d.config.params.keys()),
                'sample_interval': d.config.sample_interval
            }
            for d in self.devices
        ]


if __name__ == "__main__":
    # 演示用法
    simulator = DataSimulator()
    simulator.add_device(InfusionPumpSimulator.create_default("INF001"))
    simulator.add_device(MonitorSimulator.create_default("MON001"))
    simulator.add_device(AnesthesiaMachineSimulator.create_default("ANE001"))

    # 生成示例数据
    simulator.generate_all_to_csv("data", duration_days=1)

    print("Device configs:")
    for cfg in simulator.get_device_configs():
        print(f"  {cfg['device_id']} ({cfg['device_name']}): {cfg['params']}")