"""Ship roll + dual-frame CMG simulation with torque-based controllers.

State
-----
``x = [phi, phi_dot, alpha, beta, integral_phi]``

The fifth state is used by the PID integrator; the LQR controller leaves it
at zero.  The controller produces a desired roll torque and the allocator
converts it to constrained gimbal rates.  This keeps the PID/LQR output and
the actual CMG torque separate, which is essential for checking saturation
and anti-windup.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.integrate import solve_ivp

from controllers.allocator import AllocationResult, SingleCMGTorqueAllocator
from models.coupled_system import CoupledSystemParameters, cmg_roll_torque

MomentFunction = Callable[[float], float] | None


@dataclass
class ControlledCoupledResult:
    """Time histories and diagnostics for a controlled coupled run."""

    t: np.ndarray
    phi: np.ndarray
    phi_dot: np.ndarray
    alpha: np.ndarray
    beta: np.ndarray
    integral_phi: np.ndarray
    tau_desired: np.ndarray
    torque_cmg: np.ndarray
    alpha_dot: np.ndarray
    beta_dot: np.ndarray
    wave_moment: np.ndarray
    energy: np.ndarray
    power_damping: np.ndarray
    power_cmg: np.ndarray
    power_wave: np.ndarray
    work_integral: np.ndarray
    saturated_alpha: np.ndarray
    saturated_beta: np.ndarray
    rate_limited: np.ndarray
    angle_limited: np.ndarray
    torque_limited: np.ndarray
    cmg_enabled: bool
    success: bool
    message: str
    controller_name: str


def controlled_rhs(
    t: float,
    state: np.ndarray,
    params: CoupledSystemParameters,
    wave_moment: MomentFunction,
    controller,
    allocator: SingleCMGTorqueAllocator | None,
    cmg_enabled: bool,
) -> list[float]:
    """Right-hand side for the five-state controlled coupled model."""
    phi, phi_dot, alpha, beta, integral_phi = (float(v) for v in state)
    m_wave = 0.0 if wave_moment is None else float(wave_moment(t))
    if cmg_enabled and controller is not None and allocator is not None:
        tau_des = controller.desired_torque(phi, phi_dot, integral_phi)
        alloc = allocator.allocate(tau_des, alpha, beta)
        tau_cmg = alloc.torque
        alpha_dot = alloc.alpha_dot
        beta_dot = alloc.beta_dot
        integral_dot = controller.integral_rate(
            phi, integral_phi, tau_des, alloc
        )
    else:
        tau_cmg = 0.0
        alpha_dot = 0.0
        beta_dot = 0.0
        integral_dot = 0.0
    ship = params.ship
    phi_ddot = (
        m_wave
        - ship.damping_coefficient * phi_dot
        - ship.restoring_coefficient * phi
        + tau_cmg
    ) / ship.effective_inertia
    return [phi_dot, phi_ddot, alpha_dot, beta_dot, integral_dot]


def _controlled_rhs_with_work(
    t: float,
    state: np.ndarray,
    params: CoupledSystemParameters,
    wave_moment: MomentFunction,
    controller,
    allocator: SingleCMGTorqueAllocator | None,
    cmg_enabled: bool,
) -> list[float]:
    """Integrate work delivered to the roll mode alongside the five states."""
    base = controlled_rhs(t, state[:5], params, wave_moment, controller, allocator, cmg_enabled)
    phi, phi_dot, alpha, beta = (float(v) for v in state[:4])
    m_wave = 0.0 if wave_moment is None else float(wave_moment(t))
    h = params.cmg.params.flywheel.spin_angular_momentum
    tau_cmg = (
        cmg_roll_torque(alpha, beta, base[2], base[3], h)
        if cmg_enabled and controller is not None and allocator is not None
        else 0.0
    )
    ship = params.ship
    work_dot = (
        -ship.damping_coefficient * phi_dot**2
        + tau_cmg * phi_dot
        + m_wave * phi_dot
    )
    return [*base, work_dot]


def simulate_controlled(
    params: CoupledSystemParameters,
    t_span: tuple[float, float],
    initial_state: tuple[float, float, float, float, float] = (0.0, 0.0, 0.0, 0.0, 0.0),
    wave_moment: MomentFunction = None,
    controller=None,
    allocator: SingleCMGTorqueAllocator | None = None,
    cmg_enabled: bool = True,
    t_eval: np.ndarray | None = None,
    max_step: float = 0.02,
    rtol: float = 1e-8,
    atol: float = 1e-10,
    method: str = "RK45",
) -> ControlledCoupledResult:
    """Solve the controlled coupled model and record allocation diagnostics."""
    if t_span[1] <= t_span[0]:
        raise ValueError("t_span must satisfy t_end > t_start")
    if len(initial_state) != 5:
        raise ValueError("initial_state must be [phi, p, alpha, beta, integral_phi]")
    if cmg_enabled and controller is not None and allocator is None:
        allocator = SingleCMGTorqueAllocator(cmg=params.cmg)
    t_eval = None if t_eval is None else np.asarray(t_eval, dtype=float)
    if t_eval is not None and (t_eval[0] < t_span[0] or t_eval[-1] > t_span[1]):
        raise ValueError("t_eval must lie inside t_span")
    y0 = np.zeros(6, dtype=float)
    y0[:5] = np.asarray(initial_state, dtype=float)
    solution = solve_ivp(
        _controlled_rhs_with_work,
        t_span,
        y0,
        args=(params, wave_moment, controller, allocator, cmg_enabled),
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
    phi, phi_dot, alpha, beta, integral_phi = solution.y[:5]
    work_integral = solution.y[5]
    n = len(t)
    tau_desired = np.zeros(n)
    torque_cmg = np.zeros(n)
    alpha_dot = np.zeros(n)
    beta_dot = np.zeros(n)
    wave_arr = np.zeros(n)
    sat_alpha = np.zeros(n, dtype=bool)
    sat_beta = np.zeros(n, dtype=bool)
    rate_limited = np.zeros(n, dtype=bool)
    angle_limited = np.zeros(n, dtype=bool)
    torque_limited = np.zeros(n, dtype=bool)
    for k in range(n):
        wave_arr[k] = 0.0 if wave_moment is None else float(wave_moment(t[k]))
        if cmg_enabled and controller is not None and allocator is not None:
            tau_des = controller.desired_torque(phi[k], phi_dot[k], integral_phi[k])
            alloc: AllocationResult = allocator.allocate(tau_des, alpha[k], beta[k])
            tau_desired[k] = tau_des
            torque_cmg[k] = alloc.torque
            alpha_dot[k] = alloc.alpha_dot
            beta_dot[k] = alloc.beta_dot
            sat_alpha[k] = alloc.saturated_alpha
            sat_beta[k] = alloc.saturated_beta
            rate_limited[k] = alloc.rate_limited
            angle_limited[k] = alloc.angle_limited
            torque_limited[k] = alloc.torque_limited
    ship = params.ship
    energy = 0.5 * ship.effective_inertia * phi_dot**2 + 0.5 * ship.restoring_coefficient * phi**2
    power_damping = -ship.damping_coefficient * phi_dot**2
    power_cmg = torque_cmg * phi_dot
    power_wave = wave_arr * phi_dot
    return ControlledCoupledResult(
        t=t,
        phi=phi,
        phi_dot=phi_dot,
        alpha=alpha,
        beta=beta,
        integral_phi=integral_phi,
        tau_desired=tau_desired,
        torque_cmg=torque_cmg,
        alpha_dot=alpha_dot,
        beta_dot=beta_dot,
        wave_moment=wave_arr,
        energy=energy,
        power_damping=power_damping,
        power_cmg=power_cmg,
        power_wave=power_wave,
        work_integral=work_integral,
        saturated_alpha=sat_alpha,
        saturated_beta=sat_beta,
        rate_limited=rate_limited,
        angle_limited=angle_limited,
        torque_limited=torque_limited,
        cmg_enabled=bool(cmg_enabled),
        success=bool(solution.success),
        message=str(solution.message),
        controller_name=getattr(controller, "name", "none") if controller is not None else "none",
    )
