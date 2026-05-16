"""
配置加载器

从 YAML/JSON 文件加载配置
"""

import yaml
import json
from typing import Dict, Any, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ConfigLoader:
    """配置加载器"""

    DEFAULT_CONFIG = {
        'engine': {
            'host': 'localhost',
            'port': 8765,
            'enable_push': True,
            'log_level': 'INFO'
        },
        'devices': [],
        'ewma': {
            'lambda_': 0.3,
            'k': 3.0
        },
        'precursor': {
            'attention_threshold': 0.5,
            'warning_threshold': 0.7,
            'urgent_threshold': 0.9
        },
        'push': {
            'enabled': True,
            'host': 'localhost',
            'port': 8765
        }
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置加载器

        Args:
            config_path: 配置文件路径（可选）
        """
        self.config_path = config_path
        self._config: Dict[str, Any] = self.DEFAULT_CONFIG.copy()

        if config_path:
            self.load(config_path)

    def load(self, config_path: str) -> bool:
        """
        加载配置文件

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
                if path.suffix in ['.yaml', '.yml']:
                    self._config = yaml.safe_load(f) or {}
                else:
                    self._config = json.load(f)

            self.config_path = config_path
            logger.info(f"已加载配置: {config_path}")
            return True
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键（支持点号分隔，如 'engine.host'）
            default: 默认值

        Returns:
            配置值或默认值
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default

        return value

    def get_section(self, section: str) -> Dict[str, Any]:
        """
        获取配置节

        Args:
            section: 节名称

        Returns:
            配置节字典
        """
        return self._config.get(section, {})

    @property
    def config(self) -> Dict[str, Any]:
        """获取完整配置"""
        return self._config

    def merge(self, other_config: Dict[str, Any]) -> None:
        """
        合并配置

        Args:
            other_config: 要合并的配置字典
        """
        self._deep_merge(self._config, other_config)

    def _deep_merge(self, base: Dict, update: Dict) -> None:
        """深度合并字典"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def save(self, output_path: Optional[str] = None) -> bool:
        """
        保存配置到文件

        Args:
            output_path: 输出路径（可选，默认使用加载时的路径）

        Returns:
            bool: 是否成功保存
        """
        path = output_path or self.config_path
        if not path:
            logger.error("未指定输出路径")
            return False

        try:
            output_path_obj = Path(path)
            with open(output_path_obj, 'w', encoding='utf-8') as f:
                if output_path_obj.suffix in ['.yaml', '.yml']:
                    yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False)
                else:
                    json.dump(self._config, f, ensure_ascii=False, indent=2)

            logger.info(f"已保存配置: {path}")
            return True
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
            return False

    def validate(self) -> tuple:
        """
        验证配置

        Returns:
            (bool, list): 是否有效，错误列表
        """
        errors = []

        # 验证设备配置
        devices = self.get('devices', [])
        for i, device in enumerate(devices):
            if 'device_id' not in device:
                errors.append(f"设备 {i}: 缺少 device_id")
            if 'device_type' not in device:
                errors.append(f"设备 {i}: 缺少 device_type")

        # 验证 EWMA 参数
        lambda_ = self.get('ewma.lambda_', 0.3)
        if not 0 < lambda_ <= 1:
            errors.append(f"EWMA lambda_ 必须介于 0 和 1 之间，当前值: {lambda_}")

        return len(errors) == 0, errors


def load_config(config_path: str) -> Optional[Dict[str, Any]]:
    """
    便捷函数：加载配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典或 None
    """
    loader = ConfigLoader(config_path)
    return loader.config if loader.config_path else None