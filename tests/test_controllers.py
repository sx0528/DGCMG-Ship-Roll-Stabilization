"""Tests for PID, LQR, torque allocation and constrained control."""
from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controllers.allocator import AllocationResult, SingleCMGTorqueAllocator
from controllers.lqr import LQRController
from controllers.pid import PIDController
from models.coupled_system import (
    CoupledSystemParameters,
    scaled_ship_parameters,
)
from models.controlled_coupled import simulate_controlled
from models.dgcmg import DualFrameCMG
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import regular_wave, wave_excitation_moment


def _metric_energy_residual(result) -> float:
    delta_e = result.energy[-1] - result.energy[0]
    work = float(result.work_integral[-1])
    scale = max(
        abs(result.energy[0]),
        float(np.max(np.abs(result.energy))),
        abs(work),
        1.0,
    )
    return abs(delta_e - work) / scale


class TorqueAllocatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cmg = DualFrameCMG()
        self.alloc = SingleCMGTorqueAllocator(cmg=self.cmg)
        self.h = self.cmg.params.flywheel.spin_angular_momentum

    def test_zero_torque_and_zero_rates(self) -> None:
        res = self.alloc.allocate(0.0, 0.0, 0.0)
        self.assertAlmostEqual(res.torque, 0.0, places=12)
        self.assertAlmostEqual(res.alpha_dot, 0.0, places=12)
        self.assertAlmostEqual(res.beta_dot, 0.0, places=12)
        self.assertFalse(res.torque_limited)

    def test_allocated_torque_reconstructs_formula(self) -> None:
        alpha, beta = 0.3, 0.0
        tau = 200.0
        res = self.alloc.allocate(tau, alpha, beta)
        expected = self.h * (
            math.cos(alpha) * math.cos(beta) * res.alpha_dot
            - math.sin(alpha) * math.sin(beta) * res.beta_dot
        )
        self.assertAlmostEqual(res.torque, expected, places=12)
        self.assertAlmostEqual(res.torque, tau, places=8)
        self.assertFalse(res.torque_limited)

    def test_rate_limit_clips_torque(self) -> None:
        res = self.alloc.allocate(5000.0, 0.0, 0.0)
        self.assertAlmostEqual(res.alpha_dot, 2.0, places=12)
        self.assertTrue(res.rate_limited)
        self.assertTrue(res.torque_limited)
        self.assertLessEqual(abs(res.torque), self.h * 2.0 + 1e-9)

    def test_outer_gimbal_travel_guard(self) -> None:
        at_max = self.cmg.params.alpha_max_rad
        outward = self.alloc.allocate(100.0, at_max, 0.0)
        self.assertTrue(outward.angle_limited)
        self.assertAlmostEqual(outward.alpha_dot, 0.0, places=12)
        self.assertAlmostEqual(outward.torque, 0.0, places=12)
        inward = self.alloc.allocate(-100.0, at_max, 0.0)
        self.assertFalse(inward.angle_limited)
        self.assertLess(inward.alpha_dot, 0.0)

    def test_inner_gimbal_hold_rate_is_limited(self) -> None:
        res = self.alloc.allocate(0.0, 0.0, 0.5)
        self.assertAlmostEqual(res.beta_dot, -2.0, places=12)
        self.assertTrue(res.saturated_beta)
        self.assertAlmostEqual(res.torque, 0.0, places=12)


class PIDAndLQRTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ship = ShipRollParameters()
        self.cmg = DualFrameCMG()
        self.alloc = SingleCMGTorqueAllocator(cmg=self.cmg)

    def test_pid_sign_and_integral_action(self) -> None:
        pid = PIDController(kp=100.0, ki=10.0, kd=20.0)
        self.assertAlmostEqual(pid.desired_torque(0.1, 0.2, 0.3), -(10.0 + 3.0 + 4.0))
        self.assertAlmostEqual(pid.integral_rate(0.1, 0.3, 0.0, None), 0.1)

    def test_pid_anti_windup_freezes_on_saturation(self) -> None:
        pid = PIDController(kp=1.0, ki=1.0, kd=0.0)
        alloc = self.alloc.allocate(5000.0, 0.0, 0.0)
        self.assertTrue(alloc.torque_limited)
        self.assertEqual(pid.integral_rate(0.1, 0.0, 5000.0, alloc), 0.0)
        free = AllocationResult(
            tau_desired=0.0,
            torque=0.0,
            alpha_dot=0.0,
            beta_dot=0.0,
            saturated_alpha=False,
            saturated_beta=False,
            rate_limited=False,
            angle_limited=False,
            torque_limited=False,
            singular=False,
        )
        self.assertAlmostEqual(pid.integral_rate(0.1, 0.0, 0.0, free), 0.1)

    def test_lqr_stabilizes_linear_roll_plant(self) -> None:
        for scale in (1.0, 1e-3):
            ship = scaled_ship_parameters(self.ship, scale)
            lqr = LQRController(ship=ship)
            self.assertGreater(lqr.kp, 0.0)
            self.assertGreater(lqr.kd, 0.0)
            self.assertTrue(all(np.real(v) < 0.0 for v in lqr.closed_loop_eigenvalues))
            self.assertLess(lqr.desired_torque(0.1, 0.05), 0.0)

    def test_pid_scaled_roll_is_reduced_and_constraints_hold(self) -> None:
        ship = scaled_ship_parameters(self.ship, 1e-3)
        params = CoupledSystemParameters(ship=ship, cmg=self.cmg)
        comps = regular_wave(2.0, 8.0, 0.0)
        wave = lambda t: wave_excitation_moment(t, comps, ship, 0.75, None)
        t_eval = np.linspace(0.0, 60.0, 1201)
        off = simulate_controlled(
            params,
            (0.0, 60.0),
            wave_moment=wave,
            controller=None,
            cmg_enabled=False,
            t_eval=t_eval,
        )
        on = simulate_controlled(
            params,
            (0.0, 60.0),
            wave_moment=wave,
            controller=PIDController(),
            allocator=self.alloc,
            t_eval=t_eval,
        )
        self.assertLess(np.max(np.abs(on.phi)), 0.5 * np.max(np.abs(off.phi)))
        self.assertLessEqual(np.max(np.abs(on.alpha)), self.cmg.params.alpha_max_rad + 1e-5)
        self.assertLessEqual(np.max(np.abs(on.alpha_dot)), 2.0 + 1e-6)
        self.assertLessEqual(np.max(np.abs(on.beta_dot)), 2.0 + 1e-6)
        self.assertLess(_metric_energy_residual(on), 1e-2)

    def test_lqr_scaled_roll_is_reduced(self) -> None:
        ship = scaled_ship_parameters(self.ship, 1e-3)
        params = CoupledSystemParameters(ship=ship, cmg=self.cmg)
        comps = regular_wave(2.0, 8.0, 0.0)
        wave = lambda t: wave_excitation_moment(t, comps, ship, 0.75, None)
        t_eval = np.linspace(0.0, 60.0, 1201)
        off = simulate_controlled(
            params,
            (0.0, 60.0),
            wave_moment=wave,
            controller=None,
            cmg_enabled=False,
            t_eval=t_eval,
        )
        on = simulate_controlled(
            params,
            (0.0, 60.0),
            wave_moment=wave,
            controller=LQRController(ship=ship),
            allocator=self.alloc,
            t_eval=t_eval,
        )
        self.assertLess(np.max(np.abs(on.phi)), 0.8 * np.max(np.abs(off.phi)))
        self.assertLess(_metric_energy_residual(on), 1e-2)

    def test_full_scale_pid_authority_is_limited_but_constraints_hold(self) -> None:
        params = CoupledSystemParameters(ship=self.ship, cmg=self.cmg)
        comps = regular_wave(2.0, 8.0, 0.0)
        wave = lambda t: wave_excitation_moment(t, comps, self.ship, 0.75, None)
        t_eval = np.linspace(0.0, 60.0, 1201)
        on = simulate_controlled(
            params,
            (0.0, 60.0),
            wave_moment=wave,
            controller=PIDController(),
            allocator=self.alloc,
            t_eval=t_eval,
        )
        self.assertLessEqual(np.max(np.abs(on.alpha)), self.cmg.params.alpha_max_rad + 1e-5)
        self.assertLessEqual(np.max(np.abs(on.alpha_dot)), 2.0 + 1e-6)
        self.assertGreater(float(np.mean(on.torque_limited)), 0.5)


if __name__ == "__main__":
    unittest.main()
