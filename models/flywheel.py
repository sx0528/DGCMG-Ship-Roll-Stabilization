"""飞轮参数与角动量。"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FlywheelParameters:
    """飞轮参数（SI 单位）。

    采用用户确认的方案 A：以目标角动量 h 为设计指标，按 CAD 尺寸/质量
    估算飞轮自转惯量 J_s，再由 h 反算等效自转速度。CAD 图中的
    3000 r/min 与 h=750 N·m·s 不自洽，作为待修正项保留在
    ``cad_reference_speed_rpm`` 中，不参与本阶段模型计算。
    """

    mass_kg: float = 22.8
    radius_m: float = 0.15
    thickness_m: float = 0.04
    target_angular_momentum: float = 750.0
    cad_reference_speed_rpm: float = 3000.0

    def __post_init__(self) -> None:
        if self.mass_kg <= 0.0 or self.radius_m <= 0.0 or self.thickness_m < 0.0:
            raise ValueError("flywheel mass/radius must be positive and thickness non-negative")
        if self.target_angular_momentum <= 0.0:
            raise ValueError("target_angular_momentum must be positive")

    @property
    def inertia_spin_kg_m2(self) -> float:
        """绕自转轴（内框 y 轴）的转动惯量，按实心圆盘估算。"""
        return 0.5 * self.mass_kg * self.radius_m**2

    @property
    def inertia_transverse_kg_m2(self) -> float:
        """绕直径的横向转动惯量，按实心圆柱估算。"""
        return 0.25 * self.mass_kg * self.radius_m**2 + (
            self.mass_kg * self.thickness_m**2 / 12.0
        )

    @property
    def angular_momentum(self) -> float:
        """转子自转角动量 [N·m·s]。"""
        return self.target_angular_momentum

    @property
    def omega_spin_rad_s(self) -> float:
        """为达到目标角动量所需的等效自转角速度 [rad/s]。"""
        return self.target_angular_momentum / self.inertia_spin_kg_m2

    @property
    def speed_rpm(self) -> float:
        """等效自转速度 [r/min]（方案 A 的反算值）。"""
        return self.omega_spin_rad_s * 60.0 / (2.0 * np.pi)

    @property
    def cad_reference_angular_momentum(self) -> float:
        """CAD 标注 3000 r/min 时实际对应的角动量 [N·m·s]，用于提醒。"""
        omega = self.cad_reference_speed_rpm * 2.0 * np.pi / 60.0
        return self.inertia_spin_kg_m2 * omega

    @property
    def inertia_inner_kg_m2(self) -> np.ndarray:
        """转子在内框坐标系中的惯量张量 diag(Jt, Js, Jt)。"""
        return np.diag(
            [
                self.inertia_transverse_kg_m2,
                self.inertia_spin_kg_m2,
                self.inertia_transverse_kg_m2,
            ]
        )

    @property
    def spin_angular_momentum(self) -> float:
        """h = J_s * Omega [N·m·s]。"""
        return self.inertia_spin_kg_m2 * self.omega_spin_rad_s
