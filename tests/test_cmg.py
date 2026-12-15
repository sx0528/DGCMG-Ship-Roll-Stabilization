"""双框架 CMG 运动学、角动量与力矩映射自检（unittest）。"""
from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.dgcmg import CMGParameters, DualFrameCMG
from models.flywheel import FlywheelParameters
from models.gimbal import EY, EX, EZ, gimbal_kinematics, rot_x, rot_z


class CMGTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cmg = DualFrameCMG()

    def test_flywheel_scheme_a_and_cad_mismatch(self) -> None:
        fw = self.cmg.params.flywheel
        self.assertAlmostEqual(fw.inertia_spin_kg_m2, 0.5 * 22.8 * 0.15**2, places=12)
        self.assertAlmostEqual(fw.angular_momentum, 750.0, places=10)
        self.assertAlmostEqual(fw.inertia_spin_kg_m2 * fw.omega_spin_rad_s, 750.0, places=8)
        self.assertAlmostEqual(fw.speed_rpm, 27921.9198, places=2)
        # CAD 标注 3000 r/min 即使把 22.8 kg 全部按实心圆盘计算也只有约 80.6
        self.assertAlmostEqual(fw.cad_reference_angular_momentum, 80.5819, places=3)
        rim_only = fw.mass_kg * fw.radius_m**2
        self.assertLess(rim_only * (3000.0 * 2.0 * math.pi / 60.0), 200.0)
        self.assertGreater(fw.speed_rpm, 27000.0)

    def test_rotation_matrices_and_axes(self) -> None:
        for alpha, beta in [(0.0, 0.0), (0.3, 0.2), (-0.7, 0.9), (1.2, -0.4)]:
            r_bo, r_oi, r_bi = self.cmg.rotation_matrices(alpha, beta)
            np.testing.assert_allclose(r_bo, rot_z(alpha), atol=1e-12)
            np.testing.assert_allclose(r_oi, rot_x(beta), atol=1e-12)
            np.testing.assert_allclose(r_bi, r_bo @ r_oi, atol=1e-12)
            np.testing.assert_allclose(r_bi.T @ r_bi, np.eye(3), atol=1e-12)
            self.assertAlmostEqual(float(np.linalg.det(r_bi)), 1.0, places=12)
            np.testing.assert_allclose(self.cmg.flywheel_axis(alpha, beta), r_bi @ EY, atol=1e-12)
            np.testing.assert_allclose(self.cmg.outer_axis_x(alpha), r_bo @ EX, atol=1e-12)

    def test_gimbal_kinematics_relative_rates(self) -> None:
        alpha, beta = 0.25, -0.35
        alpha_dot, beta_dot = 0.8, -0.6
        omega_b = np.array([0.1, -0.2, 0.05])
        kin = gimbal_kinematics(alpha, beta, alpha_dot, beta_dot, omega_b)
        np.testing.assert_allclose(kin["omega_o"], omega_b + alpha_dot * EZ, atol=1e-12)
        np.testing.assert_allclose(
            kin["omega_i"], kin["omega_o"] + beta_dot * kin["x_o"], atol=1e-12
        )
        np.testing.assert_allclose(
            kin["omega_i"] - omega_b,
            alpha_dot * EZ + beta_dot * kin["x_o"],
            atol=1e-12,
        )

    def test_torque_map_columns_and_zero_pose(self) -> None:
        for alpha, beta in [(0.0, 0.0), (0.4, 0.3), (-0.6, -0.7), (0.2, 1.1)]:
            A = self.cmg.torque_map(alpha, beta)
            tau_alpha = self.cmg.torque_reduced(
                alpha, beta, 1.0, 0.0, np.zeros(3)
            )
            tau_beta = self.cmg.torque_reduced(
                alpha, beta, 0.0, 1.0, np.zeros(3)
            )
            np.testing.assert_allclose(A[:, 0], tau_alpha, atol=1e-10)
            np.testing.assert_allclose(A[:, 1], tau_beta, atol=1e-10)

        A00 = self.cmg.torque_map(0.0, 0.0)
        expected = 750.0 * np.array([[1.0, 0.0], [0.0, 0.0], [0.0, -1.0]])
        np.testing.assert_allclose(A00, expected, atol=1e-10)

    def test_singular_values_and_rank(self) -> None:
        h = self.cmg.params.flywheel.angular_momentum
        for beta in [0.0, 30.0, 45.0, 60.0, 90.0]:
            b = math.radians(beta)
            sv = self.cmg.singular_values(0.35, b)
            expected = sorted([h, h * abs(math.cos(b))], reverse=True)
            np.testing.assert_allclose(sv, expected, rtol=1e-10, atol=1e-8)
            self.assertEqual(self.cmg.rank(0.35, b), 1 if beta == 90.0 else 2)
        self.assertAlmostEqual(self.cmg.roll_authority(0.0, 0.0), 750.0, places=10)
        self.assertAlmostEqual(self.cmg.roll_authority(0.0, math.radians(90.0)), 0.0, places=8)

    def test_roll_authority_normalized(self) -> None:
        for alpha, beta in [(0.0, 0.0), (0.4, 0.3), (-0.5, 1.0), (1.0, 0.0)]:
            expected = abs(math.cos(alpha) * math.cos(beta))
            self.assertAlmostEqual(
                self.cmg.normalized_roll_authority(alpha, beta), expected, places=12
            )

    def test_limits(self) -> None:
        ok = self.cmg.limit_check(math.radians(60.0), math.radians(90.0))
        self.assertTrue(ok["within_mechanical_limits"])
        self.assertFalse(ok["within_soft_limits"])
        self.assertAlmostEqual(ok["beta_to_hard_limit_deg"], 0.0, places=9)
        self.assertEqual(ok["rank"], 1)
        self.assertAlmostEqual(ok["roll_authority_norm"], 0.0, places=8)

        bad_alpha = self.cmg.limit_check(math.radians(-61.0), 0.0)
        self.assertFalse(bad_alpha["within_alpha_limits"])
        self.assertFalse(bad_alpha["within_mechanical_limits"])

        soft_ok = self.cmg.limit_check(0.0, math.radians(85.0))
        self.assertTrue(soft_ok["within_soft_limits"])
        soft_bad = self.cmg.limit_check(0.0, math.radians(86.0))
        self.assertFalse(soft_bad["within_soft_limits"])

    def test_angular_momentum_at_zero_rates(self) -> None:
        H_reduced = self.cmg.angular_momentum(
            0.0, 0.0, include_frames=False
        )
        H_full = self.cmg.angular_momentum(
            0.0, 0.0, include_frames=True
        )
        expected = np.array([0.0, 750.0, 0.0])
        np.testing.assert_allclose(H_reduced, expected, atol=1e-10)
        np.testing.assert_allclose(H_full, expected, atol=1e-10)

    def test_full_reaction_torque_matches_finite_difference(self) -> None:
        c = self.cmg
        alpha0, beta0 = 0.35, 0.40
        alpha_dot0, beta_dot0 = 0.80, -0.60
        alpha_ddot, beta_ddot = 0.30, -0.20
        omega_b0 = np.array([0.10, 0.05, -0.07])
        omega_b_dot = np.array([0.02, -0.01, 0.015])
        omega0 = c.params.flywheel.omega_spin_rad_s
        omega_dot = 50.0

        def hamiltonian_and_state(t: float):
            a = alpha0 + alpha_dot0 * t + 0.5 * alpha_ddot * t * t
            b = beta0 + beta_dot0 * t + 0.5 * beta_ddot * t * t
            ad = alpha_dot0 + alpha_ddot * t
            bd = beta_dot0 + beta_ddot * t
            wb = omega_b0 + omega_b_dot * t
            om = omega0 + omega_dot * t
            H = c.angular_momentum(
                a, b, ad, bd, wb, include_frames=True, omega_spin=om
            )
            return H, (a, b, ad, bd, wb, om)

        eps = 1e-6
        H_plus, _ = hamiltonian_and_state(eps)
        H_minus, _ = hamiltonian_and_state(-eps)
        H0, _ = hamiltonian_and_state(0.0)
        dH_numeric = (H_plus - H_minus) / (2.0 * eps)
        tau_numeric = -(dH_numeric + np.cross(omega_b0, H0))
        tau_analytic = c.reaction_torque(
            alpha0,
            beta0,
            alpha_dot0,
            beta_dot0,
            omega_b0,
            alpha_ddot=alpha_ddot,
            beta_ddot=beta_ddot,
            omega_b_dot=omega_b_dot,
            omega_spin=omega0,
            omega_spin_dot=omega_dot,
            include_frames=True,
        )
        np.testing.assert_allclose(tau_analytic, tau_numeric, rtol=1e-5, atol=1e-4)

    def test_reduced_reaction_torque_matches_finite_difference(self) -> None:
        c = self.cmg
        alpha0, beta0 = 0.35, 0.40
        alpha_dot0, beta_dot0 = 0.80, -0.60
        omega_b0 = np.array([0.10, 0.05, -0.07])
        omega_b_dot = np.array([0.02, -0.01, 0.015])

        def h_and_rate(t: float):
            a = alpha0 + alpha_dot0 * t
            b = beta0 + beta_dot0 * t
            wb = omega_b0 + omega_b_dot * t
            H = c.angular_momentum(
                a, b, alpha_dot0, beta_dot0, wb, include_frames=False
            )
            return H, wb

        eps = 1e-6
        H_plus, _ = h_and_rate(eps)
        H_minus, _ = h_and_rate(-eps)
        H0, _ = h_and_rate(0.0)
        dH_numeric = (H_plus - H_minus) / (2.0 * eps)
        tau_numeric = -(dH_numeric + np.cross(omega_b0, H0))
        tau_analytic = c.torque_reduced(
            alpha0, beta0, alpha_dot0, beta_dot0, omega_b0
        )
        np.testing.assert_allclose(tau_analytic, tau_numeric, rtol=1e-6, atol=1e-6)
        tau_from_reaction = c.reaction_torque(
            alpha0,
            beta0,
            alpha_dot0,
            beta_dot0,
            omega_b0,
            include_frames=False,
        )
        np.testing.assert_allclose(tau_from_reaction, tau_analytic, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
