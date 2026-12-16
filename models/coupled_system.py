"""船体横摇—双框架 CMG 四状态耦合模型。

状态向量
--------
x = [phi, p, alpha, beta]

其中：
- phi  船体横摇角（绕 B 系 x 轴，rad）
- p    横摇角速度（rad/s）
- alpha 外框角（绕 B 系 z 轴，rad）
- beta  内框角（绕外框 x 轴，rad）

控制输入（由控制器给出，rad/s）
-------------------------------
u = [alpha_dot, beta_dot]

在转子角动量主导、船体只作横摇的假设下，CMG 对船体的反作用力矩为
    tau_cmg_x = h * (cos(alpha) cos(beta) alpha_dot
                     - sin(alpha) sin(beta) beta_dot)
其中 h = J_s * Omega 为飞轮自旋角动量。

耦合状态方程
------------
    phi_dot   = p
    p_dot     = (M_wave(t) - B*p - C*phi + tau_cmg_x) / I_eff
    alpha_dot = u_alpha
    beta_dot  = u_beta

若 u_alpha, u_beta 由 `GimbalPDController` 给出，则外框为位置伺服、
内框回零；若 controller=None，则两框架锁死（CMG 关闭）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from scipy.integrate import solve_ivp

from models.dgcmg import DualFrameCMG
from simulation.parameters import ShipRollParameters

MomentFunction = Callable[[float], float] | None


@dataclass
class CoupledSystemParameters:
    """船体与 CMG 的参数组合。"""

    ship: ShipRollParameters = field(default_factory=ShipRollParameters)
    cmg: DualFrameCMG = field(default_factory=DualFrameCMG)


@dataclass
class CoupledSimulationResult:
    """联合仿真结果（时间序列 + 能量与力矩诊断）。"""

    t: np.ndarray
    phi: np.ndarray
    phi_dot: np.ndarray
    alpha: np.ndarray
    beta: np.ndarray
    alpha_des: np.ndarray
    alpha_dot: np.ndarray
    beta_dot: np.ndarray
    torque_cmg: np.ndarray
    wave_moment: np.ndarray
    energy: np.ndarray
    power_damping: np.ndarray
    power_cmg: np.ndarray
    power_wave: np.ndarray
    saturated_alpha: np.ndarray
    saturated_beta: np.ndarray
    cmg_enabled: bool
    success: bool
    message: str


def cmg_roll_torque(
    alpha: float,
    beta: float,
    alpha_dot: float,
    beta_dot: float,
    h: float,
) -> float:
    """解析横摇反作用力矩 [N·m]（转子主导模型）。"""
    c_a, s_a = np.cos(alpha), np.sin(alpha)
    c_b, s_b = np.cos(beta), np.sin(beta)
    return float(h * (c_a * c_b * alpha_dot - s_a * s_b * beta_dot))


def coupled_rhs(
    t: float,
    state: np.ndarray,
    params: CoupledSystemParameters,
    wave_moment: MomentFunction = None,
    controller=None,
    cmg_enabled: bool = True,
) -> list[float]:
    """耦合系统右端项；state = [phi, p, alpha, beta]。"""
    phi, p, alpha, beta = (float(v) for v in state)
    if wave_moment is None:
        m_wave = 0.0
    else:
        m_wave = float(wave_moment(t))

    if cmg_enabled and controller is not None:
        alpha_dot, beta_dot = controller.rate_command(phi, p, alpha, beta)
    else:
        alpha_dot = 0.0
        beta_dot = 0.0

    h = params.cmg.params.flywheel.spin_angular_momentum
    tau_cmg = cmg_roll_torque(alpha, beta, alpha_dot, beta_dot, h)
    ship = params.ship
    p_dot = (
        m_wave
        - ship.damping_coefficient * p
        - ship.restoring_coefficient * phi
        + tau_cmg
    ) / ship.effective_inertia
    return [p, p_dot, alpha_dot, beta_dot]


def simulate_coupled(
    params: CoupledSystemParameters,
    t_span: tuple[float, float],
    initial_state: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
    wave_moment: MomentFunction = None,
    controller=None,
    cmg_enabled: bool = True,
    t_eval: np.ndarray | None = None,
    max_step: float = 0.02,
    rtol: float = 1e-8,
    atol: float = 1e-10,
    method: str = "RK45",
) -> CoupledSimulationResult:
    """求解四状态耦合模型并返回时域诊断量。"""
    if t_span[1] <= t_span[0]:
        raise ValueError("t_span must satisfy t_end > t_start")
    if len(initial_state) != 4:
        raise ValueError("initial_state must be [phi, p, alpha, beta]")

    t_eval = None if t_eval is None else np.asarray(t_eval, dtype=float)
    if t_eval is not None and (t_eval[0] < t_span[0] or t_eval[-1] > t_span[1]):
        raise ValueError("t_eval must lie inside t_span")

    solution = solve_ivp(
        coupled_rhs,
        t_span,
        np.asarray(initial_state, dtype=float),
        args=(params, wave_moment, controller, cmg_enabled),
        method=method,
        t_eval=t_eval,
        max_step=max_step,
        rtol=rtol,
        atol=atol,
        dense_output=False,
    )
    if not solution.success:
        raise RuntimeError(f"solve_ivp failed: {solution.message}")

    t = solution.t
    phi, p, alpha, beta = solution.y
    h = params.cmg.params.flywheel.spin_angular_momentum
    n = len(t)
    alpha_des = np.empty(n)
    alpha_dot = np.empty(n)
    beta_dot = np.empty(n)
    torque_cmg = np.empty(n)
    wave_moment_arr = np.empty(n)
    saturated_alpha = np.zeros(n, dtype=bool)
    saturated_beta = np.zeros(n, dtype=bool)

    for k in range(n):
        m_wave = 0.0 if wave_moment is None else float(wave_moment(t[k]))
        wave_moment_arr[k] = m_wave
        if cmg_enabled and controller is not None:
            a_des = controller.alpha_desired(phi[k], p[k])
            u = controller.rate_command(phi[k], p[k], alpha[k], beta[k])
            sat_a, sat_b = controller.is_saturated(phi[k], p[k], alpha[k], beta[k])
        else:
            a_des = alpha[k]
            u = np.zeros(2)
            sat_a, sat_b = False, False
        alpha_des[k] = a_des
        alpha_dot[k] = u[0]
        beta_dot[k] = u[1]
        saturated_alpha[k] = sat_a
        saturated_beta[k] = sat_b
        torque_cmg[k] = (
            cmg_roll_torque(alpha[k], beta[k], u[0], u[1], h) if cmg_enabled else 0.0
        )

    ship = params.ship
    energy = 0.5 * ship.effective_inertia * p**2 + 0.5 * ship.restoring_coefficient * phi**2
    power_damping = -ship.damping_coefficient * p**2
    power_cmg = torque_cmg * p
    power_wave = wave_moment_arr * p

    return CoupledSimulationResult(
        t=t,
        phi=phi,
        phi_dot=p,
        alpha=alpha,
        beta=beta,
        alpha_des=alpha_des,
        alpha_dot=alpha_dot,
        beta_dot=beta_dot,
        torque_cmg=torque_cmg,
        wave_moment=wave_moment_arr,
        energy=energy,
        power_damping=power_damping,
        power_cmg=power_cmg,
        power_wave=power_wave,
        saturated_alpha=saturated_alpha,
        saturated_beta=saturated_beta,
        cmg_enabled=bool(cmg_enabled),
        success=bool(solution.success),
        message=str(solution.message),
    )


def scaled_ship_parameters(
    ship: ShipRollParameters,
    inertia_scale: float,
):
    """按质量因子缩放转动惯量、复原刚度和阻尼（保持 GM/k_xx/ζ/Tn 不变）。"""
    from dataclasses import replace

    if inertia_scale <= 0:
        raise ValueError("inertia_scale must be positive")
    return replace(ship, mass=ship.mass * inertia_scale)
