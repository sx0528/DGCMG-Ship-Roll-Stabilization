"""双框架控制力矩陀螺（DGCMG）动力学模型。

坐标系约定
----------
B: 船体坐标系，x 沿船体纵轴（横摇轴），y 指向左舷，z 向上，右手系。
O: 外框坐标系，绕 B 的 z 轴旋转 alpha。
I: 内框坐标系，绕 O 的 x 轴旋转 beta。
飞轮自转轴: 内框 y 轴，自转角速度 Omega（常数）。

主要模型
--------
1. 控制用转子主导模型:
   H = h s_B, h = J_s Omega
   tau = -dH/dt|_I = -h (alpha_dot e_z x s_B + beta_dot x_O x s_B)
         - omega_b x h s_B
2. 完整角动量校核模型:
   在 H 中额外计入飞轮横向惯量 J_t、内框惯量 I_i 和外框惯量 I_o，
   并用解析导数计算反作用力矩。用于评估框架惯量的影响。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from models.flywheel import FlywheelParameters
from models.gimbal import (
    EZ,
    flywheel_axis,
    outer_axis_x,
    rot_x,
    rot_z,
    rotation_matrices,
    skew,
)


@dataclass(frozen=True)
class CMGParameters:
    """DGCMG 参数。

    框架惯量默认值是按 CAD 外形尺寸、估算质量（外框约 4.5 kg、内框约
    2.5 kg）得到的等效主惯量，仅用于完整角动量校核；控制力矩映射主要
    由飞轮角动量 h 决定。后续拿到 CAD 质量属性后应替换这些估算值。
    """

    flywheel: FlywheelParameters = field(default_factory=FlywheelParameters)
    outer_inertia_diag: tuple[float, float, float] = (0.060, 0.120, 0.100)
    inner_inertia_diag: tuple[float, float, float] = (0.040, 0.050, 0.050)
    alpha_min_deg: float = -60.0
    alpha_max_deg: float = 60.0
    beta_min_deg: float = -90.0
    beta_max_deg: float = 90.0
    beta_soft_limit_deg: float = 85.0
    # P2 单框架对照中曾出现 |δ̇|≈2.35 rad/s，但那不是 CAD/电机选型给出的
    # 本机指标；框架速度限值待电机选型后再填，默认不设限。
    alpha_dot_soft_limit_rad_s: float | None = None
    beta_dot_soft_limit_rad_s: float | None = None
    alpha_ddot_limit_rad_s2: float | None = None
    beta_ddot_limit_rad_s2: float | None = None

    @property
    def alpha_min_rad(self) -> float:
        return np.deg2rad(self.alpha_min_deg)

    @property
    def alpha_max_rad(self) -> float:
        return np.deg2rad(self.alpha_max_deg)

    @property
    def beta_min_rad(self) -> float:
        return np.deg2rad(self.beta_min_deg)

    @property
    def beta_max_rad(self) -> float:
        return np.deg2rad(self.beta_max_deg)

    @property
    def beta_soft_limit_rad(self) -> float:
        return np.deg2rad(self.beta_soft_limit_deg)


class DualFrameCMG:
    """双框架 CMG 的运动学、角动量和输出力矩模型。"""

    def __init__(self, params: CMGParameters | None = None) -> None:
        self.params = CMGParameters() if params is None else params
        fw = self.params.flywheel
        self.I_o = np.diag(np.asarray(self.params.outer_inertia_diag, dtype=float))
        self.I_i = np.diag(np.asarray(self.params.inner_inertia_diag, dtype=float))
        self.I_r = fw.inertia_inner_kg_m2
        if np.any(np.diag(self.I_o) <= 0) or np.any(np.diag(self.I_i) <= 0):
            raise ValueError("frame inertias must be positive")

    # ------------------------------------------------------------------
    # 基本运动学
    # ------------------------------------------------------------------
    def rotation_matrices(self, alpha: float, beta: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        return rotation_matrices(alpha, beta)

    def flywheel_axis(self, alpha: float, beta: float) -> np.ndarray:
        return flywheel_axis(alpha, beta)

    def outer_axis_x(self, alpha: float) -> np.ndarray:
        return outer_axis_x(alpha)

    def inertia_matrices(
        self, alpha: float, beta: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """返回 R_BO, R_BI, M_o, M_i, M_r (均表示在 B 系)。"""
        r_bo = rot_z(alpha)
        r_bi = r_bo @ rot_x(beta)
        m_o = r_bo @ self.I_o @ r_bo.T
        m_i = r_bi @ self.I_i @ r_bi.T
        m_r = r_bi @ self.I_r @ r_bi.T
        return r_bo, r_bi, m_o, m_i, m_r

    # ------------------------------------------------------------------
    # 角动量
    # ------------------------------------------------------------------
    def angular_momentum(
        self,
        alpha: float,
        beta: float,
        alpha_dot: float = 0.0,
        beta_dot: float = 0.0,
        omega_b: np.ndarray | None = None,
        include_frames: bool = True,
        omega_spin: float | None = None,
    ) -> np.ndarray:
        """CMG 总角动量在 B 系中的分量 [N·m·s]。

        include_frames=False 时只计算飞轮自转角动量 h*s_B（控制用模型）。
        include_frames=True 时包括飞轮横向惯量、内框和外框惯量。
        """
        w_b = self._body_rate(omega_b)
        om = self._omega(omega_spin)
        x_o = self.outer_axis_x(alpha)
        s_b = self.flywheel_axis(alpha, beta)
        if not include_frames:
            return (self.params.flywheel.inertia_spin_kg_m2 * om) * s_b

        r_bo, r_bi, m_o, m_i, m_r = self.inertia_matrices(alpha, beta)
        w_o = w_b + alpha_dot * EZ
        w_i = w_o + beta_dot * x_o
        w_s = w_i + om * s_b
        return m_o @ w_o + m_i @ w_i + m_r @ w_s

    def spin_momentum(self, alpha: float, beta: float, omega_spin: float | None = None) -> np.ndarray:
        """飞轮自转主导角动量 h*s_B。"""
        om = self._omega(omega_spin)
        h = self.params.flywheel.inertia_spin_kg_m2 * om
        return h * self.flywheel_axis(alpha, beta)

    # ------------------------------------------------------------------
    # 输出力矩
    # ------------------------------------------------------------------
    def torque_map(self, alpha: float, beta: float) -> np.ndarray:
        """控制用输出力矩映射 A(alpha,beta)，满足 tau = A @ [alpha_dot, beta_dot]。

        这里采用转子主导模型（不计框架惯量）:
          A = -h * [e_z x s_B, x_O x s_B]
        返回 3x2 矩阵，单位 N·m·s。
        """
        s_b = self.flywheel_axis(alpha, beta)
        x_o = self.outer_axis_x(alpha)
        h = self.params.flywheel.spin_angular_momentum
        col_alpha = -h * np.cross(EZ, s_b)
        col_beta = -h * np.cross(x_o, s_b)
        return np.column_stack((col_alpha, col_beta))

    def torque_reduced(
        self,
        alpha: float,
        beta: float,
        alpha_dot: float,
        beta_dot: float,
        omega_b: np.ndarray | None = None,
        omega_spin: float | None = None,
    ) -> np.ndarray:
        """转子主导模型的反作用力矩（不含框架惯量）。"""
        w_b = self._body_rate(omega_b)
        h = self.params.flywheel.inertia_spin_kg_m2 * self._omega(omega_spin)
        s_b = self.flywheel_axis(alpha, beta)
        x_o = self.outer_axis_x(alpha)
        H = h * s_b
        dH = h * (
            alpha_dot * np.cross(EZ, s_b)
            + beta_dot * np.cross(x_o, s_b)
        )
        return -(dH + np.cross(w_b, H))

    def reaction_torque(
        self,
        alpha: float,
        beta: float,
        alpha_dot: float,
        beta_dot: float,
        omega_b: np.ndarray | None = None,
        alpha_ddot: float = 0.0,
        beta_ddot: float = 0.0,
        omega_b_dot: np.ndarray | None = None,
        omega_spin: float | None = None,
        omega_spin_dot: float = 0.0,
        include_frames: bool = True,
    ) -> np.ndarray:
        """CMG 对船体的反作用力矩 [N·m]。

        tau = -(dH/dt + omega_b x H)
        当 include_frames=False 时使用转子主导模型；此时忽略框架惯量，
        不依赖 alpha_ddot/beta_ddot/omega_b_dot（但仍保留 omega_b x H）。
        当 include_frames=True 时使用完整角动量及其解析时间导数。
        """
        w_b = self._body_rate(omega_b)
        om = self._omega(omega_spin)
        if not include_frames:
            if omega_spin_dot != 0.0:
                raise ValueError("omega_spin_dot requires include_frames=True")
            return self.torque_reduced(alpha, beta, alpha_dot, beta_dot, w_b, om)

        wb_dot = self._body_rate(omega_b_dot)
        r_bo, r_bi, m_o, m_i, m_r = self.inertia_matrices(alpha, beta)
        x_o = r_bo[:, 0]
        s_b = r_bi[:, 1]
        s_ez = skew(EZ)
        s_xo = skew(x_o)

        w_o = w_b + alpha_dot * EZ
        w_i = w_o + beta_dot * x_o
        w_s = w_i + om * s_b
        H = m_o @ w_o + m_i @ w_i + m_r @ w_s

        d_m_o = alpha_dot * (s_ez @ m_o - m_o @ s_ez)
        d_m_i = alpha_dot * (s_ez @ m_i - m_i @ s_ez) + beta_dot * (
            s_xo @ m_i - m_i @ s_xo
        )
        d_m_r = alpha_dot * (s_ez @ m_r - m_r @ s_ez) + beta_dot * (
            s_xo @ m_r - m_r @ s_xo
        )

        d_xo = alpha_dot * np.cross(EZ, x_o)
        d_s = alpha_dot * np.cross(EZ, s_b) + beta_dot * np.cross(x_o, s_b)
        w_o_dot = wb_dot + alpha_ddot * EZ
        w_i_dot = w_o_dot + beta_ddot * x_o + beta_dot * d_xo
        w_s_dot = w_i_dot + omega_spin_dot * s_b + om * d_s

        dH = (
            d_m_o @ w_o
            + m_o @ w_o_dot
            + d_m_i @ w_i
            + m_i @ w_i_dot
            + d_m_r @ w_s
            + m_r @ w_s_dot
        )
        return -(dH + np.cross(w_b, H))

    # ------------------------------------------------------------------
    # 奇异性与运动限制
    # ------------------------------------------------------------------
    def singular_values(self, alpha: float, beta: float) -> np.ndarray:
        """转子主导力矩映射的两个奇异值 [N·m·s]，降序返回。"""
        return np.linalg.svd(self.torque_map(alpha, beta), compute_uv=False)

    def rank(self, alpha: float, beta: float) -> int:
        sv = self.singular_values(alpha, beta)
        tol = 1e-9 * max(1.0, float(sv[0]))
        return int(np.sum(sv > tol))

    def roll_authority(self, alpha: float, beta: float) -> float:
        """横摇通道每单位 alpha_dot 的力矩系数 A[0,0] [N·m·s]。"""
        return float(self.torque_map(alpha, beta)[0, 0])

    def normalized_roll_authority(self, alpha: float, beta: float) -> float:
        """|A[0,0]| / h，无量纲；解析上等于 |cos(alpha) cos(beta)|。"""
        h = self.params.flywheel.spin_angular_momentum
        return abs(self.roll_authority(alpha, beta)) / h

    def limit_check(
        self,
        alpha: float,
        beta: float,
        alpha_dot: float | None = None,
        beta_dot: float | None = None,
    ) -> dict[str, Any]:
        """检查机械限位、软限位、奇异裕度和可选速度限值。"""
        p = self.params
        alpha_deg = float(np.rad2deg(alpha))
        beta_deg = float(np.rad2deg(beta))
        within_alpha = p.alpha_min_deg <= alpha_deg <= p.alpha_max_deg
        within_beta = p.beta_min_deg <= beta_deg <= p.beta_max_deg
        within_soft = (
            p.alpha_min_deg <= alpha_deg <= p.alpha_max_deg
            and abs(beta_deg) <= p.beta_soft_limit_deg
        )
        result: dict[str, Any] = {
            "alpha_deg": alpha_deg,
            "beta_deg": beta_deg,
            "within_alpha_limits": bool(within_alpha),
            "within_beta_limits": bool(within_beta),
            "within_mechanical_limits": bool(within_alpha and within_beta),
            "within_soft_limits": bool(within_soft),
            "beta_to_hard_limit_deg": float(min(p.beta_max_deg - beta_deg, beta_deg - p.beta_min_deg)),
            "beta_to_soft_limit_deg": float(p.beta_soft_limit_deg - abs(beta_deg)),
            "beta_singularity_margin_deg": float(min(p.beta_max_deg - beta_deg, beta_deg - p.beta_min_deg)),
            "roll_authority_norm": float(self.normalized_roll_authority(alpha, beta)),
            "rank": self.rank(alpha, beta),
        }
        if alpha_dot is not None and p.alpha_dot_soft_limit_rad_s is not None:
            result["alpha_dot_within_soft_limit"] = bool(
                abs(alpha_dot) <= p.alpha_dot_soft_limit_rad_s
            )
        if beta_dot is not None and p.beta_dot_soft_limit_rad_s is not None:
            result["beta_dot_within_soft_limit"] = bool(
                abs(beta_dot) <= p.beta_dot_soft_limit_rad_s
            )
        return result

    # ------------------------------------------------------------------
    def _body_rate(self, omega_b: np.ndarray | None) -> np.ndarray:
        if omega_b is None:
            return np.zeros(3)
        w = np.asarray(omega_b, dtype=float)
        if w.shape != (3,):
            raise ValueError("omega_b must be a 3-vector")
        return w

    def _omega(self, omega_spin: float | None) -> float:
        return self.params.flywheel.omega_spin_rad_s if omega_spin is None else float(omega_spin)

    def parameter_summary(self) -> dict[str, Any]:
        fw = self.params.flywheel
        p = self.params
        return {
            "flywheel_mass_kg": fw.mass_kg,
            "flywheel_radius_m": fw.radius_m,
            "flywheel_thickness_m": fw.thickness_m,
            "J_s_kg_m2": fw.inertia_spin_kg_m2,
            "J_t_kg_m2": fw.inertia_transverse_kg_m2,
            "h_N_m_s": fw.angular_momentum,
            "Omega_rad_s": fw.omega_spin_rad_s,
            "speed_rpm": fw.speed_rpm,
            "CAD_reference_speed_rpm": fw.cad_reference_speed_rpm,
            "CAD_reference_h_N_m_s": fw.cad_reference_angular_momentum,
            "outer_inertia_diag_kg_m2": list(p.outer_inertia_diag),
            "inner_inertia_diag_kg_m2": list(p.inner_inertia_diag),
            "alpha_min_deg": p.alpha_min_deg,
            "alpha_max_deg": p.alpha_max_deg,
            "beta_min_deg": p.beta_min_deg,
            "beta_max_deg": p.beta_max_deg,
            "beta_soft_limit_deg": p.beta_soft_limit_deg,
            "alpha_dot_soft_limit_rad_s": p.alpha_dot_soft_limit_rad_s,
            "beta_dot_soft_limit_rad_s": p.beta_dot_soft_limit_rad_s,
        }
