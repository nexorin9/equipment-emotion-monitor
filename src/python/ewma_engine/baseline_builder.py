"""
Baseline Builder - 基线构建器

从历史数据建立设备正常波动基线
"""

import numpy as np
from typing import Optional, List, Dict
from .ewma_chart import EWMAChart
from .control_limit import ControlLimitCalculator


class BaselineBuilder:
    """设备正常波动基线构建器"""

    def __init__(self, lambda_: float = 0.3, target: Optional[float] = None):
        """
        初始化基线构建器

        Args:
            lambda_: EWMA 平滑系数
            target: 目标值（可选）
        """
        self.lambda_ = lambda_
        self.target = target
        self.ewma_chart = EWMAChart(lambda_=lambda_, target=target)
        self.control_limit_calc = ControlLimitCalculator(lambda_=lambda_)

        # 基线参数
        self.baseline_mean: Optional[float] = None
        self.baseline_sigma: Optional[float] = None
        self.baseline_ucl: Optional[float] = None
        self.baseline_lcl: Optional[float] = None
        self.baseline_cl: Optional[float] = None

        # 统计数据
        self.baseline_stats: Dict[str, float] = {}

    def build_from_history(
        self,
        data: np.ndarray,
        use_median: bool = False
    ) -> Dict[str, float]:
        """
        从历史数据建立基线

        Args:
            data: 历史数据数组
            use_median: 是否使用中位数作为中心（对异常值更鲁棒）

        Returns:
            dict: 基线参数
        """
        # 计算中心 tendency
        if use_median:
            center = float(np.median(data))
        else:
            center = float(np.mean(data))

        self.target = center
        self.ewma_chart.target = center

        # 计算 sigma
        self.baseline_sigma = float(np.std(data, ddof=1))
        self.control_limit_calc.sigma = self.baseline_sigma

        # 更新 EWMA 序列
        self.ewma_chart.update_batch(data.tolist())

        # 计算稳态控制限
        self.baseline_ucl, self.baseline_lcl, self.baseline_cl = \
            self.control_limit_calc.compute_steady_state_limits(target=center)

        # 存储统计数据
        self.baseline_mean = center
        self.baseline_stats = {
            'mean': float(np.mean(data)),
            'median': float(np.median(data)),
            'std': float(np.std(data, ddof=1)),
            'min': float(np.min(data)),
            'max': float(np.max(data)),
            'q25': float(np.percentile(data, 25)),
            'q75': float(np.percentile(data, 75)),
            'n': len(data)
        }

        return self.get_baseline_params()

    def build_from_ewma(self, ewma_values: List[float]) -> Dict[str, float]:
        """
        从已有的 EWMA 序列建立基线

        Args:
            ewma_values: EWMA 值序列

        Returns:
            dict: 基线参数
        """
        if len(ewma_values) < 10:
            raise ValueError("Need at least 10 EWMA values to build baseline")

        ewma_array = np.array(ewma_values)
        self.baseline_mean = float(np.mean(ewma_array))
        self.baseline_sigma = float(np.std(ewma_array, ddof=1))

        self.control_limit_calc.sigma = self.baseline_sigma
        self.baseline_ucl, self.baseline_lcl, self.baseline_cl = \
            self.control_limit_calc.compute_steady_state_limits(target=self.baseline_mean)

        return self.get_baseline_params()

    def get_baseline_params(self) -> Dict[str, float]:
        """
        获取基线参数

        Returns:
            dict: 包含 target, sigma, UCL, LCL, CL 的字典
        """
        return {
            'target': self.baseline_mean or self.target,
            'sigma': self.baseline_sigma or 0.0,
            'ucl': self.baseline_ucl or 0.0,
            'lcl': self.baseline_lcl or 0.0,
            'cl': self.baseline_cl or self.target,
        }

    def get_baseline_stats(self) -> Dict[str, float]:
        """获取基线统计数据"""
        return self.baseline_stats.copy()

    def is_stable(self, data: np.ndarray, threshold: float = 0.05) -> bool:
        """
        检查数据是否稳定（符合基线）

        Args:
            data: 待检测数据
            threshold: 异常比例阈值（默认 5%）

        Returns:
            bool: True 如果数据稳定
        """
        if self.baseline_ucl is None or self.baseline_lcl is None:
            return False

        violations = np.sum((data > self.baseline_ucl) | (data < self.baseline_lcl))
        violation_rate = violations / len(data)

        return violation_rate <= threshold

    def compute_capable(self, usl: float, lsl: float) -> Dict[str, float]:
        """
        计算过程能力指数 Cp 和 Cpk

        Args:
            usl: 规格上限
            lsl: 规格下限

        Returns:
            dict: 包含 Cp 和 Cpk 的字典
        """
        if self.baseline_sigma is None or self.baseline_mean is None:
            return {'cp': 0.0, 'cpk': 0.0}

        cp = (usl - lsl) / (6 * self.baseline_sigma)

        cpu = (usl - self.baseline_mean) / (3 * self.baseline_sigma)
        cpl = (self.baseline_mean - lsl) / (3 * self.baseline_sigma)
        cpk = min(cpu, cpl)

        return {
            'cp': cp,
            'cpk': cpk,
            'cpu': cpu,
            'cpl': cpl
        }

    def export_config(self) -> Dict:
        """
        导出基线配置（用于持久化）

        Returns:
            dict: 基线配置字典
        """
        return {
            'lambda': self.lambda_,
            'target': self.target,
            'baseline_params': self.get_baseline_params(),
            'baseline_stats': self.baseline_stats
        }

    def load_config(self, config: Dict):
        """
        从配置加载基线参数

        Args:
            config: 基线配置字典
        """
        self.lambda_ = config.get('lambda', self.lambda_)
        self.target = config.get('target')

        params = config.get('baseline_params', {})
        self.baseline_mean = params.get('target')
        self.baseline_sigma = params.get('sigma')
        self.baseline_ucl = params.get('ucl')
        self.baseline_lcl = params.get('lcl')
        self.baseline_cl = params.get('cl')

        self.control_limit_calc.sigma = self.baseline_sigma