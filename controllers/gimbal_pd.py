"""外框位置伺服 PD 控制器（横摇通道）。

控制结构
--------
1. 横摇 PD 给出期望外框角
       alpha_des = -(tau_alpha / h) * (kp * phi + kd * p)
2. 外框位置伺服把期望角变成角速度指令
       alpha_dot_cmd = (alpha_des - alpha) / tau_alpha
3. 内框保持在 0°（cos(beta)=1，横摇控制权限最大）
       beta_dot_cmd = (0 - beta) / tau_beta

这里把外框伺服时间常数 tau_alpha 显式放在 alpha_des 中，使控制力矩在
伺服带宽内近似为 -(kp*phi + kd*p) + (h/tau_alpha)*alpha。
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from models.dgcmg import DualFrameCMG


@dataclass
class GimbalPDController:
    """带位置伺服、限幅和速率限幅的横摇 PD 控制器。"""

    cmg: DualFrameCMG
    kp: float = 200_000.0  # N·m/rad，横摇角刚度
    kd: float = 400_000.0  # N·m·s/rad，横摇阻尼
    tau_alpha: float = 0.1  # s，外框伺服时间常数
    tau_beta: float = 0.1  # s，内框回零时间常数
    alpha_rate_limit: float = 2.0  # rad/s
    beta_rate_limit: float = 2.0  # rad/s

    def __post_init__(self) -> None:
        if self.tau_alpha <= 0 or self.tau_beta <= 0:
            raise ValueError("servo time constants must be positive")
        if self.alpha_rate_limit <= 0 or self.beta_rate_limit <= 0:
            raise ValueError("rate limits must be positive")

    @property
    def h(self) -> float:
        return float(self.cmg.params.flywheel.spin_angular_momentum)

    @property
    def alpha_min(self) -> float:
        return float(self.cmg.params.alpha_min_rad)

    @property
    def alpha_max(self) -> float:
        return float(self.cmg.params.alpha_max_rad)

    def alpha_desired(self, phi: float, phi_dot: float) -> float:
        """由横摇 PD 给出期望外框角 [rad]，并限制在机械行程内。"""
        raw = -(self.tau_alpha / self.h) * (self.kp * phi + self.kd * phi_dot)
        return float(np.clip(raw, self.alpha_min, self.alpha_max))

    def rate_command(self, phi: float, phi_dot: float, alpha: float, beta: float) -> np.ndarray:
        """返回 [alpha_dot_cmd, beta_dot_cmd] [rad/s]。"""
        alpha_des = self.alpha_desired(phi, phi_dot)
        alpha_rate = (alpha_des - alpha) / self.tau_alpha
        alpha_rate = float(np.clip(alpha_rate, -self.alpha_rate_limit, self.alpha_rate_limit))
        beta_rate = (-beta) / self.tau_beta
        beta_rate = float(np.clip(beta_rate, -self.beta_rate_limit, self.beta_rate_limit))
        return np.array([alpha_rate, beta_rate], dtype=float)

    def is_saturated(self, phi: float, phi_dot: float, alpha: float, beta: float) -> tuple[bool, bool]:
        """返回外框、内框速率指令是否处于限幅状态。"""
        alpha_des = self.alpha_desired(phi, phi_dot)
        raw_alpha = (alpha_des - alpha) / self.tau_alpha
        raw_beta = (-beta) / self.tau_beta
        return (
            abs(raw_alpha) > self.alpha_rate_limit + 1e-12,
            abs(raw_beta) > self.beta_rate_limit + 1e-12,
        )
