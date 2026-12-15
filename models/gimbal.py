"""双框架 CMG 的坐标系、旋转矩阵和运动学辅助函数。"""
from __future__ import annotations

import numpy as np

EX = np.array([1.0, 0.0, 0.0])
EY = np.array([0.0, 1.0, 0.0])
EZ = np.array([0.0, 0.0, 1.0])


def rot_x(angle: float) -> np.ndarray:
    """绕 x 轴旋转 angle [rad] 的右手正交矩阵。"""
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=float)


def rot_z(angle: float) -> np.ndarray:
    """绕 z 轴旋转 angle [rad] 的右手正交矩阵。"""
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def skew(v: np.ndarray) -> np.ndarray:
    """向量 v 的反对称矩阵，满足 skew(v) @ w = v x w。"""
    v = np.asarray(v, dtype=float)
    if v.shape != (3,):
        raise ValueError("skew expects a 3-vector")
    x, y, z = v
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]], dtype=float)


def rotation_matrices(alpha: float, beta: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回 (R_BO, R_OI, R_BI)。

    B 为船体/基座坐标系；O 为外框坐标系，绕 B 的 z 轴转角 alpha；
    I 为内框坐标系，绕 O 的 x 轴转角 beta。

    R_BO = Rz(alpha), R_OI = Rx(beta), R_BI = Rz(alpha) Rx(beta)
    """
    r_bo = rot_z(alpha)
    r_oi = rot_x(beta)
    return r_bo, r_oi, r_bo @ r_oi


def outer_axis_x(alpha: float) -> np.ndarray:
    """外框 x 轴在 B 系中的方向。"""
    return rot_z(alpha) @ EX


def flywheel_axis(alpha: float, beta: float) -> np.ndarray:
    """飞轮自转轴在 B 系中的单位方向 s_B = Rz(alpha) Rx(beta) e_y。"""
    return rotation_matrices(alpha, beta)[2] @ EY


def gimbal_kinematics(
    alpha: float,
    beta: float,
    alpha_dot: float,
    beta_dot: float,
    omega_b: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """计算外框、内框和转子的绝对角速度（不含转子自转 Ω）。

    返回的向量均表示在 B 系下：
      omega_o = omega_b + alpha_dot * e_z
      omega_i = omega_o + beta_dot * x_O
    """
    w_b = np.zeros(3) if omega_b is None else np.asarray(omega_b, dtype=float)
    if w_b.shape != (3,):
        raise ValueError("omega_b must be a 3-vector")
    x_o = outer_axis_x(alpha)
    s_b = flywheel_axis(alpha, beta)
    w_o = w_b + alpha_dot * EZ
    w_i = w_o + beta_dot * x_o
    return {
        "omega_b": w_b,
        "omega_o": w_o,
        "omega_i": w_i,
        "x_o": x_o,
        "s_b": s_b,
    }
