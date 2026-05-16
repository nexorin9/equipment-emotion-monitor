"""
Precursor Detector - 前驱特征检测引擎

用于检测「即将超出控制限」的前驱信号，在设备真正报警前发出预警
"""

import sys
import os

# Add parent to path for absolute imports
_parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from precursor_detector.trend_analyzer import TrendAnalyzer
from precursor_detector.pattern_matcher import PrecursorPatternMatcher
from precursor_detector.early_warning_calculator import EarlyWarningCalculator
from precursor_detector.precursor_detector import PrecursorDetector

__all__ = [
    'TrendAnalyzer',
    'PrecursorPatternMatcher',
    'EarlyWarningCalculator',
    'PrecursorDetector'
]