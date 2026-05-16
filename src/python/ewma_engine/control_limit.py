"""
Control Limit Calculator - 控制限计算器

计算 EWMA 控制图的 UCL (Upper Control Limit)、
LCL (Lower Control Limit) 和 CL (Center Line)
"""

import numpy as np
from typing import Optional


class ControlLimitCalculator:
    """EWMA 控制限计算器"""

    def __init__(self, lambda_: float, sigma: Optional[float] = None):
        """
        初始化控制限计算器

        Args:
            lambda_: EWMA 平滑系数
            sigma: 标准差（可选，如果为 None 则从数据中估算）
        """
        self.lambda_ = lambda_
        self.sigma = sigma
        self._ucl: Optional[float] = None
        self._lcl: Optional[float] = None
        self._cl: Optional[float] = None

    def set_sigma_from_data(self, data: np.ndarray) -> float:
        """
        从数据估算 sigma

        Args:
            data: 数据数组

        Returns:
            float: 估算的 sigma 值
        """
        self.sigma = float(np.std(data, ddof=1))
        return self.sigma

    def compute_control_limits(
        self,
        target: float,
        n: int = 1,
        k: float = 3.0
    ) -> tuple[float, float, float]:
        """
        计算 EWMA 控制限

        使用标准公式：
        UCL = target + k * sigma * sqrt((lambda_ / (2 - lambda_)) * (1 - (1 - lambda_)^(2n)))
        LCL = target - k * sigma * sqrt((lambda_ / (2 - lambda_)) * (1 - (1 - lambda_)^(2n)))
        CL = target

        Args:
            target: 目标值/中心线
            n: 观测序号（从 1 开始）
            k: 控制限系数（默认 3σ）

        Returns:
            tuple: (UCL, LCL, CL)
        """
        if self.sigma is None:
            raise ValueError("sigma must be set before computing control limits")

        # 方差因子
        variance_factor = self.lambda_ / (2 - self.lambda_)
        # 累积效应因子
        if n == 1:
            cumulative_factor = variance_factor
        else:
            cumulative_factor = variance_factor * (1 - (1 - self.lambda_) ** (2 * n))

        sigma_ewma = self.sigma * np.sqrt(cumulative_factor)

        self._ucl = target + k * sigma_ewma
        self._lcl = target - k * sigma_ewma
        self._cl = target

        return self._ucl, self._lcl, self._cl

    def compute_steady_state_limits(
        self,
        target: float,
        k: float = 3.0
    ) -> tuple[float, float, float]:
        """
        计算稳态（长期）控制限

        当 n → ∞ 时，极限控制限为：
        UCL = target + k * sigma * sqrt(lambda_ / (2 - lambda_))
        LCL = target - k * sigma * sqrt(lambda_ / (2 - lambda_))

        Args:
            target: 目标值/中心线
            k: 控制限系数（默认 3σ）

        Returns:
            tuple: (UCL, LCL, CL)
        """
        if self.sigma is None:
            raise ValueError("sigma must be set before computing control limits")

        sigma_ewma = self.sigma * np.sqrt(self.lambda_ / (2 - self.lambda_))

        self._ucl = target + k * sigma_ewma
        self._lcl = target - k * sigma_ewma
        self._cl = target

        return self._ucl, self._lcl, self._cl

    def get_ucl(self) -> Optional[float]:
        """获取上控制限"""
        return self._ucl

    def get_lcl(self) -> Optional[float]:
        """获取下控制限"""
        return self._lcl

    def get_cl(self) -> Optional[float]:
        """获取中心线"""
        return self._cl

    def is_out_of_control(
        self,
        ewma_value: float,
        ucl: Optional[float] = None,
        lcl: Optional[float] = None
    ) -> bool:
        """
        检查 EWMA 值是否超出控制限

        Args:
            ewma_value: EWMA 值
            ucl: 上控制限（可选，使用预设值）
            lcl: 下控制限（可选，使用预设值）

        Returns:
            bool: True 如果超出控制限
        """
        if ucl is None:
            ucl = self._ucl
        if lcl is None:
            lcl = self._lcl

        if ucl is None or lcl is None:
            return False

        return ewma_value > ucl or ewma_value < lcl

    def get_distance_to_limits(self, ewma_value: float) -> dict[str, float]:
        """
        计算 EWMA 值到控制限的距离

        Args:
            ewma_value: EWMA 值

        Returns:
            dict: 包含到 UCL 和 LCL 距离的字典
        """
        if self._ucl is None or self._lcl is None:
            return {'to_ucl': 0.0, 'to_lcl': 0.0}

        return {
            'to_ucl': self._ucl - ewma_value,
            'to_lcl': ewma_value - self._lcl
        }

    @staticmethod
    def compute_sigma_from_range(data: np.ndarray, d2: float = 1.128) -> float:
        """
        从极差估算 sigma（适用于子组数据）

        Args:
            data: 子组数据数组
            d2: d2 常数（默认用于子组大小为 2）

        Returns:
            float: 估算的 sigma
        """
        if len(data) < 2:
            return 0.0

        ranges = np.abs(np.diff(data))
        r_bar = np.mean(ranges)

        return r_bar / d2

    @staticmethod
    def compute_sigma_from_mr(data: np.ndarray, d2: float = 1.128) -> float:
        """
        从移动极差估算 sigma

        Args:
            data: 数据数组
            d2: d2 常数

        Returns:
            float: 估算的 sigma
        """
        if len(data) < 2:
            return 0.0

        mr = np.abs(np.diff(data))
        mr_bar = np.mean(mr)

        return mr_bar / d2