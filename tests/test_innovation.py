"""Innovation study: singularity metrics, allocator and MPC checks."""
from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controllers.allocator import SingleCMGTorqueAllocator
from controllers.pid import PIDController
from models.coupled_system import scaled_ship_parameters
from simulation.innovation import (
    FiniteHorizonMPC,
    SingularityAwareAllocator,
    roll_authority,
    roll_row,
    torque_map_singular_values,
)
from simulation.parameters import ShipRollParameters
from scripts.innovation_study import make_cmg


class SingularityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cmg = make_cmg(750.0)

    def test_roll_authority_zero_only_at_alpha_zero_and_beta_90(self) -> None:
        self.assertAlmostEqual(roll_authority(0.0, math.pi / 2, 750.0), 0.0, places=12)
        self.assertAlmostEqual(roll_authority(0.0, -math.pi / 2, 750.0), 0.0, places=12)
        # alpha != 0 keeps the inner channel alive even at beta = 90 deg.
        self.assertAlmostEqual(
            roll_authority(0.3, math.pi / 2, 750.0),
            750.0 * abs(math.sin(0.3)),
            places=9,
        )

    def test_roll_row_matches_cmg_torque_map(self) -> None:
        alpha, beta = 0.4, -0.7
        row = roll_row(alpha, beta, 750.0)
        self.assertTrue(np.allclose(row, self.cmg.torque_map(alpha, beta)[0], atol=1e-12))
        sv = torque_map_singular_values(self.cmg, alpha, beta)
        self.assertEqual(sv.shape, (2,))
        self.assertGreaterEqual(sv[0] + 1e-12, sv[1])

    def test_aware_allocator_keeps_authority_near_beta_limit(self) -> None:
        beta = math.radians(89.5)
        alloc = SingularityAwareAllocator(cmg=self.cmg)
        res = alloc.allocate(0.5, 0.0, beta)
        self.assertLess(res.beta_dot, 0.0)
        self.assertTrue(res.saturated_alpha)
        self.assertLessEqual(abs(res.alpha_dot), 2.0 + 1e-12)
        self.assertLessEqual(abs(res.beta_dot), 2.0 + 1e-12)

    def test_fixed_inner_allocator_has_no_roll_authority_at_90_deg(self) -> None:
        alloc = SingleCMGTorqueAllocator(cmg=self.cmg, tau_beta=1.0e9)
        res = alloc.allocate(0.5, 0.0, math.radians(90.0))
        self.assertAlmostEqual(res.torque, 0.0, places=9)


class MPCTests(unittest.TestCase):
    def test_mpc_returns_saturating_finite_torque(self) -> None:
        ship = scaled_ship_parameters(ShipRollParameters(), 1e-3)
        mpc = FiniteHorizonMPC(ship=ship)
        tau = mpc.desired_torque(0.05, 0.0, 0.0)
        self.assertTrue(np.isfinite(tau))
        self.assertLess(tau, 0.0)
        self.assertTrue(mpc.K.shape == (1, 2))


if __name__ == "__main__":
    unittest.main()
