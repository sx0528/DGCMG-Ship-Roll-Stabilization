"""船舶横摇仿真基础自检（unittest，无第三方测试框架依赖）。"""
from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.ship_roll import simulate_roll
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import (
    irregular_wave,
    regular_wave,
    wave_components_metrics,
    wave_excitation_moment,
)


class ShipRollTests(unittest.TestCase):
    def setUp(self) -> None:
        self.params = ShipRollParameters()

    def test_natural_period(self) -> None:
        expected = 2.0 * math.pi * math.sqrt(
            self.params.effective_inertia / self.params.restoring_coefficient
        )
        self.assertAlmostEqual(self.params.natural_period, expected, places=10)
        self.assertAlmostEqual(self.params.natural_period, 11.6469, places=3)

    def test_free_decay_amplitude_decreases(self) -> None:
        t_eval = np.linspace(0.0, 60.0, 1201)
        sol = simulate_roll(
            self.params,
            (0.0, 60.0),
            initial_state=(math.radians(5.0), 0.0),
            t_eval=t_eval,
            max_step=0.02,
        )
        phi = np.degrees(sol.y[0])
        self.assertAlmostEqual(phi[0], 5.0, places=6)
        early_peak = float(np.max(np.abs(phi[t_eval <= 15.0])))
        late_peak = float(np.max(np.abs(phi[t_eval >= 55.0])))
        self.assertGreater(early_peak, late_peak)

    def test_regular_wave_steady_amplitude(self) -> None:
        wave = regular_wave(height=2.0, period=8.0, phase=0.0)
        moment = lambda t: wave_excitation_moment(  # noqa: E731
            t, wave, self.params, slope_reduction=0.75
        )
        t_end = 180.0
        t_eval = np.linspace(0.0, t_end, 3601)
        sol = simulate_roll(
            self.params,
            (0.0, t_end),
            wave_moment=moment,
            t_eval=t_eval,
            max_step=0.02,
        )
        phi = np.degrees(sol.y[0])
        simulated = float(np.max(np.abs(phi[t_eval >= 140.0])))
        # 线性系统稳态幅值：M_amp / sqrt((C - I*w^2)^2 + (B*w)^2)
        omega = 2.0 * math.pi / 8.0
        k = omega ** 2 / 9.81
        m_amp = self.params.restoring_coefficient * 0.75 * k * 1.0
        denom = math.sqrt(
            (self.params.restoring_coefficient
             - self.params.effective_inertia * omega ** 2) ** 2
            + (self.params.damping_coefficient * omega) ** 2
        )
        analytic = math.degrees(m_amp / denom)
        self.assertAlmostEqual(simulated, analytic, delta=0.2)

    def test_jonswap_significant_wave_height(self) -> None:
        wave = irregular_wave(
            significant_wave_height=2.0,
            peak_period=8.0,
            n_components=100,
            seed=42,
        )
        metrics = wave_components_metrics(wave)
        self.assertAlmostEqual(metrics["significant_wave_height_m"], 2.0, places=2)


if __name__ == "__main__":
    unittest.main()
