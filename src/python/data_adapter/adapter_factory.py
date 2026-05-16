"""
适配器工厂
统一创建各类数据适配器
"""

from typing import Dict, List, Any, Optional, Literal
from enum import Enum
import yaml
import logging

logger = logging.getLogger(__name__)


class AdapterType(Enum):
    """适配器类型枚举"""
    CSV = 'csv'
    STREAM = 'stream'
    API = 'api'
    NORMALIZER = 'normalizer'
    BUFFER = 'buffer'


class AdapterFactory:
    """统一创建各类数据适配器"""

    def __init__(self):
        """初始化适配器工厂"""
        self._adapters: Dict[str, Any] = {}
        self._configs: Dict[str, Dict] = {}

    def create_csv_loader(self, config: Dict[str, Any]) -> 'CSVDataLoader':
        """
        创建 CSV 数据加载器

        Args:
            config: 配置字典

        Returns:
            CSVDataLoader 实例
        """
        # Use absolute import within the data_adapter package context
        try:
            from .csv_loader import CSVDataLoader
        except ImportError:
            # Fallback for direct module loading (testing)
            from src.python.data_adapter.csv_loader import CSVDataLoader

        loader = CSVDataLoader(
            file_path=config.get('file_path', ''),
            device_id_col=config.get('device_id_col', 'device_id'),
            timestamp_col=config.get('timestamp_col', 'timestamp'),
            value_cols=config.get('value_cols')
        )
        self._adapters[f"csv_{config.get('name', 'default')}"] = loader
        return loader

    def create_stream_consumer(self, config: Dict[str, Any]) -> 'StreamDataConsumer':
        """
        创建流式数据消费者

        Args:
            config: 配置字典

        Returns:
            StreamDataConsumer 实例
        """
        from .stream_consumer import StreamDataConsumer

        consumer = StreamDataConsumer(
            buffer_size=config.get('buffer_size', 1000)
        )
        self._adapters[f"stream_{config.get('name', 'default')}"] = consumer
        return consumer

    def create_api_client(self, config: Dict[str, Any]) -> 'APIDataClient':
        """
        创建 API 数据客户端

        Args:
            config: 配置字典

        Returns:
            APIDataClient 实例
        """
        from .api_client import APIDataClient

        client = APIDataClient(
            base_url=config.get('base_url', ''),
            api_key=config.get('api_key'),
            timeout=config.get('timeout', 30.0)
        )
        self._adapters[f"api_{config.get('name', 'default')}"] = client
        return client

    def create_normalizer(self, config: Optional[Dict[str, Any]] = None) -> 'DataNormalizer':
        """
        创建数据标准化器

        Args:
            config: 可选的自定义映射配置

        Returns:
            DataNormalizer 实例
        """
        try:
            from .data_normalizer import DataNormalizer
        except ImportError:
            from src.python.data_adapter.data_normalizer import DataNormalizer

        normalizer = DataNormalizer(
            custom_mapping=config.get('custom_mapping') if config else None
        )
        self._adapters['normalizer_default'] = normalizer
        return normalizer

    def create_buffer(self, config: Dict[str, Any]) -> 'DataBuffer':
        """
        创建数据缓存

        Args:
            config: 配置字典

        Returns:
            DataBuffer 实例
        """
        try:
            from .data_buffer import DataBuffer
        except ImportError:
            from src.python.data_adapter.data_buffer import DataBuffer

        buffer = DataBuffer(
            max_size=config.get('max_size', 1000),
            window_seconds=config.get('window_seconds')
        )
        self._adapters[f"buffer_{config.get('name', 'default')}"] = buffer
        return buffer

    def load_config_from_yaml(self, config_path: str) -> Dict[str, Any]:
        """
        从 YAML 文件加载配置

        Args:
            config_path: 配置文件路径

        Returns:
            配置字典
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            self._configs.update(config)
            return config
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return {}

    def create_from_config(self, config: Dict[str, Any]) -> Any:
        """
        根据配置创建适配器

        Args:
            config: 配置字典，包含 type 字段

        Returns:
            适配器实例
        """
        adapter_type = config.get('type', '').lower()

        if adapter_type == 'csv':
            return self.create_csv_loader(config)
        elif adapter_type == 'stream':
            return self.create_stream_consumer(config)
        elif adapter_type == 'api':
            return self.create_api_client(config)
        elif adapter_type == 'normalizer':
            return self.create_normalizer(config)
        elif adapter_type == 'buffer':
            return self.create_buffer(config)
        else:
            raise ValueError(f"未知的适配器类型: {adapter_type}")

    def get_adapter(self, name: str) -> Optional[Any]:
        """
        获取已创建的适配器

        Args:
            name: 适配器名称

        Returns:
            适配器实例或 None
        """
        return self._adapters.get(name)

    def list_adapters(self) -> List[str]:
        """列出所有已创建的适配器"""
        return list(self._adapters.keys())

    def close_all(self) -> None:
        """关闭所有适配器"""
        for name, adapter in self._adapters.items():
            if hasattr(adapter, 'close'):
                adapter.close()
        self._adapters.clear()
        logger.info("已关闭所有适配器")

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            'adapter_count': len(self._adapters),
            'adapters': list(self._adapters.keys()),
            'config_count': len(self._configs)
        }