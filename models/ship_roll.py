"""单自由度船舶横摇运动模型与 SciPy 求解封装。"""
from __future__ import annotations

from typing import Callable

import numpy as np
from scipy.integrate import solve_ivp

from simulation.parameters import ShipRollParameters

MomentFunction = Callable[[float], float] | None


def roll_rhs(
    t: float,
    y: np.ndarray,
    params: ShipRollParameters,
    wave_moment: MomentFunction = None,
) -> list[float]:
    """横摇运动微分方程右端项。

    状态向量 y = [phi, phi_dot]，其中 phi 为横摇角 [rad]，
    phi_dot 为横摇角速度 [rad/s]。
    """
    phi, phi_dot = y
    moment = 0.0 if wave_moment is None else float(wave_moment(t))
    phi_ddot = (
        moment
        - params.damping_coefficient * phi_dot
        - params.restoring_coefficient * phi
    ) / params.effective_inertia
    return [phi_dot, phi_ddot]


def simulate_roll(
    params: ShipRollParameters,
    t_span: tuple[float, float],
    initial_state: tuple[float, float] = (0.0, 0.0),
    wave_moment: MomentFunction = None,
    t_eval: np.ndarray | None = None,
    max_step: float = 0.05,
    rtol: float = 1e-8,
    atol: float = 1e-10,
    method: str = "RK45",
):
    """使用 scipy.integrate.solve_ivp 求解横摇响应。

    Parameters
    ----------
    params:
        ShipRollParameters 实例。
    t_span:
        积分时间区间 (t0, t_end)，单位 s。
    initial_state:
        初始状态 (phi0 [rad], phi_dot0 [rad/s])。
    wave_moment:
        波浪力矩函数 M_wave(t) [N*m]；None 表示自由衰减。
    t_eval:
        输出时间点；None 时由求解器自适应输出。
    max_step:
        最大积分步长 [s]。
    rtol, atol:
        求解器相对/绝对容差。
    method:
        solve_ivp 方法，默认 RK45。
    """
    if t_span[1] <= t_span[0]:
        raise ValueError("t_span must satisfy t_end > t_start")
    t_eval = None if t_eval is None else np.asarray(t_eval, dtype=float)
    if t_eval is not None and (t_eval[0] < t_span[0] or t_eval[-1] > t_span[1]):
        raise ValueError("t_eval must lie inside t_span")

    solution = solve_ivp(
        roll_rhs,
        t_span,
        np.asarray(initial_state, dtype=float),
        args=(params, wave_moment),
        method=method,
        t_eval=t_eval,
        max_step=max_step,
        rtol=rtol,
        atol=atol,
        dense_output=False,
    )
    if not solution.success:
        raise RuntimeError(f"solve_ivp failed: {solution.message}")
    return solution
