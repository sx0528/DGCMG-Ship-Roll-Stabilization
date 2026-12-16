#!/usr/bin/env python3
"""船体横摇—双框架 CMG 联合仿真入口。

运行全部 8 个基准算例（自由衰减/规则波 × 全尺寸/缩比 × CMG 关/PD 开）：
    python simulation/coupled_runner.py
只跑规则波：
    python simulation/coupled_runner.py --case regular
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

from controllers.gimbal_pd import GimbalPDController
from models.coupled_system import (
    CoupledSimulationResult,
    CoupledSystemParameters,
    scaled_ship_parameters,
    simulate_coupled,
)
from models.dgcmg import DualFrameCMG
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import regular_wave, wave_excitation_moment
from visualization.coupled_response import (
    plot_case_comparison,
    plot_energy_balance,
    plot_scaled_control_states,
    plot_summary_bars,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="船体横摇—双框架 CMG 联合仿真（四状态耦合模型）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--case",
        choices=("all", "free-decay", "regular"),
        default="all",
        help="运行全部、仅自由衰减或仅规则波算例",
    )
    parser.add_argument(
        "--output",
        default="results/coupled_ship_cmg",
        help="输出目录（相对项目根目录）",
    )
    parser.add_argument("--t-end", type=float, default=120.0, help="仿真终止时间 [s]")
    parser.add_argument("--dt", type=float, default=0.05, help="输出时间步长 [s]")
    parser.add_argument("--max-step", type=float, default=0.02, help="求解器最大步长 [s]")
    parser.add_argument("--initial-roll", type=float, default=5.0, help="自由衰减初始横摇 [deg]")
    parser.add_argument("--wave-height", type=float, default=2.0, help="规则波波高 H [m]")
    parser.add_argument("--wave-period", type=float, default=8.0, help="规则波周期 T [s]")
    parser.add_argument("--wave-phase", type=float, default=0.0, help="规则波初相位 [rad]")
    parser.add_argument("--slope-reduction", type=float, default=0.75, help="有效波倾角折减系数 r")
    parser.add_argument("--kp", type=float, default=200_000.0, help="横摇 PD 角刚度 [N·m/rad]")
    parser.add_argument("--kd", type=float, default=400_000.0, help="横摇 PD 角阻尼 [N·m·s/rad]")
    parser.add_argument("--tau-alpha", type=float, default=0.1, help="外框位置伺服时间常数 [s]")
    parser.add_argument("--tau-beta", type=float, default=0.1, help="内框回零时间常数 [s]")
    parser.add_argument("--rate-limit", type=float, default=2.0, help="框架角速度限幅 [rad/s]")
    parser.add_argument("--no-plots", action="store_true", help="只导出 CSV/JSON，不画图")
    return parser


def _result_metrics(
    result: CoupledSimulationResult,
    label: str,
    wave_case: str,
    scale: float,
    cmg_on: bool,
    ship: ShipRollParameters,
    params: CoupledSystemParameters,
) -> dict:
    phi = np.degrees(result.phi)
    alpha = np.degrees(result.alpha)
    tail = result.t >= 0.6 * result.t[-1]
    energy_delta = float(result.energy[-1] - result.energy[0])
    work = float(
        np.trapezoid(
            result.power_damping + result.power_cmg + result.power_wave,
            result.t,
        )
    )
    return {
        "case": label,
        "label": {
            "free_decay_full_cmg_off": "自由衰减-全尺寸-CMG关闭",
            "free_decay_full_cmg_pd": "自由衰减-全尺寸-PD控制",
            "free_decay_scaled_cmg_off": "自由衰减-缩比-CMG关闭",
            "free_decay_scaled_cmg_pd": "自由衰减-缩比-PD控制",
            "regular_full_cmg_off": "规则波-全尺寸-CMG关闭",
            "regular_full_cmg_pd": "规则波-全尺寸-PD控制",
            "regular_scaled_cmg_off": "规则波-缩比-CMG关闭",
            "regular_scaled_cmg_pd": "规则波-缩比-PD控制",
        }[label],
        "wave_case": wave_case,
        "inertia_scale": scale,
        "cmg_enabled": cmg_on,
        "mass_kg": ship.mass,
        "natural_period_s": ship.natural_period,
        "max_abs_phi_deg": float(np.max(np.abs(phi))),
        "tail_max_abs_phi_deg": float(np.max(np.abs(phi[tail]))),
        "rms_phi_deg": float(np.sqrt(np.mean(phi**2))),
        "tail_rms_phi_deg": float(np.sqrt(np.mean(phi[tail] ** 2))),
        "max_abs_alpha_deg": float(np.max(np.abs(alpha))),
        "max_abs_alpha_dot_deg_s": float(np.degrees(np.max(np.abs(result.alpha_dot)))),
        "max_abs_torque_cmg_Nm": float(np.max(np.abs(result.torque_cmg))),
        "max_abs_wave_moment_Nm": float(np.max(np.abs(result.wave_moment))),
        "saturation_fraction_alpha": float(np.mean(result.saturated_alpha)),
        "saturation_fraction_beta": float(np.mean(result.saturated_beta)),
        "energy_initial_J": float(result.energy[0]),
        "energy_final_J": float(result.energy[-1]),
        "energy_delta_J": energy_delta,
        "energy_balance_work_J": work,
        "energy_balance_residual_J": float(energy_delta - work),
        "energy_balance_relative_residual": float(
            abs(energy_delta - work)
            / max(
                float(np.max(np.abs(result.energy))),
                abs(work),
                abs(result.energy[0]),
                1.0,
            )
        ),
        "max_abs_alpha_des_deg": float(np.degrees(np.max(np.abs(result.alpha_des)))),
        "ship_effective_inertia_kg_m2": float(ship.effective_inertia),
        "ship_restoring_N_m_per_rad": float(ship.restoring_coefficient),
        "cmg_h_N_m_s": float(params.cmg.params.flywheel.spin_angular_momentum),
    }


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
    controller = GimbalPDController(
        cmg=cmg,
        kp=args.kp,
        kd=args.kd,
        tau_alpha=args.tau_alpha,
        tau_beta=args.tau_beta,
        alpha_rate_limit=args.rate_limit,
        beta_rate_limit=args.rate_limit,
    )

    cases: list[tuple[str, str, float, bool]] = []
    if args.case in ("all", "free-decay"):
        cases.extend(
            [
                ("free_decay_full_cmg_off", "free_decay", 1.0, False),
                ("free_decay_full_cmg_pd", "free_decay", 1.0, True),
                ("free_decay_scaled_cmg_off", "free_decay", 1e-3, False),
                ("free_decay_scaled_cmg_pd", "free_decay", 1e-3, True),
            ]
        )
    if args.case in ("all", "regular"):
        cases.extend(
            [
                ("regular_full_cmg_off", "regular", 1.0, False),
                ("regular_full_cmg_pd", "regular", 1.0, True),
                ("regular_scaled_cmg_off", "regular", 1e-3, False),
                ("regular_scaled_cmg_pd", "regular", 1e-3, True),
            ]
        )

    results: dict[str, CoupledSimulationResult] = {}
    summary_rows: list[dict] = []
    ships: dict[str, ShipRollParameters] = {}
    for name, wave_case, scale, cmg_on in cases:
        ship = scaled_ship_parameters(ship_full, scale)
        ships[name] = ship
        params = CoupledSystemParameters(ship=ship, cmg=cmg)
        if wave_case == "free_decay":
            t0 = math.radians(args.initial_roll)
            initial_state = (t0, 0.0, 0.0, 0.0)
            wave_fn = None
        else:
            components = regular_wave(args.wave_height, args.wave_period, args.wave_phase)
            wave_fn = lambda t, comps=components, sp=ship: wave_excitation_moment(
                t, comps, sp, args.slope_reduction, None
            )
            initial_state = (0.0, 0.0, 0.0, 0.0)
        n_steps = int(round(args.t_end / args.dt))
        t_eval = np.linspace(0.0, args.t_end, n_steps + 1)
        result = simulate_coupled(
            params,
            (0.0, args.t_end),
            initial_state=initial_state,
            wave_moment=wave_fn,
            controller=controller if cmg_on else None,
            cmg_enabled=cmg_on,
            t_eval=t_eval,
            max_step=args.max_step,
        )
        results[name] = result
        row = _result_metrics(result, name, wave_case, scale, cmg_on, ship, params)
        summary_rows.append(row)

        csv_path = data_dir / f"{name}.csv"
        table = np.column_stack(
            [
                result.t,
                np.degrees(result.phi),
                np.degrees(result.phi_dot),
                np.degrees(result.alpha),
                np.degrees(result.beta),
                np.degrees(result.alpha_des),
                np.degrees(result.alpha_dot),
                np.degrees(result.beta_dot),
                result.torque_cmg,
                result.wave_moment,
                result.energy,
                result.power_damping,
                result.power_cmg,
                result.power_wave,
                result.saturated_alpha.astype(int),
                result.saturated_beta.astype(int),
            ]
        )
        header = (
            "time_s,phi_deg,phi_dot_deg_s,alpha_deg,beta_deg,alpha_des_deg,"
            "alpha_dot_deg_s,beta_dot_deg_s,torque_cmg_Nm,wave_moment_Nm,"
            "energy_J,power_damping_W,power_cmg_W,power_wave_W,"
            "saturated_alpha,saturated_beta"
        )
        np.savetxt(csv_path, table, delimiter=",", header=header, comments="", fmt="%.12g")
        print(
            f"{name:32s} scale={scale:7.3g} mass={ship.mass:10.3g} kg  "
            f"max={row['max_abs_phi_deg']:7.3f} deg  tail={row['tail_max_abs_phi_deg']:7.3f} deg  "
            f"max|tau|={row['max_abs_torque_cmg_Nm']:8.1f} N·m"
        )

    summary_csv = output / "summary.csv"
    with open(summary_csv, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    metadata = {
        "model": "coupled four-state roll-CMG model",
        "state": ["phi_rad", "phi_dot_rad_s", "alpha_rad", "beta_rad"],
        "control": ["alpha_dot_rad_s", "beta_dot_rad_s"],
        "controller": {
            "type": "GimbalPDController",
            "kp": args.kp,
            "kd": args.kd,
            "tau_alpha": args.tau_alpha,
            "tau_beta": args.tau_beta,
            "alpha_rate_limit": args.rate_limit,
            "beta_rate_limit": args.rate_limit,
        },
        "simulation": {
            "t_end_s": args.t_end,
            "dt_s": args.dt,
            "max_step_s": args.max_step,
            "wave_height_m": args.wave_height,
            "wave_period_s": args.wave_period,
            "wave_phase_rad": args.wave_phase,
            "slope_reduction": args.slope_reduction,
            "initial_roll_deg": args.initial_roll,
        },
        "ship_full_parameters": {
            "mass_kg": ship_full.mass,
            "GM_m": ship_full.gm,
            "k_xx_m": ship_full.k_xx,
            "added_inertia_ratio": ship_full.added_inertia_ratio,
            "damping_ratio": ship_full.damping_ratio,
            "effective_inertia_kg_m2": ship_full.effective_inertia,
            "restoring_coefficient_N_m_per_rad": ship_full.restoring_coefficient,
            "damping_coefficient_N_m_s_per_rad": ship_full.damping_coefficient,
            "natural_period_s": ship_full.natural_period,
        },
        "cmg_parameters": cmg.parameter_summary(),
        "cases": summary_rows,
    }
    with open(output / "summary.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    if not args.no_plots:
        if "free_decay_full_cmg_off" in results:
            plot_case_comparison(
                [
                    ("CMG 关闭", results["free_decay_full_cmg_off"], "0.45"),
                    ("PD 控制（全尺寸，权限受限）", results["free_decay_full_cmg_pd"], "#d62728"),
                ],
                "自由衰减（全尺寸船 1200 t，初始横摇 5°）",
                fig_dir / "01_free_decay_full_scale.png",
                note="两条曲线几乎重合：后段最大 |φ| 仅由 0.647° 降至 0.638°",
            )
            plot_case_comparison(
                [
                    ("CMG 关闭", results["free_decay_scaled_cmg_off"], "0.45"),
                    ("PD 控制（缩比等效船）", results["free_decay_scaled_cmg_pd"], "#d62728"),
                ],
                "自由衰减（1000× 低惯量/复原刚度，初始横摇 5°）",
                fig_dir / "02_free_decay_scaled.png",
            )
            plot_energy_balance(
                results["free_decay_scaled_cmg_off"],
                results["free_decay_scaled_cmg_pd"],
                fig_dir / "03_energy_balance_free_decay_scaled.png",
            )
        if "regular_full_cmg_off" in results:
            plot_case_comparison(
                [
                    ("CMG 关闭", results["regular_full_cmg_off"], "0.45"),
                    ("PD 控制（全尺寸，权限受限）", results["regular_full_cmg_pd"], "#d62728"),
                ],
                "规则波（全尺寸船 1200 t，H=2 m，T=8 s）",
                fig_dir / "04_regular_full_scale.png",
                note="两条曲线几乎重合：后段最大 |φ| 仅由 2.605° 降至 2.602°（约 0.1%）",
            )
            plot_case_comparison(
                [
                    ("CMG 关闭", results["regular_scaled_cmg_off"], "0.45"),
                    ("PD 控制（缩比等效船）", results["regular_scaled_cmg_pd"], "#d62728"),
                ],
                "规则波（1000× 低惯量/复原刚度，H=2 m，T=8 s）",
                fig_dir / "05_regular_scaled.png",
            )
            plot_scaled_control_states(
                results["regular_scaled_cmg_off"],
                results["regular_scaled_cmg_pd"],
                fig_dir / "06_scaled_control_states.png",
            )
            plot_summary_bars(summary_rows, fig_dir / "07_summary_bars.png")

    print(f"\n结果目录: {output}")
    print(f"汇总表: {summary_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
