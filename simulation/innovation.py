"""Innovation-study controllers and singularity metrics.

This module keeps the innovation experiments reproducible without changing
the validated baseline modules.  It adds:

* :class:`SingularityAwareAllocator` -- a two-gimbal weighted least-squares
  allocator with a singularity-escape/soft-limit policy;
* :class:`FiniteHorizonMPC` -- a linear receding-horizon MPC whose finite
  horizon feedback law is obtained by a discrete Riccati recursion;
* helpers describing the roll torque-map singular values and authority.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.linalg import expm

from controllers.allocator import AllocationResult
from models.dgcmg import DualFrameCMG
from simulation.parameters import ShipRollParameters


def roll_authority(alpha: float, beta: float, h: float) -> float:
    """Norm of the roll-torque row [N*m*s] of the 2-gimbal torque map."""
    return float(h * math.hypot(math.cos(alpha) * math.cos(beta), math.sin(alpha) * math.sin(beta)))


def roll_row(alpha: float, beta: float, h: float) -> np.ndarray:
    """Roll row ``[A_x,alpha, A_x,beta]`` [N*m*s]."""
    return np.array(
        [h * math.cos(alpha) * math.cos(beta), -h * math.sin(alpha) * math.sin(beta)],
        dtype=float,
    )


def torque_map_singular_values(cmg: DualFrameCMG, alpha: float, beta: float) -> np.ndarray:
    """Singular values of the full 3x2 CMG torque map."""
    return np.linalg.svd(cmg.torque_map(alpha, beta), compute_uv=False)


@dataclass
class SingularityAwareAllocator:
    """Weighted two-gimbal allocation with singularity escape.

    The baseline allocator uses only the outer gimbal.  This allocator
    minimizes ``w_a * alpha_dot^2 + w_b * beta_dot^2`` subject to the roll
    torque row.  Near ``|beta| -> 90 deg`` it weights the inner channel lower
    and then increases that weight again only when the roll authority row is
    actually small.  Near the inner travel limit it adds a soft restoring
    rate toward the interior, which is the singularity-avoidance mechanism.
    """

    cmg: DualFrameCMG
    alpha_rate_limit: float = 2.0
    beta_rate_limit: float = 2.0
    authority_floor: float = 0.10
    beta_soft_limit_deg: float = 82.0
    beta_center_gain: float = 0.6
    boundary_tol: float = 1.0e-9

    @property
    def h(self) -> float:
        return float(self.cmg.params.flywheel.spin_angular_momentum)

    @property
    def alpha_min(self) -> float:
        return float(self.cmg.params.alpha_min_rad)

    @property
    def alpha_max(self) -> float:
        return float(self.cmg.params.alpha_max_rad)

    @property
    def beta_min(self) -> float:
        return float(self.cmg.params.beta_min_rad)

    @property
    def beta_max(self) -> float:
        return float(self.cmg.params.beta_max_rad)

    def allocate(self, tau_desired: float, alpha: float, beta: float) -> AllocationResult:
        tau_desired = float(tau_desired)
        if not math.isfinite(tau_desired):
            tau_desired = 0.0
        h = self.h
        a_alpha = h * math.cos(alpha) * math.cos(beta)
        a_beta = -h * math.sin(alpha) * math.sin(beta)
        norm = math.hypot(a_alpha, a_beta)
        singular = norm < self.authority_floor * h

        beta_deg = math.degrees(beta)
        beta_steer = 0.0
        if abs(beta_deg) > self.beta_soft_limit_deg:
            margin = min(1.0, (abs(beta_deg) - self.beta_soft_limit_deg) / 8.0)
            beta_steer = -math.copysign(self.beta_rate_limit * margin, beta)

        if singular:
            # Escape by driving beta towards zero.  Once cos(beta) is
            # nonzero, the alpha channel regains roll authority.
            raw_alpha_dot = 0.0
            raw_beta_dot = beta_steer if beta_steer != 0.0 else -math.copysign(
                self.beta_rate_limit * 0.5, beta
            )
        else:
            # Prefer the outer gimbal when cos(beta) is healthy; switch to a
            # weighted minimum-norm blend when the inner angle is near 90 deg.
            w_alpha = 1.0
            w_beta = 1.0 + (abs(math.cos(beta)) / 0.35) ** 2
            denom = a_alpha * a_alpha / w_alpha + a_beta * a_beta / w_beta
            if denom <= 1.0e-18:
                raw_alpha_dot = 0.0
                raw_beta_dot = 0.0
            else:
                raw_alpha_dot = (a_alpha / w_alpha) * tau_desired / denom
                raw_beta_dot = (a_beta / w_beta) * tau_desired / denom
            raw_beta_dot += beta_steer
            # In normal operation, gently recentre beta so it does not drift
            # into the singular region.
            if abs(beta_deg) <= self.beta_soft_limit_deg:
                raw_beta_dot += -self.beta_center_gain * beta

        rate_limited_alpha = abs(raw_alpha_dot) > self.alpha_rate_limit + 1.0e-12
        alpha_dot = float(np.clip(raw_alpha_dot, -self.alpha_rate_limit, self.alpha_rate_limit))
        at_upper = alpha >= self.alpha_max - self.boundary_tol
        at_lower = alpha <= self.alpha_min + self.boundary_tol
        angle_limited = (at_upper and alpha_dot > 0.0) or (at_lower and alpha_dot < 0.0)
        if angle_limited:
            alpha_dot = 0.0

        rate_limited_beta = abs(raw_beta_dot) > self.beta_rate_limit + 1.0e-12
        beta_dot = float(np.clip(raw_beta_dot, -self.beta_rate_limit, self.beta_rate_limit))
        at_upper_b = beta >= self.beta_max - self.boundary_tol
        at_lower_b = beta <= self.beta_min + self.boundary_tol
        beta_angle_limited = (at_upper_b and beta_dot > 0.0) or (
            at_lower_b and beta_dot < 0.0
        )
        if beta_angle_limited:
            beta_dot = 0.0

        torque = h * (
            math.cos(alpha) * math.cos(beta) * alpha_dot
            - math.sin(alpha) * math.sin(beta) * beta_dot
        )
        tolerance = 1.0e-9 * max(1.0, abs(tau_desired))
        torque_limited = singular or abs(torque - tau_desired) > tolerance
        return AllocationResult(
            tau_desired=tau_desired,
            torque=float(torque),
            alpha_dot=float(alpha_dot),
            beta_dot=float(beta_dot),
            saturated_alpha=bool(rate_limited_alpha or angle_limited or singular),
            saturated_beta=bool(rate_limited_beta or beta_angle_limited),
            rate_limited=bool(rate_limited_alpha or rate_limited_beta),
            angle_limited=bool(angle_limited or beta_angle_limited),
            torque_limited=bool(torque_limited),
            singular=bool(singular),
        )


@dataclass
class FiniteHorizonMPC:
    """Receding-horizon linear MPC for the roll plant.

    The internal prediction model is the 2-state [phi, phi_dot] plant with
    torque input.  With a zero terminal cost and a finite horizon ``N`` the
    first move is ``u = -K x`` where K is obtained by backward Riccati
    recursion.  The torque is clipped by the downstream allocator, so input
    constraints are respected at the actuator level.
    """

    ship: ShipRollParameters
    horizon: int = 100
    dt: float = 0.02
    q_phi: float = 2.0e5
    q_phi_dot: float = 10.0
    r_torque: float = 1.0e-6
    name: str = "MPC"

    def __post_init__(self) -> None:
        if self.horizon < 1 or self.dt <= 0:
            raise ValueError("horizon and dt must be positive")
        A = np.array(
            [
                [0.0, 1.0],
                [
                    -self.ship.restoring_coefficient / self.ship.effective_inertia,
                    -self.ship.damping_coefficient / self.ship.effective_inertia,
                ],
            ]
        )
        B = np.array([[0.0], [1.0 / self.ship.effective_inertia]])
        M = expm(np.block([[A, B], [np.zeros((1, 3))]]) * self.dt)
        self.A_d = M[:2, :2]
        self.B_d = M[:2, 2:3]
        Q = np.diag([float(self.q_phi), float(self.q_phi_dot)])
        R = np.array([[float(self.r_torque)]])
        P = np.zeros((2, 2))
        K = None
        for _ in range(self.horizon):
            S = R + self.B_d.T @ P @ self.B_d
            K = np.linalg.solve(S, self.B_d.T @ P @ self.A_d)
            P = Q + self.A_d.T @ P @ self.A_d - self.A_d.T @ P @ self.B_d @ K
        self.P = P
        self.K = np.asarray(K, dtype=float).reshape(1, 2)
        self.kp = float(self.K[0, 0])
        self.kd = float(self.K[0, 1])

    def desired_torque(self, phi: float, phi_dot: float, integral_phi: float = 0.0) -> float:
        return float(-(self.kp * phi + self.kd * phi_dot))

    def integral_rate(self, phi: float, integral_phi: float, tau_desired: float, allocation) -> float:
        return 0.0

    def to_dict(self) -> dict[str, float | int | str]:
        return {
            "controller": self.name,
            "horizon": self.horizon,
            "dt": self.dt,
            "q_phi": self.q_phi,
            "q_phi_dot": self.q_phi_dot,
            "r_torque": self.r_torque,
            "kp": self.kp,
            "kd": self.kd,
        }
