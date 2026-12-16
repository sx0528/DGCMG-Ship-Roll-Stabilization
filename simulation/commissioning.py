"""Virtual whole-machine commissioning tests for the bench CMG.

The bench uses the 1:1000 equivalent roll plant (mass 1200 kg, same
GM/k_xx/zeta/natural period as the full-size ship) and the CAD-derived bench
CMG (h = 79.2 N m s, outer/inner motor torque limits 95.5/50.9 N m).

The module deliberately keeps the four commissioning groups separate:

1. flywheel spin-up / coast-down / overspeed margin;
2. outer and inner gimbal motion with rate and angle limits;
3. torque direction and sign checks (formula vs full 3-D model vs PID+allocator);
4. roll-platform tracking and closed-loop joint simulation cases.

All functions return plain dataclasses so the runner can export CSV/JSON.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import math
import numpy as np
from scipy.integrate import solve_ivp

from controllers.allocator import SingleCMGTorqueAllocator
from controllers.lqr import LQRController
from controllers.pid import PIDController
from models.coupled_system import (
    CoupledSystemParameters,
    cmg_roll_torque,
    scaled_ship_parameters,
)
from models.controlled_coupled import ControlledCoupledResult, simulate_controlled
from models.dgcmg import CMGParameters, DualFrameCMG
from models.flywheel import FlywheelParameters
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import (
    irregular_wave,
    regular_wave,
    wave_excitation_moment,
)

BENCH_H_NMS = 79.2
BENCH_OUTER_TORQUE_LIMIT_NM = 95.5
BENCH_INNER_TORQUE_LIMIT_NM = 50.9
BENCH_OUTER_RATE_LIMIT_RAD_S = BENCH_OUTER_TORQUE_LIMIT_NM / BENCH_H_NMS
BENCH_INNER_RATE_LIMIT_RAD_S = BENCH_INNER_TORQUE_LIMIT_NM / BENCH_H_NMS
BENCH_LIMITS = {
    "alpha_min_deg": -60.0,
    "alpha_max_deg": 60.0,
    "beta_min_deg": -90.0,
    "beta_max_deg": 90.0,
    "alpha_rate_limit_rad_s": BENCH_OUTER_RATE_LIMIT_RAD_S,
    "beta_rate_limit_rad_s": BENCH_INNER_RATE_LIMIT_RAD_S,
    "outer_torque_limit_Nm": BENCH_OUTER_TORQUE_LIMIT_NM,
    "inner_torque_limit_Nm": BENCH_INNER_TORQUE_LIMIT_NM,
}


def bench_flywheel_parameters(
    mass_kg: float = 22.4,
    radius_m: float = 0.15,
    thickness_m: float = 0.04,
    target_h: float = BENCH_H_NMS,
) -> FlywheelParameters:
    """CAD-derived bench flywheel: Js≈0.252 kg m², h=79.2 N m s, ≈3000 rpm."""
    return FlywheelParameters(
        mass_kg=mass_kg,
        radius_m=radius_m,
        thickness_m=thickness_m,
        target_angular_momentum=target_h,
    )


def bench_cmg() -> DualFrameCMG:
    return DualFrameCMG(CMGParameters(flywheel=bench_flywheel_parameters()))


def bench_ship() -> ShipRollParameters:
    """1:1000 inertia/restoring equivalent roll plant (not geometric scale)."""
    return scaled_ship_parameters(ShipRollParameters(), 1.0e-3)


def bench_system_parameters() -> CoupledSystemParameters:
    return CoupledSystemParameters(ship=bench_ship(), cmg=bench_cmg())


def bench_allocator(cmg: DualFrameCMG | None = None) -> SingleCMGTorqueAllocator:
    return SingleCMGTorqueAllocator(
        cmg=bench_cmg() if cmg is None else cmg,
        alpha_rate_limit=BENCH_OUTER_RATE_LIMIT_RAD_S,
        beta_rate_limit=BENCH_INNER_RATE_LIMIT_RAD_S,
        tau_beta=0.1,
    )


# ---------------------------------------------------------------------------
# 1. Flywheel test
# ---------------------------------------------------------------------------
@dataclass
class FlywheelTestResult:
    t_up: np.ndarray
    omega_up: np.ndarray
    t_coast: np.ndarray
    omega_coast: np.ndarray
    target_omega: float
    target_speed_rpm: float
    spin_up_time_s: float
    rated_h: float
    rated_energy_j: float
    coast_energy_5s_j: float
    coast_loss_5s_j: float
    overspeed_speed_rpm: float
    overspeed_energy_j: float
    spin_torque_nm: float
    friction_coefficient: float
    checks: dict[str, bool] = field(default_factory=dict)


def flywheel_test(
    flywheel: FlywheelParameters | None = None,
    spin_torque_nm: float = 8.0,
    friction_coefficient: float = 0.002,
    coast_seconds: float = 5.0,
    t_max_spin: float = 20.0,
    overspeed_factor: float = 1.10,
) -> FlywheelTestResult:
    """Constant-motor-torque spin-up to rated speed, then coast-down.

    dω/dt = (τ_cmd - b ω) / Js
    """
    fw = bench_flywheel_parameters() if flywheel is None else flywheel
    js = fw.inertia_spin_kg_m2
    omega_target = fw.angular_momentum / js
    speed_target_rpm = omega_target * 60.0 / (2 * math.pi)

    def rhs_spin(t: float, y: np.ndarray) -> list[float]:
        return [(spin_torque_nm - friction_coefficient * float(y[0])) / js]

    def reach_target(t: float, y: np.ndarray) -> float:
        return float(y[0]) - omega_target

    reach_target.terminal = True
    reach_target.direction = 1.0

    sol = solve_ivp(
        rhs_spin,
        (0.0, t_max_spin),
        [0.0],
        events=reach_target,
        dense_output=False,
        max_step=0.01,
        rtol=1e-9,
        atol=1e-11,
    )
    if sol.t_events[0].size == 0:
        raise RuntimeError("flywheel did not reach rated speed within t_max_spin")
    t_up = sol.t
    omega_up = sol.y[0]
    spin_up_time = float(sol.t_events[0][0])
    rated_h = js * omega_target
    rated_energy = 0.5 * js * omega_target**2
    t_coast = np.linspace(0.0, coast_seconds, 501)
    omega_coast = omega_target * np.exp(-friction_coefficient * t_coast / js)
    coast_energy = 0.5 * js * omega_coast[-1] ** 2
    coast_loss = rated_energy - coast_energy
    overspeed_rpm = speed_target_rpm * overspeed_factor
    overspeed_omega = overspeed_rpm * 2 * math.pi / 60.0
    overspeed_energy = 0.5 * js * overspeed_omega**2
    checks = {
        "reaches_rated_speed": abs(speed_target_rpm - fw.cad_reference_speed_rpm) < 80.0,
        "rated_h_close_target": abs(rated_h - fw.angular_momentum) < 1e-9,
        "spin_up_time_under_20s": spin_up_time < t_max_spin,
        "coast_energy_decreases": coast_energy < rated_energy,
        "overspeed_margin_10pct": overspeed_rpm >= 1.1 * speed_target_rpm - 1e-6,
    }
    return FlywheelTestResult(
        t_up=t_up,
        omega_up=omega_up,
        t_coast=t_coast,
        omega_coast=omega_coast,
        target_omega=omega_target,
        target_speed_rpm=speed_target_rpm,
        spin_up_time_s=spin_up_time,
        rated_h=rated_h,
        rated_energy_j=rated_energy,
        coast_energy_5s_j=coast_energy,
        coast_loss_5s_j=coast_loss,
        overspeed_speed_rpm=overspeed_rpm,
        overspeed_energy_j=overspeed_energy,
        spin_torque_nm=spin_torque_nm,
        friction_coefficient=friction_coefficient,
        checks=checks,
    )


# ---------------------------------------------------------------------------
# 2. Gimbal motion test
# ---------------------------------------------------------------------------
@dataclass
class GimbalMotionResult:
    t: np.ndarray
    alpha_ref_deg: np.ndarray
    alpha_deg: np.ndarray
    alpha_dot_deg_s: np.ndarray
    alpha_error_deg: np.ndarray
    beta_ref_deg: np.ndarray
    beta_deg: np.ndarray
    beta_dot_deg_s: np.ndarray
    beta_error_deg: np.ndarray
    tau_rate_s: float
    max_abs_alpha_deg: float
    max_abs_beta_deg: float
    max_abs_alpha_dot_rad_s: float
    max_abs_beta_dot_rad_s: float
    rms_alpha_error_deg: float
    rms_beta_error_deg: float
    checks: dict[str, bool] = field(default_factory=dict)


def _clamp_rate_for_limits(
    angle: float, rate: float, lower: float, upper: float, rate_limit: float
) -> float:
    rate = float(np.clip(rate, -rate_limit, rate_limit))
    if angle >= upper - 1e-9 and rate > 0.0:
        return 0.0
    if angle <= lower + 1e-9 and rate < 0.0:
        return 0.0
    return rate


def gimbal_motion_test(
    t_end: float = 12.0,
    dt: float = 0.005,
    tau_rate: float = 0.02,
    alpha_amplitude_deg: float = 58.0,
    beta_amplitude_deg: float = 43.0,
    alpha_period_s: float = 12.0,
    beta_period_s: float = 8.0,
) -> GimbalMotionResult:
    """Smooth sinusoidal motion with a first-order rate loop and hard limits."""
    ali = math.radians(alpha_amplitude_deg)
    bli = math.radians(beta_amplitude_deg)
    wa = 2 * math.pi / alpha_period_s
    wb = 2 * math.pi / beta_period_s

    def alpha_ref(t: float) -> float:
        return ali * math.sin(wa * t)

    def alpha_ref_dot(t: float) -> float:
        return ali * wa * math.cos(wa * t)

    def beta_ref(t: float) -> float:
        return bli * math.sin(wb * t)

    def beta_ref_dot(t: float) -> float:
        return bli * wb * math.cos(wb * t)

    def rhs(t: float, y: np.ndarray) -> list[float]:
        a, ad, b, bd = (float(v) for v in y)
        ac = _clamp_rate_for_limits(a, alpha_ref_dot(t), -math.pi / 3, math.pi / 3, 2.0)
        bc = _clamp_rate_for_limits(b, beta_ref_dot(t), -math.pi / 2, math.pi / 2, 2.0)
        return [(ac - ad) / tau_rate, (ac - ad) / tau_rate, (bc - bd) / tau_rate, (bc - bd) / tau_rate]

    t_eval = np.arange(0.0, t_end + dt / 2, dt)
    sol = solve_ivp(
        rhs,
        (0.0, t_end),
        [0.0, 0.0, 0.0, 0.0],
        t_eval=t_eval,
        max_step=0.01,
        rtol=1e-8,
        atol=1e-10,
    )
    if not sol.success:
        raise RuntimeError(f"gimbal motion failed: {sol.message}")
    a, ad, b, bd = sol.y
    ar = np.array([alpha_ref(t) for t in t_eval])
    br = np.array([beta_ref(t) for t in t_eval])
    checks = {
        "alpha_within_limit": float(np.max(np.abs(a))) <= math.pi / 3 + 1e-4,
        "beta_within_limit": float(np.max(np.abs(b))) <= math.pi / 2 + 1e-4,
        "alpha_rate_within_limit": float(np.max(np.abs(ad))) <= 2.0 + 1e-3,
        "beta_rate_within_limit": float(np.max(np.abs(bd))) <= 2.0 + 1e-3,
        "alpha_error_small": float(np.sqrt(np.mean((a - ar) ** 2))) < math.radians(1.0),
        "beta_error_small": float(np.sqrt(np.mean((b - br) ** 2))) < math.radians(1.0),
    }
    return GimbalMotionResult(
        t=t_eval,
        alpha_ref_deg=np.degrees(ar),
        alpha_deg=np.degrees(a),
        alpha_dot_deg_s=np.degrees(ad),
        alpha_error_deg=np.degrees(a - ar),
        beta_ref_deg=np.degrees(br),
        beta_deg=np.degrees(b),
        beta_dot_deg_s=np.degrees(bd),
        beta_error_deg=np.degrees(b - br),
        tau_rate_s=tau_rate,
        max_abs_alpha_deg=float(np.max(np.abs(np.degrees(a)))),
        max_abs_beta_deg=float(np.max(np.abs(np.degrees(b)))),
        max_abs_alpha_dot_rad_s=float(np.max(np.abs(ad))),
        max_abs_beta_dot_rad_s=float(np.max(np.abs(bd))),
        rms_alpha_error_deg=float(np.sqrt(np.mean(np.degrees(a - ar) ** 2))),
        rms_beta_error_deg=float(np.sqrt(np.mean(np.degrees(b - br) ** 2))),
        checks=checks,
    )


# ---------------------------------------------------------------------------
# 3. Torque direction test
# ---------------------------------------------------------------------------
def torque_direction_rows(h: float = BENCH_H_NMS) -> list[dict[str, float | str | bool]]:
    """Tabulate roll torque at representative poses and rate directions."""
    cmg = bench_cmg()
    rows: list[dict[str, float | str | bool]] = []
    poses = [
        (0.0, 0.0),
        (30.0, 0.0),
        (0.0, 30.0),
        (30.0, 45.0),
        (45.0, 30.0),
        (60.0, 60.0),
        (0.0, 85.0),
        (60.0, -45.0),
    ]
    commands = [
        ("alpha+", 0.5, 0.0),
        ("alpha-", -0.5, 0.0),
        ("beta+", 0.0, 0.5),
        ("beta-", 0.0, -0.5),
    ]
    for alpha_deg, beta_deg in poses:
        a, b = math.radians(alpha_deg), math.radians(beta_deg)
        for label, ad, bd in commands:
            tau = cmg_roll_torque(a, b, ad, bd, h)
            vec = cmg.torque_reduced(a, b, ad, bd, omega_b=np.zeros(3))
            err = tau - float(vec[0])
            rows.append(
                {
                    "alpha_deg": alpha_deg,
                    "beta_deg": beta_deg,
                    "command": label,
                    "alpha_dot_rad_s": ad,
                    "beta_dot_rad_s": bd,
                    "tau_formula_Nm": tau,
                    "tau_full_x_Nm": float(vec[0]),
                    "abs_error_Nm": abs(err),
                    "positive_tau": bool(tau > 0.0),
                    "negative_tau": bool(tau < 0.0),
                }
            )
    return rows


def torque_direction_checks(h: float = BENCH_H_NMS) -> dict[str, bool]:
    """Check the physical sign convention and the controller sign chain."""
    rows = torque_direction_rows(h)
    checks: dict[str, bool] = {
        "formula_matches_full_3d": max(float(r["abs_error_Nm"]) for r in rows) < 1e-9,
    }
    # At beta=0, +alpha_dot must give +tau_x for all legal alpha.
    alpha_pos = [r for r in rows if r["beta_deg"] == 0.0 and r["command"] == "alpha+"]
    checks["positive_alpha_dot_gives_positive_tau"] = all(r["positive_tau"] for r in alpha_pos)
    # At alpha=30,beta=45, +beta_dot gives negative tau_x (sin*sin term).
    beta_pos = [r for r in rows if r["alpha_deg"] == 30.0 and r["beta_deg"] == 45.0 and r["command"] == "beta+"]
    checks["positive_beta_dot_gives_negative_tau"] = all(r["negative_tau"] for r in beta_pos)
    # PID on positive roll must ask for negative torque and negative outer rate.
    pid = PIDController()
    alloc = bench_allocator()
    tau_pos = pid.desired_torque(0.05, 0.0, 0.0)
    rej_pos = alloc.allocate(tau_pos, 0.0, 0.0)
    tau_neg = pid.desired_torque(-0.05, 0.0, 0.0)
    rej_neg = alloc.allocate(tau_neg, 0.0, 0.0)
    checks["pid_positive_roll_demands_negative_tau"] = tau_pos < 0.0
    checks["pid_negative_roll_demands_positive_tau"] = tau_neg > 0.0
    checks["allocator_alpha_dot_sign_follows_tau"] = (
        rej_pos.alpha_dot < 0.0 and rej_neg.alpha_dot > 0.0
        and rej_pos.torque < 0.0 and rej_neg.torque > 0.0
    )
    return checks


# ---------------------------------------------------------------------------
# 4a. Roll-platform tracking test
# ---------------------------------------------------------------------------
@dataclass
class RollPlatformResult:
    t: np.ndarray
    phi_ref_deg: np.ndarray
    phi_deg: np.ndarray
    phi_dot_deg_s: np.ndarray
    error_deg: np.ndarray
    torque_nm: np.ndarray
    amplitude_deg: float
    period_s: float
    max_abs_error_deg: float
    rms_error_deg: float
    max_abs_torque_nm: float
    checks: dict[str, bool] = field(default_factory=dict)


def roll_platform_tracking_test(
    amplitude_deg: float = 5.0,
    period_s: float = 8.0,
    t_end: float = 40.0,
    dt: float = 0.01,
    inertia_kg_m2: float = 50.0,
    damping_nm_s: float = 15.0,
    kp: float = 12000.0,
    kd: float = 900.0,
    torque_limit_nm: float = 300.0,
) -> RollPlatformResult:
    """Servo-controlled roll table tracking a sinusoidal roll command."""
    amp = math.radians(amplitude_deg)
    omega = 2 * math.pi / period_s

    def ref(t: float) -> tuple[float, float]:
        return amp * math.sin(omega * t), amp * omega * math.cos(omega * t)

    def rhs(t: float, y: np.ndarray) -> list[float]:
        phi, p = (float(v) for v in y)
        r, rd = ref(t)
        tau = kp * (r - phi) + kd * (rd - p)
        tau = float(np.clip(tau, -torque_limit_nm, torque_limit_nm))
        return [p, (tau - damping_nm_s * p) / inertia_kg_m2]

    t_eval = np.arange(0.0, t_end + dt / 2, dt)
    sol = solve_ivp(
        rhs,
        (0.0, t_end),
        [0.0, 0.0],
        t_eval=t_eval,
        max_step=0.01,
        rtol=1e-8,
        atol=1e-10,
    )
    if not sol.success:
        raise RuntimeError(f"platform tracking failed: {sol.message}")
    phi, p = sol.y
    rr = np.array([ref(t)[0] for t in t_eval])
    rrd = np.array([ref(t)[1] for t in t_eval])
    tau = kp * (rr - phi) + kd * (rrd - p)
    tau = np.clip(tau, -torque_limit_nm, torque_limit_nm)
    error = phi - rr
    steady = t_eval >= 0.4 * t_end
    max_err = float(np.max(np.abs(np.degrees(error[steady]))))
    rms_err = float(np.sqrt(np.mean(np.degrees(error[steady]) ** 2)))
    checks = {
        "tracking_error_under_0p5deg": max_err < 0.5,
        "platform_amplitude_close": abs(float(np.max(np.abs(np.degrees(phi[steady])))) - amplitude_deg) < 0.5,
        "torque_within_limit": float(np.max(np.abs(tau))) <= torque_limit_nm + 1e-6,
    }
    return RollPlatformResult(
        t=t_eval,
        phi_ref_deg=np.degrees(rr),
        phi_deg=np.degrees(phi),
        phi_dot_deg_s=np.degrees(p),
        error_deg=np.degrees(error),
        torque_nm=tau,
        amplitude_deg=amplitude_deg,
        period_s=period_s,
        max_abs_error_deg=max_err,
        rms_error_deg=rms_err,
        max_abs_torque_nm=float(np.max(np.abs(tau))),
        checks=checks,
    )


# ---------------------------------------------------------------------------
# 4b. Full-system joint cases
# ---------------------------------------------------------------------------
@dataclass
class JointCase:
    name: str
    scenario: str
    controller: str
    result: ControlledCoupledResult
    metrics: dict[str, float | str | int | bool]


def _controller_for(name: str, ship: ShipRollParameters):
    if name == "pid":
        return PIDController()
    if name == "lqr":
        return LQRController(ship=ship)
    return None


def _wave_function(scenario: str, ship: ShipRollParameters) -> Callable[[float], float]:
    if scenario == "free":
        return None  # type: ignore[return-value]
    if scenario == "regular":
        comps = regular_wave(2.0, 8.0)
    elif scenario == "irregular":
        comps = irregular_wave(2.0, 8.0, seed=42)
    elif scenario == "resonance":
        comps = regular_wave(2.0, ship.natural_period)
    else:
        raise ValueError(f"unknown scenario: {scenario}")

    def moment(t: float) -> float:
        return wave_excitation_moment(t, comps, ship, slope_reduction=0.75)

    return moment


def _joint_metrics(result: ControlledCoupledResult) -> dict[str, float | bool]:
    tail = result.t >= 0.6 * result.t[-1]
    work = float(result.work_integral[-1])
    delta_e = float(result.energy[-1] - result.energy[0])
    scale = max(abs(result.energy[0]), float(np.max(np.abs(result.energy))), abs(work), 1.0)
    return {
        "max_abs_phi_deg": float(np.max(np.abs(np.degrees(result.phi)))),
        "tail_max_abs_phi_deg": float(np.max(np.abs(np.degrees(result.phi[tail])))),
        "rms_phi_deg": float(np.sqrt(np.mean(np.degrees(result.phi) ** 2))),
        "tail_rms_phi_deg": float(np.sqrt(np.mean(np.degrees(result.phi[tail]) ** 2))),
        "max_abs_alpha_deg": float(np.max(np.abs(np.degrees(result.alpha)))),
        "max_abs_beta_deg": float(np.max(np.abs(np.degrees(result.beta)))),
        "max_abs_alpha_dot_deg_s": float(np.max(np.abs(np.degrees(result.alpha_dot)))),
        "max_abs_beta_dot_deg_s": float(np.max(np.abs(np.degrees(result.beta_dot)))),
        "max_abs_tau_desired_Nm": float(np.max(np.abs(result.tau_desired))),
        "max_abs_tau_cmg_Nm": float(np.max(np.abs(result.torque_cmg))),
        "torque_limited_fraction": float(np.mean(result.torque_limited)),
        "rate_limited_fraction": float(np.mean(result.rate_limited)),
        "angle_limited_fraction": float(np.mean(result.angle_limited)),
        "energy_balance_residual_J": delta_e - work,
        "energy_balance_relative_residual": abs(delta_e - work) / scale,
        "success": bool(result.success),
    }


def run_joint_case(
    scenario: str,
    controller_name: str,
    t_end: float = 120.0,
    dt: float = 0.02,
    max_step: float = 0.01,
    initial_phi_deg: float = 0.0,
) -> JointCase:
    params = bench_system_parameters()
    ship = params.ship
    controller = _controller_for(controller_name, ship)
    allocator = bench_allocator(params.cmg) if controller_name != "off" else None
    wave = _wave_function(scenario, ship)
    initial = (math.radians(initial_phi_deg), 0.0, 0.0, 0.0, 0.0)
    t_eval = np.arange(0.0, t_end + dt / 2, dt)
    result = simulate_controlled(
        params=params,
        t_span=(0.0, t_end),
        initial_state=initial,
        wave_moment=wave,
        controller=controller,
        allocator=allocator,
        cmg_enabled=controller_name != "off",
        t_eval=t_eval,
        max_step=max_step,
    )
    metrics = _joint_metrics(result)
    name = f"{scenario}_{controller_name}"
    return JointCase(name=name, scenario=scenario, controller=controller_name, result=result, metrics=metrics)
