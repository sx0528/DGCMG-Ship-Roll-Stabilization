"""Single-CMG roll torque allocation with rate and angle constraints.

The CMG roll channel is

    tau_x = h * (cos(alpha) cos(beta) * alpha_dot
                 - sin(alpha) sin(beta) * beta_dot)

For the basic roll controller the inner gimbal is held near zero and the
desired roll torque is allocated to the outer gimbal.  The allocator reports
whether the request was clipped by the rate limit, the outer-gimbal travel
limit, or the torque capability at the current pose.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from models.dgcmg import DualFrameCMG


@dataclass(frozen=True)
class AllocationResult:
    """Result of one torque-allocation call."""

    tau_desired: float
    torque: float
    alpha_dot: float
    beta_dot: float
    saturated_alpha: bool
    saturated_beta: bool
    rate_limited: bool
    angle_limited: bool
    torque_limited: bool
    singular: bool


@dataclass
class SingleCMGTorqueAllocator:
    """Map a desired roll torque to constrained gimbal-rate commands."""

    cmg: DualFrameCMG
    alpha_rate_limit: float = 2.0
    beta_rate_limit: float = 2.0
    tau_beta: float = 0.1
    cos_floor: float = 1.0e-6
    boundary_tol: float = 1.0e-9

    def __post_init__(self) -> None:
        if self.alpha_rate_limit <= 0 or self.beta_rate_limit <= 0:
            raise ValueError("rate limits must be positive")
        if self.tau_beta <= 0:
            raise ValueError("tau_beta must be positive")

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
        """Allocate ``tau_desired`` to the outer/inner gimbal rate commands."""
        tau_desired = float(tau_desired)
        if not math.isfinite(tau_desired):
            tau_desired = 0.0
        cos_eff = math.cos(alpha) * math.cos(beta)
        singular = abs(cos_eff) < self.cos_floor

        if singular:
            raw_alpha_dot = 0.0
        else:
            raw_alpha_dot = tau_desired / (self.h * cos_eff)

        rate_limited = abs(raw_alpha_dot) > self.alpha_rate_limit + 1.0e-12
        alpha_dot = float(np.clip(raw_alpha_dot, -self.alpha_rate_limit, self.alpha_rate_limit))

        at_upper = alpha >= self.alpha_max - self.boundary_tol
        at_lower = alpha <= self.alpha_min + self.boundary_tol
        angle_limited = (at_upper and alpha_dot > 0.0) or (at_lower and alpha_dot < 0.0)
        if angle_limited:
            alpha_dot = 0.0

        raw_beta_dot = -beta / self.tau_beta
        beta_rate_limited = abs(raw_beta_dot) > self.beta_rate_limit + 1.0e-12
        beta_dot = float(np.clip(raw_beta_dot, -self.beta_rate_limit, self.beta_rate_limit))
        beta_at_upper = beta >= self.beta_max - self.boundary_tol
        beta_at_lower = beta <= self.beta_min + self.boundary_tol
        beta_angle_limited = (beta_at_upper and beta_dot > 0.0) or (
            beta_at_lower and beta_dot < 0.0
        )
        if beta_angle_limited:
            beta_dot = 0.0

        torque = self.h * (
            math.cos(alpha) * math.cos(beta) * alpha_dot
            - math.sin(alpha) * math.sin(beta) * beta_dot
        )
        tolerance = 1.0e-9 * max(1.0, abs(tau_desired))
        torque_limited = singular or abs(torque - tau_desired) > tolerance
        return AllocationResult(
            tau_desired=tau_desired,
            torque=float(torque),
            alpha_dot=alpha_dot,
            beta_dot=beta_dot,
            saturated_alpha=bool(rate_limited or angle_limited or singular),
            saturated_beta=bool(beta_rate_limited or beta_angle_limited),
            rate_limited=bool(rate_limited),
            angle_limited=bool(angle_limited),
            torque_limited=bool(torque_limited),
            singular=bool(singular),
        )
