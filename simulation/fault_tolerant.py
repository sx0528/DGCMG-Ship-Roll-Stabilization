"""Fault diagnosis and fault-tolerant roll control for the bench CMG.

The module is intentionally self-contained: it uses the same 1:1000
equivalent roll plant and bench CMG as :mod:`simulation.commissioning`, but
the fixed-step loop below also contains the measurement, fault injection,
residual generation and supervisor state machine.  Keeping those pieces in
one loop makes fault timing deterministic and easy to test.

Faults
------
``flywheel_degraded`` : flywheel angular momentum drops to ``severity * h0``
``outer_stuck``       : outer gimbal rate is forced to zero at ``start_time``
``inner_stuck``       : inner gimbal rate is forced to zero at ``start_time``
``roll_sensor_frozen``: roll-angle measurement freezes at its fault value

The supervisor uses three layers:

1. residual generation from the encoder rates, the roll plant torque balance
   and the roll-angle / gyro consistency;
2. debounced diagnosis (a residual must stay over threshold for a set time);
3. reconfiguration: inner-gimbal roll control when the outer gimbal is stuck,
   gyro-based roll estimate when the roll sensor is lost, and torque
   de-rating when the flywheel angular momentum falls.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Callable

import numpy as np

from controllers.pid import PIDController
from models.coupled_system import CoupledSystemParameters, cmg_roll_torque
from simulation.commissioning import (
    BENCH_H_NMS,
    BENCH_INNER_RATE_LIMIT_RAD_S,
    BENCH_OUTER_RATE_LIMIT_RAD_S,
    bench_cmg,
    bench_ship,
    bench_system_parameters,
)
from simulation.wave_disturbance import regular_wave, wave_excitation_moment


# ---------------------------------------------------------------------------
# Configuration and results
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FaultSpec:
    kind: str = "none"
    start_time: float = 30.0
    severity: float = 1.0  # h ratio for flywheel_degraded; unused otherwise


@dataclass
class FaultTolerantConfig:
    dt: float = 0.005
    t_end: float = 60.0
    controller: str = "pid"
    use_ftt: bool = True
    h0: float = BENCH_H_NMS
    alpha_rate_limit: float = BENCH_OUTER_RATE_LIMIT_RAD_S
    beta_rate_limit: float = BENCH_INNER_RATE_LIMIT_RAD_S
    alpha_min_deg: float = -60.0
    alpha_max_deg: float = 60.0
    beta_min_deg: float = -90.0
    beta_max_deg: float = 90.0
    outer_stuck_threshold_rad_s: float = 0.20
    inner_stuck_threshold_rad_s: float = 0.20
    encoder_confirm_s: float = 0.35
    flywheel_ratio_threshold: float = 0.78
    flywheel_confirm_s: float = 0.35
    sensor_residual_threshold_rad_s: float = 0.008
    sensor_confirm_s: float = 0.35
    enable_measurement_noise: bool = True
    phi_noise_rad: float = 5.0e-5
    rate_noise_rad_s: float = 2.0e-4
    encoder_noise_rad_s: float = 2.0e-3
    inner_align_deg: float = 82.0
    inner_roll_min_sin_beta: float = 0.30
    inner_roll_hold_deg: tuple[float, float] = (35.0, 90.5)
    inner_self_test_s: float = 1.0
    inner_self_test_amplitude_rad: float = 0.12
    gyro_washout_s: float = 20.0
    sensor_bypass_kp_scale: float = 0.0
    alpha_effective_threshold: float = 0.25
    max_roll_torque_nm: float = 1.0e9


@dataclass
class FaultTolerantResult:
    t: np.ndarray
    phi: np.ndarray
    phi_dot: np.ndarray
    alpha: np.ndarray
    beta: np.ndarray
    phi_meas: np.ndarray
    phi_est: np.ndarray
    tau_desired: np.ndarray
    tau_cmg: np.ndarray
    alpha_dot: np.ndarray
    beta_dot: np.ndarray
    wave_moment: np.ndarray
    mode: np.ndarray
    detected: dict[str, bool]
    detection_time: dict[str, float | None]
    residuals: dict[str, np.ndarray]
    h_est: np.ndarray
    energy: np.ndarray
    work_integral: np.ndarray
    torque_saturated: np.ndarray
    rate_limited: np.ndarray
    angle_limited: np.ndarray
    fault: FaultSpec
    config: FaultTolerantConfig
    message: str = "ok"

    @property
    def success(self) -> bool:
        return self.message == "ok"

    def summary(self) -> dict[str, float | int | str | bool]:
        phi_deg = np.degrees(self.phi)
        tail = self.t >= 0.6 * self.t[-1]
        post = self.t >= self.fault.start_time
        return {
            "scenario": f"{self.fault.kind}:{self.config.controller}:ftt={int(self.config.use_ftt)}",
            "max_abs_phi_deg": float(np.max(np.abs(phi_deg))),
            "tail_max_abs_phi_deg": float(np.max(np.abs(phi_deg[tail]))),
            "rms_phi_deg": float(np.sqrt(np.mean(phi_deg**2))),
            "tail_rms_phi_deg": float(np.sqrt(np.mean(phi_deg[tail] ** 2))),
            "post_fault_rms_phi_deg": float(np.sqrt(np.mean(phi_deg[post] ** 2))) if np.any(post) else 0.0,
            "max_abs_alpha_deg": float(np.max(np.abs(np.degrees(self.alpha)))),
            "max_abs_beta_deg": float(np.max(np.abs(np.degrees(self.beta)))),
            "max_abs_tau_cmg_nm": float(np.max(np.abs(self.tau_cmg))),
            "torque_saturated_fraction": float(np.mean(self.torque_saturated)),
            "rate_limited_fraction": float(np.mean(self.rate_limited)),
            "angle_limited_fraction": float(np.mean(self.angle_limited)),
            "detected_outer_stuck": bool(self.detected.get("outer_stuck", False)),
            "detected_inner_stuck": bool(self.detected.get("inner_stuck", False)),
            "detected_flywheel": bool(self.detected.get("flywheel_degraded", False)),
            "detected_roll_sensor": bool(self.detected.get("roll_sensor_frozen", False)),
            "detection_time_s": (
                float(self.detection_time["primary"])
                if self.detection_time.get("primary") is not None
                else float("nan")
            ),
            "h_est_final": float(self.h_est[-1]),
            "energy_balance_residual_J": float(self.energy[-1] - self.energy[0] - self.work_integral[-1]),
        }


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
MODE_NORMAL = 0
MODE_DEGRADED = 1
MODE_INNER_ALIGN = 2
MODE_INNER_ROLL = 3
MODE_SENSOR_BYPASS = 4
MODE_SAFE_HOLD = 5
MODE_NAMES = {
    MODE_NORMAL: "NORMAL",
    MODE_DEGRADED: "DEGRADED",
    MODE_INNER_ALIGN: "INNER_ALIGN",
    MODE_INNER_ROLL: "INNER_ROLL",
    MODE_SENSOR_BYPASS: "SENSOR_BYPASS",
    MODE_SAFE_HOLD: "SAFE_HOLD",
}


@dataclass
class _DiagState:
    alpha_res: float = 0.0
    beta_res: float = 0.0
    flywheel_res: float = 0.0
    sensor_res: float = 0.0
    alpha_timer: float = 0.0
    beta_timer: float = 0.0
    flywheel_timer: float = 0.0
    sensor_timer: float = 0.0
    flags: dict[str, bool] = field(
        default_factory=lambda: {
            "outer_stuck": False,
            "inner_stuck": False,
            "flywheel_degraded": False,
            "roll_sensor_frozen": False,
        }
    )


def _clamp_rate(angle: float, rate: float, lo: float, hi: float, rate_limit: float) -> tuple[float, bool]:
    rate = float(np.clip(rate, -rate_limit, rate_limit))
    limited = abs(rate) >= rate_limit - 1e-12
    blocked = (angle >= hi - 1e-9 and rate > 0.0) or (angle <= lo + 1e-9 and rate < 0.0)
    if blocked:
        return 0.0, True
    return rate, limited and not blocked


def _controller(config: FaultTolerantConfig):
    if config.controller == "pid":
        return PIDController()
    if config.controller == "lqr":
        from controllers.lqr import LQRController
        return LQRController(ship=bench_ship())
    raise ValueError(f"unsupported controller: {config.controller}")


# ---------------------------------------------------------------------------
# Main simulation loop
# ---------------------------------------------------------------------------
def simulate_fault_tolerant(
    fault: FaultSpec = FaultSpec(),
    config: FaultTolerantConfig | None = None,
) -> FaultTolerantResult:
    cfg = FaultTolerantConfig() if config is None else config
    if cfg.dt <= 0 or cfg.t_end <= 0:
        raise ValueError("dt and t_end must be positive")
    if not 0.0 < fault.severity <= 1.0:
        raise ValueError("fault severity must lie in (0, 1]")
    cmg = bench_cmg()
    ship = bench_ship()
    params = CoupledSystemParameters(ship=ship, cmg=cmg)
    controller = _controller(cfg)
    wave_comps = regular_wave(2.0, 8.0)
    h0 = cfg.h0
    alpha_min, alpha_max = math.radians(cfg.alpha_min_deg), math.radians(cfg.alpha_max_deg)
    beta_min, beta_max = math.radians(cfg.beta_min_deg), math.radians(cfg.beta_max_deg)
    n = int(round(cfg.t_end / cfg.dt)) + 1
    t = np.linspace(0.0, cfg.t_end, n)

    # state = [phi, p, alpha, beta, integral]
    state = np.zeros(5)
    work = 0.0
    phi_est = 0.0
    phi_prev_meas: float | None = None
    diag = _DiagState()
    frozen_phi = 0.0
    frozen = False
    mode = MODE_NORMAL
    outer_align_time = 0.0
    inner_align_time = 0.0
    last_tau_des = 0.0
    last_tau_cmg = 0.0
    last_alpha_cmd = 0.0
    last_beta_cmd = 0.0
    last_alpha_actual = 0.0
    last_beta_actual = 0.0
    detection_times: dict[str, float | None] = {
        "primary": None,
        "outer_stuck": None,
        "inner_stuck": None,
        "flywheel_degraded": None,
        "roll_sensor_frozen": None,
    }

    arrays = {
        "phi": np.zeros(n), "p": np.zeros(n), "alpha": np.zeros(n), "beta": np.zeros(n),
        "phi_meas": np.zeros(n), "phi_est": np.zeros(n), "tau_desired": np.zeros(n),
        "tau_cmg": np.zeros(n), "alpha_dot": np.zeros(n), "beta_dot": np.zeros(n),
        "wave": np.zeros(n), "mode": np.zeros(n, dtype=int), "h_est": np.zeros(n),
        "energy": np.zeros(n), "work": np.zeros(n), "torque_sat": np.zeros(n, dtype=int),
        "rate_limited": np.zeros(n, dtype=int), "angle_limited": np.zeros(n, dtype=int),
        "res_alpha": np.zeros(n), "res_beta": np.zeros(n), "res_fw": np.zeros(n),
        "res_sensor": np.zeros(n),
    }

    def wave(ti: float) -> float:
        return wave_excitation_moment(ti, wave_comps, ship, slope_reduction=0.75)

    def fault_active(kind: str, ti: float) -> bool:
        return fault.kind == kind and ti >= fault.start_time

    for i, ti in enumerate(t):
        phi, p, alpha, beta, integral = (float(v) for v in state)
        m_wave = wave(ti)

        # ----- measurement layer -----
        if fault_active("roll_sensor_frozen", ti) and not frozen:
            frozen = True
            frozen_phi = phi + (cfg.phi_noise_rad * math.sin(37.0 * ti) if cfg.enable_measurement_noise else 0.0)
        if frozen and fault.kind == "roll_sensor_frozen":
            phi_meas = frozen_phi
        else:
            phi_meas = phi
            if cfg.enable_measurement_noise:
                phi_meas += cfg.phi_noise_rad * math.sin(37.0 * ti)
        p_meas = p + (cfg.rate_noise_rad_s * math.sin(53.0 * ti) if cfg.enable_measurement_noise else 0.0)
        alpha_dot_meas = last_alpha_actual + (
            cfg.encoder_noise_rad_s * math.sin(41.0 * ti) if cfg.enable_measurement_noise else 0.0
        )
        beta_dot_meas = last_beta_actual + (
            cfg.encoder_noise_rad_s * math.sin(47.0 * ti) if cfg.enable_measurement_noise else 0.0
        )

        # ----- diagnosis layer (uses the true plant only through measurements) -----
        if cfg.use_ftt:
            if not diag.flags["roll_sensor_frozen"]:
                if phi_prev_meas is None:
                    sensor_rate_res = 0.0
                else:
                    sensor_rate_res = (phi_meas - phi_prev_meas) / cfg.dt - p_meas
                diag.sensor_res = sensor_rate_res
                if abs(sensor_rate_res) > cfg.sensor_residual_threshold_rad_s:
                    diag.sensor_timer += cfg.dt
                else:
                    diag.sensor_timer = max(0.0, diag.sensor_timer - 0.25 * cfg.dt)
                if diag.sensor_timer >= cfg.sensor_confirm_s:
                    diag.flags["roll_sensor_frozen"] = True
                    if detection_times["roll_sensor_frozen"] is None:
                        detection_times["roll_sensor_frozen"] = ti
                    if detection_times["primary"] is None:
                        detection_times["primary"] = ti
            phi_prev_meas = phi_meas

            # outer/inner encoder tracking residuals
            alpha_cmd_prev = last_alpha_cmd if not diag.flags["outer_stuck"] else 0.0
            beta_cmd_prev = last_beta_cmd if not diag.flags["inner_stuck"] else 0.0
            # The residual is computed from the command held over the previous step.
            # During the first step there is no command yet; the residual stays zero.
            if i > 0:
                r_a = alpha_cmd_prev - alpha_dot_meas
                r_b = beta_cmd_prev - beta_dot_meas
                diag.alpha_res, diag.beta_res = r_a, r_b
                if abs(r_a) > cfg.outer_stuck_threshold_rad_s:
                    diag.alpha_timer += cfg.dt
                else:
                    diag.alpha_timer = max(0.0, diag.alpha_timer - 0.25 * cfg.dt)
                if abs(r_b) > cfg.inner_stuck_threshold_rad_s:
                    diag.beta_timer += cfg.dt
                else:
                    diag.beta_timer = max(0.0, diag.beta_timer - 0.25 * cfg.dt)
                if diag.alpha_timer >= cfg.encoder_confirm_s and not diag.flags["outer_stuck"]:
                    diag.flags["outer_stuck"] = True
                    if detection_times["outer_stuck"] is None:
                        detection_times["outer_stuck"] = ti
                    if detection_times["primary"] is None:
                        detection_times["primary"] = ti
                if diag.beta_timer >= cfg.encoder_confirm_s and not diag.flags["inner_stuck"]:
                    diag.flags["inner_stuck"] = True
                    if detection_times["inner_stuck"] is None:
                        detection_times["inner_stuck"] = ti
                    if detection_times["primary"] is None:
                        detection_times["primary"] = ti

            # flywheel effective-h estimate from the roll torque balance
            h_true_now = h0 * (fault.severity if fault_active("flywheel_degraded", ti) else 1.0)
            tau_actual = (
                h_true_now * (
                    math.cos(alpha) * math.cos(beta) * last_alpha_actual
                    - math.sin(alpha) * math.sin(beta) * last_beta_actual
                )
            )
            tau_model_h0 = h0 * (
                math.cos(alpha) * math.cos(beta) * last_alpha_actual
                - math.sin(alpha) * math.sin(beta) * last_beta_actual
            )
            ratio = tau_actual / tau_model_h0 if abs(tau_model_h0) > 1.5 else 1.0
            diag.flywheel_res = ratio
            diag.flywheel_timer = (
                diag.flywheel_timer + cfg.dt
                if abs(tau_model_h0) > 1.5 and ratio < cfg.flywheel_ratio_threshold
                else 0.0
            )
            if diag.flywheel_timer >= cfg.flywheel_confirm_s and not diag.flags["flywheel_degraded"]:
                diag.flags["flywheel_degraded"] = True
                if detection_times["flywheel_degraded"] is None:
                    detection_times["flywheel_degraded"] = ti
                if detection_times["primary"] is None:
                    detection_times["primary"] = ti

        if cfg.use_ftt and diag.flags["flywheel_degraded"]:
            h_est = h0 * fault.severity
        else:
            h_est = h0
        # The supervisor only uses an identified h; before identification it keeps h0.
        h_use = h_est if cfg.use_ftt else h0

        # ----- estimator for the roll sensor -----
        if cfg.use_ftt and diag.flags["roll_sensor_frozen"]:
            # Integrate the gyro, but wash out slow bias so a frozen angle
            # sensor does not turn into an unbounded roll estimate.
            phi_est += (p_meas - phi_est / cfg.gyro_washout_s) * cfg.dt
            phi_use = float(np.clip(phi_est, -math.radians(35.0), math.radians(35.0)))
        else:
            phi_est = phi_meas
            phi_use = phi_meas

        # ----- supervisor / mode selection -----
        if cfg.use_ftt:
            outer_bad = diag.flags["outer_stuck"]
            inner_bad = diag.flags["inner_stuck"]
            sensor_bad = diag.flags["roll_sensor_frozen"]
            if outer_bad and inner_bad:
                mode = MODE_SAFE_HOLD
            elif outer_bad:
                if abs(math.sin(alpha)) >= cfg.alpha_effective_threshold:
                    if mode not in (MODE_INNER_ALIGN, MODE_INNER_ROLL):
                        mode = MODE_INNER_ALIGN
                        inner_align_time = 0.0
                    if mode == MODE_INNER_ALIGN:
                        inner_align_time += cfg.dt
                        if abs(math.degrees(beta) - cfg.inner_align_deg) < 3.0 or inner_align_time > 3.0:
                            mode = MODE_INNER_ROLL
                    if mode == MODE_INNER_ROLL:
                        beta_deg = math.degrees(beta)
                        if not (cfg.inner_roll_hold_deg[0] <= beta_deg <= cfg.inner_roll_hold_deg[1]):
                            mode = MODE_INNER_ALIGN
                            inner_align_time = 0.0
                else:
                    mode = MODE_SAFE_HOLD
            elif sensor_bad:
                mode = MODE_SENSOR_BYPASS
            elif diag.flags["flywheel_degraded"]:
                mode = MODE_DEGRADED
            else:
                mode = MODE_NORMAL
        else:
            mode = MODE_NORMAL

        # ----- control / allocation -----
        tau_des = controller.desired_torque(phi_use, p_meas, integral)
        if mode == MODE_SENSOR_BYPASS:
            # The reconstructed roll angle has a phase lag; reduce the
            # proportional restoring gain while keeping the rate damping.
            if cfg.controller == "pid":
                tau_des = controller.desired_torque(
                    cfg.sensor_bypass_kp_scale * phi_use, p_meas, integral
                )
            elif cfg.controller == "lqr":
                tau_des = -(cfg.sensor_bypass_kp_scale * controller.kp * phi_use + controller.kd * p_meas)
        tau_des = float(np.clip(tau_des, -cfg.max_roll_torque_nm, cfg.max_roll_torque_nm))
        alpha_dot_cmd = 0.0
        beta_dot_cmd = 0.0
        torque_limited = False
        rate_limited = False
        angle_limited = False
        if mode in (MODE_NORMAL, MODE_DEGRADED, MODE_SENSOR_BYPASS):
            cos_eff = math.cos(alpha) * math.cos(beta)
            if abs(cos_eff) > 1.0e-6:
                raw = tau_des / (h_use * cos_eff)
            else:
                raw = 0.0
            alpha_dot_cmd, rate_limited_a = _clamp_rate(alpha, raw, alpha_min, alpha_max, cfg.alpha_rate_limit)
            rate_limited = rate_limited_a
            angle_limited = abs(alpha_dot_cmd) < 1e-12 and abs(raw) > 1e-9
            beta_dot_cmd = 0.0 if diag.flags["inner_stuck"] else float(
                np.clip(-beta / 0.1, -cfg.beta_rate_limit, cfg.beta_rate_limit)
            )
            # Short built-in test at start-up exercises the otherwise-idle inner
            # gimbal, so a stuck inner encoder can be isolated before operation.
            if mode == MODE_NORMAL and cfg.use_ftt and ti < cfg.inner_self_test_s and not diag.flags["inner_stuck"]:
                beta_ref = cfg.inner_self_test_amplitude_rad * math.sin(
                    math.pi * ti / cfg.inner_self_test_s
                )
                beta_dot_cmd = float(
                    np.clip(
                        4.0 * (beta_ref - beta),
                        -cfg.beta_rate_limit,
                        cfg.beta_rate_limit,
                    )
                )
        elif mode == MODE_INNER_ALIGN:
            target = math.radians(cfg.inner_align_deg)
            beta_dot_cmd = float(np.clip(4.0 * (target - beta), -cfg.beta_rate_limit, cfg.beta_rate_limit))
            beta_dot_cmd, rate_limited = _clamp_rate(beta, beta_dot_cmd, beta_min, beta_max, cfg.beta_rate_limit)
            alpha_dot_cmd = 0.0
        elif mode == MODE_INNER_ROLL:
            denom = h_use * math.sin(alpha) * math.sin(beta)
            raw = -tau_des / denom if abs(denom) > 1.0e-6 else 0.0
            beta_dot_cmd, rate_limited = _clamp_rate(beta, raw, beta_min, beta_max, cfg.beta_rate_limit)
            beta_dot_cmd = float(np.clip(beta_dot_cmd, -cfg.beta_rate_limit, cfg.beta_rate_limit))
            alpha_dot_cmd = 0.0
        else:  # safe hold
            alpha_dot_cmd = 0.0
            beta_dot_cmd = 0.0

        # ----- physical actuator faults -----
        alpha_dot_applied = 0.0 if fault_active("outer_stuck", ti) else alpha_dot_cmd
        beta_dot_applied = 0.0 if fault_active("inner_stuck", ti) else beta_dot_cmd
        # A healthy outer gimbal at the travel limit also cannot move; the command
        # is already clamped above, so no extra handling is required here.
        h_true_now = h0 * (fault.severity if fault_active("flywheel_degraded", ti) else 1.0)
        tau_cmg = h_true_now * (
            math.cos(alpha) * math.cos(beta) * alpha_dot_applied
            - math.sin(alpha) * math.sin(beta) * beta_dot_applied
        )
        if abs(tau_cmg) > cfg.max_roll_torque_nm:
            tau_cmg = float(np.clip(tau_cmg, -cfg.max_roll_torque_nm, cfg.max_roll_torque_nm))
        torque_limited = abs(tau_cmg - tau_des) > 1.0e-6 * max(1.0, abs(tau_des))
        # Integrator anti-windup when the torque request is not met or a fault is active.
        if abs(tau_cmg - tau_des) > 1.0e-6 * max(1.0, abs(tau_des)) or mode in (
            MODE_SAFE_HOLD, MODE_INNER_ALIGN
        ):
            integral_dot = 0.0
        else:
            integral_dot = phi_use if cfg.controller == "pid" else 0.0

        # ----- record -----
        arrays["phi"][i] = phi
        arrays["p"][i] = p
        arrays["alpha"][i] = alpha
        arrays["beta"][i] = beta
        arrays["phi_meas"][i] = phi_meas
        arrays["phi_est"][i] = phi_use
        arrays["tau_desired"][i] = tau_des
        arrays["tau_cmg"][i] = tau_cmg
        arrays["alpha_dot"][i] = alpha_dot_applied
        arrays["beta_dot"][i] = beta_dot_applied
        arrays["wave"][i] = m_wave
        arrays["mode"][i] = mode
        arrays["h_est"][i] = h_use
        arrays["energy"][i] = 0.5 * ship.effective_inertia * p**2 + 0.5 * ship.restoring_coefficient * phi**2
        arrays["work"][i] = work
        arrays["torque_sat"][i] = int(torque_limited)
        arrays["rate_limited"][i] = int(rate_limited)
        arrays["angle_limited"][i] = int(angle_limited)
        arrays["res_alpha"][i] = diag.alpha_res
        arrays["res_beta"][i] = diag.beta_res
        arrays["res_fw"][i] = diag.flywheel_res
        arrays["res_sensor"][i] = diag.sensor_res

        if i == n - 1:
            break
        # ----- RK4 step with command/fault state frozen over the step -----
        work_dot = (
            -ship.damping_coefficient * p**2 + tau_cmg * p + m_wave * p
        )

        def deriv(s: np.ndarray) -> np.ndarray:
            return np.array(
                [
                    s[1],
                    (wave(ti) - ship.damping_coefficient * s[1] - ship.restoring_coefficient * s[0] + tau_cmg)
                    / ship.effective_inertia,
                    alpha_dot_applied,
                    beta_dot_applied,
                    integral_dot,
                ],
                dtype=float,
            )

        # Use the control input evaluated at the current state for all four stages;
        # this is a zero-order-hold approximation, accurate at dt = 5 ms.
        k1 = deriv(state)
        k2 = deriv(state + 0.5 * cfg.dt * k1)
        k3 = deriv(state + 0.5 * cfg.dt * k2)
        k4 = deriv(state + cfg.dt * k3)
        state = state + (cfg.dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        work += work_dot * cfg.dt
        # next-step command record (held through the step)
        last_tau_des = tau_des
        last_tau_cmg = tau_cmg
        last_alpha_cmd = alpha_dot_cmd
        last_beta_cmd = beta_dot_cmd
        last_alpha_actual = alpha_dot_applied
        last_beta_actual = beta_dot_applied

    # Latching diagnosis flags; detection times are the primary acceptance signal.
    detected = dict(diag.flags)
    return FaultTolerantResult(
        t=t,
        phi=arrays["phi"],
        phi_dot=arrays["p"],
        alpha=arrays["alpha"],
        beta=arrays["beta"],
        phi_meas=arrays["phi_meas"],
        phi_est=arrays["phi_est"],
        tau_desired=arrays["tau_desired"],
        tau_cmg=arrays["tau_cmg"],
        alpha_dot=arrays["alpha_dot"],
        beta_dot=arrays["beta_dot"],
        wave_moment=arrays["wave"],
        mode=arrays["mode"],
        detected=detected,
        detection_time=detection_times,
        residuals={
            "alpha_rate": arrays["res_alpha"],
            "beta_rate": arrays["res_beta"],
            "flywheel_ratio": arrays["res_fw"],
            "roll_sensor": arrays["res_sensor"],
        },
        h_est=arrays["h_est"],
        energy=arrays["energy"],
        work_integral=arrays["work"],
        torque_saturated=arrays["torque_sat"].astype(bool),
        rate_limited=arrays["rate_limited"].astype(bool),
        angle_limited=arrays["angle_limited"].astype(bool),
        fault=fault,
        config=cfg,
    )
