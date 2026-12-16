"""PID roll-torque controller.

The controller output is a desired roll torque, not a gimbal command.  The
torque must be passed through :class:`SingleCMGTorqueAllocator` before it can
drive the CMG gimbals.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PIDController:
    """Roll PID with optional integral anti-windup."""

    kp: float = 200_000.0
    ki: float = 10_000.0
    kd: float = 400_000.0
    anti_windup: bool = True
    name: str = "PID"

    def __post_init__(self) -> None:
        if self.kp < 0 or self.ki < 0 or self.kd < 0:
            raise ValueError("PID gains must be non-negative")

    def desired_torque(self, phi: float, phi_dot: float, integral_phi: float = 0.0) -> float:
        """Return desired roll torque [N*m].

        Positive roll angle/rate produces negative (restoring) torque:
        ``tau_des = -(kp*phi + ki*integral_phi + kd*phi_dot)``.
        """
        return float(-(self.kp * phi + self.ki * integral_phi + self.kd * phi_dot))

    def integral_rate(self, phi: float, integral_phi: float, tau_desired: float, allocation) -> float:
        """Integrator state derivative with simple conditional anti-windup."""
        if self.ki == 0.0:
            return 0.0
        if self.anti_windup and allocation is not None and allocation.torque_limited:
            return 0.0
        return float(phi)

    def to_dict(self) -> dict[str, float | bool | str]:
        return {
            "controller": self.name,
            "kp": float(self.kp),
            "ki": float(self.ki),
            "kd": float(self.kd),
            "anti_windup": bool(self.anti_windup),
        }
