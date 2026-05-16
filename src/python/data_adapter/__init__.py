"""
多源数据接入适配器
支持 CSV 文件、模拟数据流、REST API 三种数据输入方式
"""

from .csv_loader import CSVDataLoader
from .stream_consumer import StreamDataConsumer
from .api_client import APIDataClient
from .data_normalizer import DataNormalizer
from .data_buffer import DataBuffer
from .adapter_factory import AdapterFactory

__all__ = [
    'CSVDataLoader',
    'StreamDataConsumer',
    'APIDataClient',
    'DataNormalizer',
    'DataBuffer',
    'AdapterFactory'
]