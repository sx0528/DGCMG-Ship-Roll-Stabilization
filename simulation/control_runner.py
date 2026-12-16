#!/usr/bin/env python3
"""Run basic roll controllers (PID/LQR) with constrained CMG allocation.

This runner is deliberately independent from the earlier PD runner so the
published PD baseline remains reproducible.  It writes:

    results/coupled_control/data/*.csv
    results/coupled_control/figures/*.png
    results/coupled_control/summary.csv
    results/coupled_control/summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from controllers.allocator import SingleCMGTorqueAllocator
from controllers.lqr import LQRController
from controllers.pid import PIDController
from models.coupled_system import CoupledSystemParameters, scaled_ship_parameters
from models.controlled_coupled import ControlledCoupledResult, simulate_controlled
from models.dgcmg import DualFrameCMG
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import regular_wave, wave_excitation_moment
from visualization.control_response import (
    plot_constraint_details,
    plot_energy_balance,
    plot_roll_comparison,
    plot_summary_bars,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="PID/LQR 基础减摇控制器与力矩分配联合仿真",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--t-end", type=float, default=120.0)
    parser.add_argument("--dt", type=float, default=0.02)
    parser.add_argument("--max-step", type=float, default=0.01)
    parser.add_argument("--initial-roll", type=float, default=5.0)
    parser.add_argument("--wave-height", type=float, default=2.0)
    parser.add_argument("--wave-period", type=float, default=8.0)
    parser.add_argument("--slope-reduction", type=float, default=0.75)
    parser.add_argument("--kp", type=float, default=200_000.0)
    parser.add_argument("--ki", type=float, default=10_000.0)
    parser.add_argument("--kd", type=float, default=400_000.0)
    parser.add_argument("--lqr-q-phi", type=float, default=100.0)
    parser.add_argument("--lqr-q-phi-dot", type=float, default=1.0)
    parser.add_argument("--lqr-r", type=float, default=1.0e-7)
    parser.add_argument("--output", default="results/coupled_control")
    return parser


def _metrics(result: ControlledCoupledResult) -> dict:
    tail = result.t >= 0.6 * result.t[-1]
    work = float(result.work_integral[-1])
    delta_e = float(result.energy[-1] - result.energy[0])
    scale = max(abs(result.energy[0]), float(np.max(np.abs(result.energy))), abs(work), 1.0)
    return {
        "max_abs_phi_deg": float(np.max(np.abs(np.degrees(result.phi)))),
        "tail_max_abs_phi_deg": float(np.max(np.abs(np.degrees(result.phi[tail])))),
        "rms_phi_deg": float(np.sqrt(np.mean(np.degrees(result.phi) ** 2))),
        "tail_rms_phi_deg": float(np.sqrt(np.mean(np.degrees(result.phi[tail]) ** 2))),
        "max_abs_alpha_deg": float(np.max(np.abs(np.degrees(result.alpha)))),
        "max_abs_beta_deg": float(np.max(np.abs(np.degrees(result.beta)))),
        "max_abs_alpha_dot_deg_s": float(np.max(np.abs(np.degrees(result.alpha_dot)))),
        "max_abs_beta_dot_deg_s": float(np.max(np.abs(np.degrees(result.beta_dot)))),
        "max_abs_tau_desired_Nm": float(np.max(np.abs(result.tau_desired))),
        "max_abs_tau_cmg_Nm": float(np.max(np.abs(result.torque_cmg))),
        "saturation_fraction_alpha": float(np.mean(result.saturated_alpha)),
        "saturation_fraction_beta": float(np.mean(result.saturated_beta)),
        "rate_limited_fraction": float(np.mean(result.rate_limited)),
        "angle_limited_fraction": float(np.mean(result.angle_limited)),
        "torque_limited_fraction": float(np.mean(result.torque_limited)),
        "energy_initial_J": float(result.energy[0]),
        "energy_final_J": float(result.energy[-1]),
        "energy_balance_work_J": work,
        "energy_balance_residual_J": delta_e - work,
        "energy_balance_relative_residual": abs(delta_e - work) / scale,
    }


def _write_csv(result: ControlledCoupledResult, path: Path) -> None:
    table = np.column_stack(
        [
            result.t,
            np.degrees(result.phi),
            np.degrees(result.phi_dot),
            np.degrees(result.alpha),
            np.degrees(result.beta),
            result.integral_phi,
            result.tau_desired,
            result.torque_cmg,
            np.degrees(result.alpha_dot),
            np.degrees(result.beta_dot),
            result.wave_moment,
            result.energy,
            result.power_damping,
            result.power_cmg,
            result.power_wave,
            result.work_integral,
            result.saturated_alpha.astype(int),
            result.saturated_beta.astype(int),
            result.rate_limited.astype(int),
            result.angle_limited.astype(int),
            result.torque_limited.astype(int),
        ]
    )
    header = (
        "time_s,phi_deg,phi_dot_deg_s,alpha_deg,beta_deg,integral_phi_rad_s,"
        "tau_desired_Nm,torque_cmg_Nm,alpha_dot_deg_s,beta_dot_deg_s,wave_moment_Nm,"
        "energy_J,power_damping_W,power_cmg_W,power_wave_W,work_integral_J,"
        "saturated_alpha,saturated_beta,rate_limited,angle_limited,torque_limited"
    )
    np.savetxt(path, table, delimiter=",", header=header, comments="", fmt="%.12g")


def main() -> int:
    args = build_parser().parse_args()
    output = Path(args.output)
    if not output.is_absolute():
        output = PROJECT_ROOT / output
    data_dir = output / "data"
    fig_dir = output / "figures"
    data_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)

    ship_full = ShipRollParameters()
    cmg = DualFrameCMG()
    allocator = SingleCMGTorqueAllocator(cmg=cmg)
    pid = PIDController(kp=args.kp, ki=args.ki, kd=args.kd)
    lqr_by_scale = {
        1.0: LQRController(ship=ship_full, q_phi=args.lqr_q_phi, q_phi_dot=args.lqr_q_phi_dot, r_torque=args.lqr_r),
        1.0e-3: LQRController(
            ship=scaled_ship_parameters(ship_full, 1.0e-3),
            q_phi=args.lqr_q_phi,
            q_phi_dot=args.lqr_q_phi_dot,
            r_torque=args.lqr_r,
        ),
    }

    scenarios = [
        ("regular", 1.0, 1.0e-3, "规则波 H=2 m, T=8 s"),
        ("free_decay", 1.0, 1.0e-3, "自由衰减（初始横摇 5°）"),
    ]
    results: dict[str, ControlledCoupledResult] = {}
    rows: list[dict] = []
    t_eval = np.arange(0.0, args.t_end + 0.5 * args.dt, args.dt)
    for wave_case, scale_full, scale_small, scenario_label in scenarios:
        for scale in (scale_full, scale_small):
            ship = scaled_ship_parameters(ship_full, scale)
            params = CoupledSystemParameters(ship=ship, cmg=cmg)
            if wave_case == "regular":
                comps = regular_wave(args.wave_height, args.wave_period, 0.0)
                wave = lambda t, comps=comps, ship=ship: wave_excitation_moment(t, comps, ship, args.slope_reduction, None)
                initial = (0.0, 0.0, 0.0, 0.0, 0.0)
            else:
                wave = None
                initial = (math.radians(args.initial_roll), 0.0, 0.0, 0.0, 0.0)
            for controller_name, controller, cmg_on in [
                ("off", None, False),
                ("PID", pid, True),
                ("LQR", lqr_by_scale[scale], True),
            ]:
                key = f"{wave_case}_{'full' if scale == 1.0 else 'scaled'}_{controller_name}"
                res = simulate_controlled(
                    params,
                    (0.0, args.t_end),
                    initial_state=initial,
                    wave_moment=wave,
                    controller=controller,
                    allocator=allocator if cmg_on else None,
                    cmg_enabled=cmg_on,
                    t_eval=t_eval,
                    max_step=args.max_step,
                )
                results[key] = res
                _write_csv(res, data_dir / f"{key}.csv")
                row = {
                    "case": key,
                    "scenario": wave_case,
                    "inertia_scale": scale,
                    "controller": controller_name,
                    "plot_label": f"{'规则波' if wave_case == 'regular' else '自由衰减'}-{'全尺寸' if scale == 1.0 else '缩比'}-{controller_name}",
                    **_metrics(res),
                }
                rows.append(row)
                print(
                    f"{key:30s} max={row['max_abs_phi_deg']:7.3f} deg  "
                    f"tail={row['tail_max_abs_phi_deg']:7.3f} deg  "
                    f"sat={row['torque_limited_fraction'] * 100:5.1f}%  "
                    f"Eres={row['energy_balance_relative_residual']:.2e}"
                )

    with open(output / "summary.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    metadata = {
        "model": "five-state roll-CMG model with torque allocator",
        "state": ["phi_rad", "phi_dot_rad_s", "alpha_rad", "beta_rad", "integral_phi_rad_s"],
        "torque_law": "tau_des = -(kp*phi + ki*integral_phi + kd*phi_dot); LQR: -K*[phi, phi_dot]",
        "allocation": "tau_des -> alpha_dot = tau_des/(h*cos(alpha)*cos(beta)); beta_dot = -beta/tau_beta",
        "limits": {"alpha_deg": [-60, 60], "beta_deg": [-90, 90], "rate_rad_s": 2.0},
        "pid": pid.to_dict(),
        "lqr": {f"inertia_scale_{key}": value.to_dict() for key, value in lqr_by_scale.items()},
        "wave": {"H_m": args.wave_height, "T_s": args.wave_period, "slope_reduction": args.slope_reduction},
        "time": {"t_end_s": args.t_end, "dt_s": args.dt, "max_step_s": args.max_step},
    }
    with open(output / "summary.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": metadata, "rows": rows}, f, ensure_ascii=False, indent=2)

    plot_roll_comparison(
        results["regular_full_off"],
        results["regular_full_PID"],
        results["regular_full_LQR"],
        "全尺寸船规则波：PID / LQR 与 CMG 关闭对比",
        fig_dir / "01_regular_full_roll_compare.png",
        "单台 h=750 N·m·s：两种控制器均只能提供有限横摇力矩，后段削减很小。",
    )
    plot_roll_comparison(
        results["regular_scaled_off"],
        results["regular_scaled_PID"],
        results["regular_scaled_LQR"],
        "缩比等效船规则波：PID / LQR 与 CMG 关闭对比",
        fig_dir / "02_regular_scaled_roll_compare.png",
        "控制器输出期望力矩，经速率/角度约束分配后驱动外框；内框保持回零。",
    )
    plot_constraint_details(
        results["regular_scaled_PID"],
        "缩比船规则波：PID 与力矩分配约束（α 限位 ±60°，速率限幅 2 rad/s）",
        fig_dir / "03_regular_scaled_pid_constraints.png",
    )
    plot_constraint_details(
        results["regular_scaled_LQR"],
        "缩比船规则波：LQR 与力矩分配约束（α 限位 ±60°，速率限幅 2 rad/s）",
        fig_dir / "04_regular_scaled_lqr_constraints.png",
    )
    plot_roll_comparison(
        results["free_decay_scaled_off"],
        results["free_decay_scaled_PID"],
        results["free_decay_scaled_LQR"],
        "缩比船自由衰减：PID / LQR 与 CMG 关闭对比",
        fig_dir / "05_free_decay_scaled_compare.png",
        "初始横摇 5°，无波浪；PID 含积分项，LQR 为状态反馈。",
    )
    plot_summary_bars(rows, fig_dir / "06_summary_bars.png")
    plot_energy_balance(
        results["regular_scaled_PID"],
        results["regular_scaled_LQR"],
        "缩比船规则波：机械能与能量平衡（ΔE 与 ∫P dt）",
        fig_dir / "07_regular_scaled_energy_balance.png",
    )
    print(f"written: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
