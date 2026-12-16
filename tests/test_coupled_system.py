"""船体横摇—双框架 CMG 耦合模型自检（unittest）。"""
from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controllers.gimbal_pd import GimbalPDController
from models.coupled_system import (
    CoupledSystemParameters,
    cmg_roll_torque,
    coupled_rhs,
    scaled_ship_parameters,
    simulate_coupled,
)
from models.dgcmg import DualFrameCMG
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import regular_wave, wave_excitation_moment


class CoupledSystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ship = ShipRollParameters()
        self.cmg = DualFrameCMG()
        self.params = CoupledSystemParameters(ship=self.ship, cmg=self.cmg)
        self.ctrl = GimbalPDController(cmg=self.cmg)

    def test_roll_torque_matches_dgcmg(self) -> None:
        h = self.cmg.params.flywheel.spin_angular_momentum
        for alpha, beta, ad, bd in [
            (0.0, 0.0, 1.0, 0.0),
            (0.3, 0.2, 0.7, -0.4),
            (-0.6, 0.8, -1.1, 0.9),
            (1.0, -0.5, 0.4, 0.6),
        ]:
            expected = self.cmg.torque_reduced(
                alpha, beta, ad, bd, np.zeros(3)
            )[0]
            self.assertAlmostEqual(
                cmg_roll_torque(alpha, beta, ad, bd, h),
                float(expected),
                places=12,
            )

    def test_roll_torque_signs_and_beta_coupling(self) -> None:
        h = self.cmg.params.flywheel.spin_angular_momentum
        # 零姿态：外框正角速度产生 +x 横摇力矩
        self.assertAlmostEqual(cmg_roll_torque(0.0, 0.0, 1.0, 0.0, h), h, places=12)
        # 零姿态：内框角速度不产生横摇力矩（β=0 时 α 未偏转？α=0）
        self.assertAlmostEqual(cmg_roll_torque(0.0, 0.0, 0.0, 1.0, h), 0.0, places=12)
        # α=β=30°：内框正角速度产生负的 x 力矩
        alpha = math.radians(30.0)
        beta = math.radians(30.0)
        self.assertAlmostEqual(
            cmg_roll_torque(alpha, beta, 0.0, 1.0, h),
            -h * math.sin(alpha) * math.sin(beta),
            places=12,
        )
        # 外框角速度的横摇系数随 cos(alpha)cos(beta) 衰减
        self.assertAlmostEqual(
            cmg_roll_torque(alpha, beta, 1.0, 0.0, h),
            h * math.cos(alpha) * math.cos(beta),
            places=12,
        )

    def test_zero_state_is_equilibrium_without_wave(self) -> None:
        state = np.zeros(4)
        rhs = coupled_rhs(0.0, state, self.params, None, None, False)
        np.testing.assert_allclose(rhs, np.zeros(4), atol=1e-15)

    def test_controller_alpha_des_bounds(self) -> None:
        alpha_des = self.ctrl.alpha_desired(math.radians(90.0), 0.0)
        self.assertLessEqual(alpha_des, self.ctrl.alpha_max)
        self.assertGreaterEqual(alpha_des, self.ctrl.alpha_min)

    def test_full_scale_cmg_authority_is_limited(self) -> None:
        comps = regular_wave(2.0, 8.0, 0.0)
        wave = lambda t: wave_excitation_moment(t, comps, self.ship, 0.75, None)
        t_eval = np.linspace(0.0, 120.0, 2401)
        off = simulate_coupled(
            self.params,
            (0.0, 120.0),
            initial_state=(0.0, 0.0, 0.0, 0.0),
            wave_moment=wave,
            controller=None,
            cmg_enabled=False,
            t_eval=t_eval,
        )
        on = simulate_coupled(
            self.params,
            (0.0, 120.0),
            initial_state=(0.0, 0.0, 0.0, 0.0),
            wave_moment=wave,
            controller=self.ctrl,
            cmg_enabled=True,
            t_eval=t_eval,
        )
        mask = t_eval >= 72.0
        off_tail = np.max(np.abs(np.degrees(off.phi[mask])))
        on_tail = np.max(np.abs(np.degrees(on.phi[mask])))
        # 单台 h=750 N·m·s 对 1200 t 船只有约 0.1% 的后段削减
        self.assertLess((off_tail - on_tail) / off_tail, 0.01)
        self.assertGreater((off_tail - on_tail) / off_tail, 0.0)

    def test_scaled_case_controller_reduces_roll_and_respects_limits(self) -> None:
        ship = scaled_ship_parameters(self.ship, 1e-3)
        params = CoupledSystemParameters(ship=ship, cmg=self.cmg)
        comps = regular_wave(2.0, 8.0, 0.0)
        wave = lambda t: wave_excitation_moment(t, comps, ship, 0.75, None)
        t_eval = np.linspace(0.0, 120.0, 2401)
        off = simulate_coupled(
            params,
            (0.0, 120.0),
            initial_state=(0.0, 0.0, 0.0, 0.0),
            wave_moment=wave,
            controller=None,
            cmg_enabled=False,
            t_eval=t_eval,
        )
        on = simulate_coupled(
            params,
            (0.0, 120.0),
            initial_state=(0.0, 0.0, 0.0, 0.0),
            wave_moment=wave,
            controller=self.ctrl,
            cmg_enabled=True,
            t_eval=t_eval,
        )
        mask = t_eval >= 72.0
        off_tail = np.max(np.abs(np.degrees(off.phi[mask])))
        on_tail = np.max(np.abs(np.degrees(on.phi[mask])))
        self.assertLess(on_tail, 0.5 * off_tail)
        self.assertLessEqual(np.max(np.abs(np.degrees(on.alpha))), 60.0 + 1e-6)
        self.assertLessEqual(np.max(np.abs(on.alpha_dot)), self.ctrl.alpha_rate_limit + 1e-6)
        self.assertLessEqual(np.max(np.abs(on.beta_dot)), self.ctrl.beta_rate_limit + 1e-6)

    def test_energy_balance_free_decay_without_cmg(self) -> None:
        result = simulate_coupled(
            self.params,
            (0.0, 60.0),
            initial_state=(math.radians(5.0), 0.0, 0.0, 0.0),
            wave_moment=None,
            controller=None,
            cmg_enabled=False,
            t_eval=np.linspace(0.0, 60.0, 1201),
        )
        delta_e = result.energy[-1] - result.energy[0]
        work = float(np.trapezoid(result.power_damping, result.t))
        self.assertLess(abs(delta_e - work) / abs(result.energy[0]), 1e-6)
        self.assertLess(result.energy[-1], result.energy[0])

    def test_energy_balance_free_decay_with_pd(self) -> None:
        ship = scaled_ship_parameters(self.ship, 1e-3)
        params = CoupledSystemParameters(ship=ship, cmg=self.cmg)
        result = simulate_coupled(
            params,
            (0.0, 60.0),
            initial_state=(math.radians(5.0), 0.0, 0.0, 0.0),
            wave_moment=None,
            controller=self.ctrl,
            cmg_enabled=True,
            t_eval=np.linspace(0.0, 60.0, 1201),
        )
        delta_e = result.energy[-1] - result.energy[0]
        work = float(
            np.trapezoid(result.power_damping + result.power_cmg, result.t)
        )
        self.assertLess(abs(delta_e - work) / abs(result.energy[0]), 2e-3)
        self.assertLess(result.energy[-1], result.energy[0])

    def test_energy_balance_regular_wave(self) -> None:
        ship = scaled_ship_parameters(self.ship, 1e-3)
        params = CoupledSystemParameters(ship=ship, cmg=self.cmg)
        comps = regular_wave(2.0, 8.0, 0.0)
        wave = lambda t: wave_excitation_moment(t, comps, ship, 0.75, None)
        result = simulate_coupled(
            params,
            (0.0, 40.0),
            initial_state=(0.0, 0.0, 0.0, 0.0),
            wave_moment=wave,
            controller=self.ctrl,
            cmg_enabled=True,
            t_eval=np.linspace(0.0, 40.0, 801),
        )
        delta_e = result.energy[-1] - result.energy[0]
        work = float(
            np.trapezoid(
                result.power_damping + result.power_cmg + result.power_wave,
                result.t,
            )
        )
        scale = max(abs(result.energy[0]), np.max(result.energy), 1.0)
        self.assertLess(abs(delta_e - work) / scale, 1e-3)


if __name__ == "__main__":
    unittest.main()
