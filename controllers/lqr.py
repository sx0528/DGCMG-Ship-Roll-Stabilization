"""Continuous-time LQR roll controller.

The design model is the linearized single-degree-of-freedom roll plant

    x = [phi, phi_dot]^T
    x_dot = A x + B u
    A = [[0, 1], [-C/I, -B/I]]
    B = [[0], [1/I]]

with ``u`` the desired roll torque.  The gain ``K`` solves the continuous
algebraic Riccati equation for ``Q = diag(q_phi, q_phi_dot)`` and ``R = r``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.linalg import solve_continuous_are

from simulation.parameters import ShipRollParameters


@dataclass
class LQRController:
    """LQR torque controller for a specified roll plant."""

    ship: ShipRollParameters = field(default_factory=ShipRollParameters)
    q_phi: float = 100.0
    q_phi_dot: float = 1.0
    r_torque: float = 1.0e-7
    name: str = "LQR"

    def __post_init__(self) -> None:
        if self.q_phi <= 0 or self.q_phi_dot <= 0 or self.r_torque <= 0:
            raise ValueError("LQR weights must be positive")
        plant = self.ship
        A = np.array(
            [
                [0.0, 1.0],
                [
                    -plant.restoring_coefficient / plant.effective_inertia,
                    -plant.damping_coefficient / plant.effective_inertia,
                ],
            ]
        )
        B = np.array([[0.0], [1.0 / plant.effective_inertia]])
        Q = np.diag([float(self.q_phi), float(self.q_phi_dot)])
        R = np.array([[float(self.r_torque)]])
        P = solve_continuous_are(A, B, Q, R)
        K = np.linalg.solve(R, B.T @ P)
        self.A = A
        self.B = B
        self.Q = Q
        self.R = R
        self.P = P
        self.K = K
        self.kp = float(K[0, 0])
        self.kd = float(K[0, 1])

    def desired_torque(self, phi: float, phi_dot: float, integral_phi: float = 0.0) -> float:
        """Return desired roll torque [N*m], ``u = -K x``."""
        return float(-(self.kp * phi + self.kd * phi_dot))

    def integral_rate(self, phi: float, integral_phi: float, tau_desired: float, allocation) -> float:
        """LQR has no integral state."""
        return 0.0

    @property
    def closed_loop_eigenvalues(self) -> np.ndarray:
        return np.linalg.eigvals(self.A - self.B @ self.K)

    def to_dict(self) -> dict[str, object]:
        return {
            "controller": self.name,
            "q_phi": float(self.q_phi),
            "q_phi_dot": float(self.q_phi_dot),
            "r_torque": float(self.r_torque),
            "kp": self.kp,
            "kd": self.kd,
            "closed_loop_eigenvalues": [complex(v).real for v in self.closed_loop_eigenvalues],
        }
