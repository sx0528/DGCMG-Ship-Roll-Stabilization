"""船舶横摇模型参数。

单自由度横摇模型：
    (I_roll + A_roll) * phi'' + B_roll * phi' + C_roll * phi = M_wave(t)

其中：
    I_roll = m * k_xx^2          船体横摇转动惯量
    A_roll = added_inertia_ratio * I_roll  附加转动惯量
    C_roll = m * g * GM          静稳性恢复刚度
    B_roll = 2 * zeta * sqrt(C_roll * (I_roll + A_roll))  线性阻尼

默认参数对应一艘约 1200 t 的通用船舶，横摇固有周期约 11.7 s。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math


@dataclass(frozen=True)
class ShipRollParameters:
    """单自由度船舶横摇参数（SI 单位）。"""

    name: str = "Generic 1200 t ship"
    mass: float = 1.2e6          # 船舶质量 [kg]
    g: float = 9.81              # 重力加速度 [m/s^2]
    gm: float = 1.0              # 初稳性高 GM [m]
    k_xx: float = 5.3            # 横摇惯性半径 [m]
    added_inertia_ratio: float = 0.2   # 附加转动惯量占船体转动惯量的比例
    damping_ratio: float = 0.05  # 线性等效阻尼比

    def __post_init__(self) -> None:
        if self.mass <= 0:
            raise ValueError("mass must be positive")
        if self.g <= 0:
            raise ValueError("g must be positive")
        if self.gm <= 0:
            raise ValueError("gm must be positive")
        if self.k_xx <= 0:
            raise ValueError("k_xx must be positive")
        if self.added_inertia_ratio < 0:
            raise ValueError("added_inertia_ratio must be non-negative")
        if not 0.0 <= self.damping_ratio < 1.0:
            raise ValueError("damping_ratio must be in [0, 1)")

    @property
    def roll_inertia(self) -> float:
        """船体横摇转动惯量 [kg*m^2]。"""
        return self.mass * self.k_xx ** 2

    @property
    def added_inertia(self) -> float:
        """附加横摇转动惯量 [kg*m^2]。"""
        return self.added_inertia_ratio * self.roll_inertia

    @property
    def effective_inertia(self) -> float:
        """总有效横摇转动惯量 [kg*m^2]。"""
        return self.roll_inertia + self.added_inertia

    @property
    def restoring_coefficient(self) -> float:
        """静稳性恢复刚度 C_roll [N*m/rad]。"""
        return self.mass * self.g * self.gm

    @property
    def damping_coefficient(self) -> float:
        """线性横摇阻尼系数 B_roll [N*m*s/rad]。"""
        return 2.0 * self.damping_ratio * math.sqrt(
            self.restoring_coefficient * self.effective_inertia
        )

    @property
    def natural_frequency(self) -> float:
        """无阻尼横摇固有频率 [rad/s]。"""
        return math.sqrt(self.restoring_coefficient / self.effective_inertia)

    @property
    def natural_period(self) -> float:
        """无阻尼横摇固有周期 [s]。"""
        return 2.0 * math.pi / self.natural_frequency

    def to_dict(self) -> dict[str, float | str]:
        """返回可用于 JSON 序列化的参数字典。"""
        data = asdict(self)
        data.update(
            {
                "roll_inertia_kg_m2": self.roll_inertia,
                "added_inertia_kg_m2": self.added_inertia,
                "effective_inertia_kg_m2": self.effective_inertia,
                "restoring_coefficient_N_m_per_rad": self.restoring_coefficient,
                "damping_coefficient_N_m_s_per_rad": self.damping_coefficient,
                "natural_frequency_rad_per_s": self.natural_frequency,
                "natural_period_s": self.natural_period,
            }
        )
        return data
