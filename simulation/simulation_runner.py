#!/usr/bin/env python3
"""船舶横摇仿真入口。

示例：
    python simulation/simulation_runner.py --case regular
    python simulation/simulation_runner.py --case irregular --hs 2.0 --tp 8.0
    python simulation/simulation_runner.py --case free-decay --initial-roll 5
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
import math
from pathlib import Path
import sys

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from models.ship_roll import simulate_roll
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import (
    irregular_wave,
    regular_wave,
    wave_components_metrics,
    wave_elevation,
    wave_excitation_moment,
)
from visualization.roll_response import plot_roll_response


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="单自由度船舶横摇仿真（SciPy solve_ivp）",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--case",
        choices=("free-decay", "regular", "irregular"),
        default="regular",
        help="仿真工况",
    )
    parser.add_argument(
        "--tag",
        default="",
        help="输出文件后缀标签，用于区分同一工况下的不同参数算例",
    )
    parser.add_argument("--t-end", type=float, default=None, help="终止时间 [s]")
    parser.add_argument("--dt", type=float, default=0.05, help="输出时间步长 [s]")
    parser.add_argument("--max-step", type=float, default=0.02, help="求解器最大步长 [s]")
    parser.add_argument(
        "--initial-roll", type=float, default=None, help="初始横摇角 [deg]"
    )
    parser.add_argument(
        "--initial-rate", type=float, default=0.0, help="初始横摇角速度 [deg/s]"
    )

    # 船体参数（缺省使用 parameters.py 中的默认船）
    parser.add_argument("--mass", type=float, default=None, help="船舶质量 [kg]")
    parser.add_argument("--gm", type=float, default=None, help="初稳性高 GM [m]")
    parser.add_argument("--k-xx", type=float, default=None, help="横摇惯性半径 [m]")
    parser.add_argument(
        "--added-inertia-ratio", type=float, default=None, help="附加转动惯量比例"
    )
    parser.add_argument("--damping-ratio", type=float, default=None, help="阻尼比 ζ")

    # 规则波
    parser.add_argument("--wave-height", type=float, default=2.0, help="规则波波高 H [m]")
    parser.add_argument("--wave-period", type=float, default=8.0, help="规则波周期 T [s]")
    parser.add_argument("--wave-phase", type=float, default=0.0, help="规则波初相位 [rad]")

    # 不规则波
    parser.add_argument("--hs", type=float, default=2.0, help="有义波高 Hs [m]")
    parser.add_argument("--tp", type=float, default=8.0, help="谱峰周期 Tp [s]")
    parser.add_argument("--gamma", type=float, default=3.3, help="JONSWAP 谱峰提升因子")
    parser.add_argument("--seed", type=int, default=42, help="随机相位种子")
    parser.add_argument(
        "--n-components", type=int, default=100, help="不规则波叠加坡数"
    )
    parser.add_argument(
        "--slope-reduction", type=float, default=0.75, help="有效波倾角修正系数 r"
    )
    parser.add_argument(
        "--depth",
        type=float,
        default=None,
        help="水深 [m]；缺省为深水（无限水深）",
    )
    return parser


def make_parameters(args: argparse.Namespace) -> ShipRollParameters:
    updates = {}
    mapping = {
        "mass": args.mass,
        "gm": args.gm,
        "k_xx": args.k_xx,
        "added_inertia_ratio": args.added_inertia_ratio,
        "damping_ratio": args.damping_ratio,
    }
    for key, value in mapping.items():
        if value is not None:
            updates[key] = value
    return replace(ShipRollParameters(), **updates)


def build_wave(args: argparse.Namespace, params: ShipRollParameters):
    if args.case == "free-decay":
        return [], None, None

    if args.case == "regular":
        components = regular_wave(
            args.wave_height, args.wave_period, args.wave_phase
        )
        moment_fn = lambda t: wave_excitation_moment(  # noqa: E731
            t, components, params, args.slope_reduction, args.depth
        )
        metadata = {
            "type": "regular",
            "height_m": args.wave_height,
            "period_s": args.wave_period,
            "phase_rad": args.wave_phase,
        }
    else:
        components = irregular_wave(
            args.hs,
            args.tp,
            n_components=args.n_components,
            seed=args.seed,
            gamma=args.gamma,
        )
        moment_fn = lambda t: wave_excitation_moment(  # noqa: E731
            t, components, params, args.slope_reduction, args.depth
        )
        stats = wave_components_metrics(components)
        metadata = {
            "type": "irregular-jonswap",
            "significant_wave_height_m": args.hs,
            "peak_period_s": args.tp,
            "gamma": args.gamma,
            "seed": args.seed,
            "n_components": args.n_components,
            "actual_significant_wave_height_m": stats["significant_wave_height_m"],
            "min_component_period_s": stats["min_period_s"],
            "max_component_period_s": stats["max_period_s"],
        }

    metadata.update(
        {
            "slope_reduction": args.slope_reduction,
            "depth_m": args.depth,
        }
    )
    return components, moment_fn, metadata


def main(argv: list[str] | None = None) -> int:
    # 避免 Windows 管道/重定向时中文按本地代码页输出导致乱码
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    args = build_parser().parse_args(argv)

    if args.dt <= 0:
        raise ValueError("--dt must be positive")
    if args.max_step <= 0:
        raise ValueError("--max-step must be positive")
    if args.t_end is None:
        args.t_end = 60.0 if args.case == "free-decay" else 120.0
    if args.t_end <= 0:
        raise ValueError("--t-end must be positive")
    if args.initial_roll is None:
        args.initial_roll = 5.0 if args.case == "free-decay" else 0.0
    if args.case == "regular" and (args.wave_height <= 0 or args.wave_period <= 0):
        raise ValueError("--wave-height and --wave-period must be positive")
    if args.case == "irregular" and (args.hs <= 0 or args.tp <= 0):
        raise ValueError("--hs and --tp must be positive")

    tag = "".join(
        ch if (ch.isalnum() or ch in "-_") else "_" for ch in args.tag.strip()
    )
    suffix = f"_{tag}" if tag else ""

    params = make_parameters(args)
    components, moment_fn, wave_metadata = build_wave(args, params)

    n_points = int(round(args.t_end / args.dt)) + 1
    t_eval = np.linspace(0.0, args.t_end, n_points)
    phi0 = math.radians(args.initial_roll)
    rate0 = math.radians(args.initial_rate)

    sol = simulate_roll(
        params,
        (0.0, args.t_end),
        initial_state=(phi0, rate0),
        wave_moment=moment_fn,
        t_eval=t_eval,
        max_step=args.max_step,
    )

    t = sol.t
    phi_deg = np.degrees(sol.y[0])
    rate_deg_s = np.degrees(sol.y[1])

    if components:
        wave_eta = np.array([wave_elevation(ti, components) for ti in t])
        wave_moment = np.array([moment_fn(ti) for ti in t])
    else:
        wave_eta = np.zeros_like(t)
        wave_moment = np.zeros_like(t)

    case_key = args.case.replace("-", "_")
    raw_dir = PROJECT_ROOT / "results" / "ship_roll_baseline" / "raw_run"
    data_dir = raw_dir
    figure_dir = raw_dir / "figures"
    table_dir = raw_dir / "tables"
    for directory in (data_dir, figure_dir, table_dir):
        directory.mkdir(parents=True, exist_ok=True)

    csv_path = data_dir / f"roll_response_{case_key}{suffix}.csv"
    fig_path = figure_dir / f"roll_response_{case_key}{suffix}.png"
    summary_path = table_dir / f"roll_summary_{case_key}{suffix}.json"

    np.savetxt(
        csv_path,
        np.column_stack([t, phi_deg, rate_deg_s, wave_eta, wave_moment]),
        delimiter=",",
        header="time_s,roll_deg,roll_rate_deg_s,wave_elevation_m,wave_moment_Nm",
        comments="",
        fmt="%.6f",
    )

    steady_mask = t >= 0.6 * args.t_end
    response_metrics = {
        "max_abs_roll_deg": float(np.max(np.abs(phi_deg))),
        "rms_roll_deg": float(np.sqrt(np.mean(phi_deg ** 2))),
        "max_positive_roll_deg": float(np.max(phi_deg)),
        "max_negative_roll_deg": float(np.min(phi_deg)),
        "steady_window_start_s": float(0.6 * args.t_end),
        "steady_max_abs_roll_deg": float(np.max(np.abs(phi_deg[steady_mask]))),
        "steady_rms_roll_deg": float(np.sqrt(np.mean(phi_deg[steady_mask] ** 2))),
    }

    title = {
        "free-decay": f"自由衰减横摇响应（初始横摇 {args.initial_roll:.1f}°）",
        "regular": (
            f"规则波横摇响应（H = {args.wave_height:.1f} m，"
            f"T = {args.wave_period:.1f} s）"
        ),
        "irregular": (
            f"JONSWAP 不规则波横摇响应（Hs = {args.hs:.1f} m，"
            f"Tp = {args.tp:.1f} s）"
        ),
    }[args.case]

    plot_roll_response(
        t,
        phi_deg,
        wave_eta if components else None,
        wave_moment if components else None,
        args.case,
        params,
        fig_path,
        title=title,
    )

    summary = {
        "case": args.case,
        "tag": tag or None,
        "title": title,
        "parameters": params.to_dict(),
        "simulation": {
            "solver": "scipy.integrate.solve_ivp(RK45)",
            "t_start_s": 0.0,
            "t_end_s": args.t_end,
            "dt_s": args.dt,
            "n_samples": int(t.size),
            "max_step_s": args.max_step,
            "initial_roll_deg": args.initial_roll,
            "initial_rate_deg_s": args.initial_rate,
        },
        "wave": wave_metadata,
        "response": response_metrics,
        "files": {
            "csv": str(csv_path),
            "figure": str(fig_path),
        },
    }
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("=" * 64)
    print("单自由度船舶横摇仿真")
    print("=" * 64)
    print(f"工况              : {args.case}")
    print(f"船舶              : {params.name}")
    print(f"质量              : {params.mass / 1e3:.1f} t")
    print(f"GM                : {params.gm:.3f} m")
    print(f"横摇固有周期 T_n  : {params.natural_period:.3f} s")
    print(f"阻尼比 ζ          : {params.damping_ratio:.3f}")
    print(f"有效转动惯量      : {params.effective_inertia:.3e} kg·m^2")
    print(f"恢复刚度 C        : {params.restoring_coefficient:.3e} N·m/rad")
    print(f"阻尼系数 B        : {params.damping_coefficient:.3e} N·m·s/rad")
    print("-" * 64)
    if wave_metadata:
        if args.case == "regular":
            print(
                f"波浪              : 规则波 H={args.wave_height:.2f} m, "
                f"T={args.wave_period:.2f} s"
            )
        else:
            print(
                f"波浪              : JONSWAP Hs={args.hs:.2f} m, "
                f"Tp={args.tp:.2f} s, seed={args.seed}"
            )
    else:
        print("波浪              : 无（自由衰减）")
    print(f"最大 |横摇|       : {response_metrics['max_abs_roll_deg']:.3f} deg")
    print(f"全程 RMS          : {response_metrics['rms_roll_deg']:.3f} deg")
    print(
        f"末段最大 |横摇|   : {response_metrics['steady_max_abs_roll_deg']:.3f} deg"
    )
    print(f"末段 RMS          : {response_metrics['steady_rms_roll_deg']:.3f} deg")
    print("-" * 64)
    print(f"CSV               : {csv_path}")
    print(f"PNG               : {fig_path}")
    print(f"JSON              : {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
