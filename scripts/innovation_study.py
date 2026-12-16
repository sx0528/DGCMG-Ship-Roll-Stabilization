#!/usr/bin/env python3
"""Innovation study: wave frequency, flywheel, initial angles, singularity, MPC.

All experiments use the 1:1000 inertia-scaled ship (m=1.2 t, same GM/k_xx/ζ/Tn)
unless noted.  The CMG model uses the same rotor-dominated torque map as the
validated baseline; h is varied explicitly for the flywheel sweep.
"""
from __future__ import annotations

import csv
import json
import math
from dataclasses import replace
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from controllers.allocator import SingleCMGTorqueAllocator
from controllers.lqr import LQRController
from controllers.pid import PIDController
from models.controlled_coupled import ControlledCoupledResult, simulate_controlled
from models.coupled_system import CoupledSystemParameters, scaled_ship_parameters
from models.dgcmg import DualFrameCMG
from simulation.innovation import FiniteHorizonMPC, SingularityAwareAllocator
from simulation.parameters import ShipRollParameters
from simulation.wave_disturbance import (
    regular_wave,
    wave_excitation_moment,
    wavenumber,
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.dpi"] = 300

OUT = PROJECT_ROOT / "results" / "innovation_study"
DATA = OUT / "data"
FIG = OUT / "figures"
for directory in (DATA, FIG):
    directory.mkdir(parents=True, exist_ok=True)

H_WAVE = 2.0
SLOPE_REDUCTION = 0.75
T_END = 100.0
DT = 0.02


def make_cmg(h: float = 750.0) -> DualFrameCMG:
    base = DualFrameCMG()
    flywheel = replace(base.params.flywheel, target_angular_momentum=float(h))
    return DualFrameCMG(replace(base.params, flywheel=flywheel))


def authority_ratio(alpha: np.ndarray, beta: np.ndarray) -> np.ndarray:
    return np.hypot(np.cos(alpha) * np.cos(beta), np.sin(alpha) * np.sin(beta))


def metrics(result: ControlledCoupledResult) -> dict:
    tail = result.t >= 0.6 * result.t[-1]
    phi = np.degrees(result.phi)
    authority = authority_ratio(result.alpha, result.beta)
    return {
        "t_end_s": float(result.t[-1]),
        "max_abs_phi_deg": float(np.max(np.abs(phi))),
        "tail_max_abs_phi_deg": float(np.max(np.abs(phi[tail]))),
        "rms_phi_deg": float(np.sqrt(np.mean(phi**2))),
        "tail_rms_phi_deg": float(np.sqrt(np.mean(phi[tail] ** 2))),
        "max_abs_alpha_deg": float(np.max(np.abs(np.degrees(result.alpha)))),
        "max_abs_beta_deg": float(np.max(np.abs(np.degrees(result.beta)))),
        "tail_min_authority_ratio": float(np.min(authority[tail])),
        "all_min_authority_ratio": float(np.min(authority)),
        "max_abs_tau_desired_Nm": float(np.max(np.abs(result.tau_desired))),
        "max_abs_tau_cmg_Nm": float(np.max(np.abs(result.torque_cmg))),
        "torque_limited_fraction": float(np.mean(result.torque_limited)),
        "angle_limited_fraction": float(np.mean(result.angle_limited)),
        "rate_limited_fraction": float(np.mean(result.rate_limited)),
    }


def write_time_series(result: ControlledCoupledResult, path: Path) -> None:
    table = np.column_stack(
        [
            result.t,
            np.degrees(result.phi),
            np.degrees(result.phi_dot),
            np.degrees(result.alpha),
            np.degrees(result.beta),
            result.tau_desired,
            result.torque_cmg,
            np.degrees(result.alpha_dot),
            np.degrees(result.beta_dot),
            result.energy,
            result.work_integral,
            result.torque_limited.astype(int),
        ]
    )
    header = (
        "time_s,phi_deg,phi_dot_deg_s,alpha_deg,beta_deg,tau_desired_Nm,"
        "torque_cmg_Nm,alpha_dot_deg_s,beta_dot_deg_s,energy_J,work_integral_J,"
        "torque_limited"
    )
    np.savetxt(path, table, delimiter=",", header=header, comments="", fmt="%.12g")


def run_case(
    *,
    cmg: DualFrameCMG,
    period: float,
    controller,
    allocator,
    alpha0_deg: float = 0.0,
    beta0_deg: float = 0.0,
    t_end: float = T_END,
    enabled: bool = True,
) -> ControlledCoupledResult:
    ship = scaled_ship_parameters(ShipRollParameters(), 1e-3)
    params = CoupledSystemParameters(ship=ship, cmg=cmg)
    wave = regular_wave(H_WAVE, period)
    wave_moment = lambda t: wave_excitation_moment(  # noqa: E731
        t, wave, ship, slope_reduction=SLOPE_REDUCTION
    )
    t_eval = np.linspace(0.0, t_end, int(round(t_end / DT)) + 1)
    return simulate_controlled(
        params,
        (0.0, t_end),
        (0.0, 0.0, math.radians(alpha0_deg), math.radians(beta0_deg), 0.0),
        wave_moment,
        controller,
        allocator,
        cmg_enabled=enabled,
        t_eval=t_eval,
        max_step=0.01,
    )


def open_loop_rao_deg(ship: ShipRollParameters, period: float) -> float:
    omega = 2.0 * math.pi / period
    k = wavenumber(omega)
    moment_amp = ship.restoring_coefficient * SLOPE_REDUCTION * (H_WAVE / 2.0) * k
    denom = math.hypot(
        ship.restoring_coefficient - ship.effective_inertia * omega**2,
        ship.damping_coefficient * omega,
    )
    return math.degrees(moment_amp / denom)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    keys = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    cmg = make_cmg(750.0)
    aware = lambda c=cmg: SingularityAwareAllocator(cmg=c)  # noqa: E731
    pid = PIDController()

    # ---------------------------------------------------------------
    # 1. Wave-frequency sweep: analytic ship RAO + PID/MPC closed loop
    # ---------------------------------------------------------------
    periods = [6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 11.64694, 12.0, 13.0, 14.0, 16.0]
    full_ship = ShipRollParameters()
    freq_rows = []
    for period in periods:
        row = {
            "period_s": period,
            "omega_rad_s": 2.0 * math.pi / period,
            "open_loop_rao_deg": open_loop_rao_deg(full_ship, period),
        }
        for label, controller in (
            ("PID", PIDController()),
            ("MPC", FiniteHorizonMPC(ship=scaled_ship_parameters(ShipRollParameters(), 1e-3))),
        ):
            result = run_case(
                cmg=cmg, period=period, controller=controller, allocator=aware()
            )
            m = metrics(result)
            row[f"{label}_tail_max_deg"] = m["tail_max_abs_phi_deg"]
            row[f"{label}_tail_rms_deg"] = m["tail_rms_phi_deg"]
            row[f"{label}_max_tau_Nm"] = m["max_abs_tau_cmg_Nm"]
            row[f"{label}_torque_limited_fraction"] = m["torque_limited_fraction"]
        freq_rows.append(row)
    write_csv(DATA / "frequency_sweep.csv", freq_rows)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    t = [r["period_s"] for r in freq_rows]
    axes[0].plot(t, [r["open_loop_rao_deg"] for r in freq_rows], "o-", color="#555")
    axes[0].axvline(full_ship.natural_period, color="#c0392b", ls="--", lw=1.2)
    axes[0].axvline(8.0, color="#2980b9", ls=":", lw=1.2)
    axes[0].set_xlabel("波浪周期 T (s)")
    axes[0].set_ylabel("横摇幅值 (deg)")
    axes[0].set_title("船体横摇频率响应（H=2 m）")
    axes[0].grid(alpha=0.3)
    axes[1].plot(t, [r["PID_tail_max_deg"] for r in freq_rows], "o-", label="PID")
    axes[1].plot(t, [r["MPC_tail_max_deg"] for r in freq_rows], "s-", label="MPC")
    axes[1].set_xlabel("波浪周期 T (s)")
    axes[1].set_ylabel("后 40% 最大 |φ| (deg)")
    axes[1].set_title("缩比台架：不同波浪周期闭环横摇")
    axes[1].legend()
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "01_wave_frequency.png")
    plt.close(fig)

    # ---------------------------------------------------------------
    # 2. Flywheel angular momentum h sweep
    # ---------------------------------------------------------------
    h_values = [79.2, 150.0, 300.0, 500.0, 750.0, 1000.0, 1500.0, 2000.0]
    fly_rows = []
    for h_value in h_values:
        cmg_h = make_cmg(h_value)
        result = run_case(
            cmg=cmg_h,
            period=8.0,
            controller=PIDController(),
            allocator=SingularityAwareAllocator(cmg=cmg_h),
        )
        m = metrics(result)
        m.update({"h_Nms": h_value})
        fly_rows.append(m)
    write_csv(DATA / "flywheel_h_sweep.csv", fly_rows)

    # Js sweep at fixed h: speed and stored energy scale inversely with Js
    js_values = [0.10, 0.15, 0.20, 0.2521, 0.2565, 0.30, 0.40, 0.60]
    js_rows = []
    for js in js_values:
        omega = 750.0 / js
        js_rows.append(
            {
                "Js_kg_m2": js,
                "h_Nms": 750.0,
                "omega_rad_s": omega,
                "speed_rpm": omega * 60.0 / (2.0 * math.pi),
                "stored_energy_J": 0.5 * js * omega**2,
            }
        )
    write_csv(DATA / "flywheel_js_sweep.csv", js_rows)

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    hh = [r["h_Nms"] for r in fly_rows]
    axes[0, 0].plot(hh, [r["tail_max_abs_phi_deg"] for r in fly_rows], "o-", color="#8e44ad")
    axes[0, 0].set_ylabel("后 40% 最大 |φ| (deg)")
    axes[0, 0].set_title("飞轮角动量 h 对闭环横摇的影响")
    axes[0, 0].grid(alpha=0.3)
    axes[0, 1].plot(hh, [100 * r["torque_limited_fraction"] for r in fly_rows], "o-", color="#d35400")
    axes[0, 1].set_ylabel("力矩受限时间占比 (%)")
    axes[0, 1].set_title("力矩/速率限幅")
    axes[0, 1].grid(alpha=0.3)
    axes[1, 0].plot([r["Js_kg_m2"] for r in js_rows], [r["speed_rpm"] for r in js_rows], "o-", color="#2980b9")
    axes[1, 0].set_xlabel("飞轮自转惯量 Js (kg·m²)")
    axes[1, 0].set_ylabel("维持 h=750 N·m·s 所需转速 (r/min)")
    axes[1, 0].grid(alpha=0.3)
    axes[1, 1].plot([r["Js_kg_m2"] for r in js_rows], [r["stored_energy_J"] for r in js_rows], "o-", color="#27ae60")
    axes[1, 1].set_xlabel("飞轮自转惯量 Js (kg·m²)")
    axes[1, 1].set_ylabel("储能 0.5 Js Ω² (J)")
    axes[1, 1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "02_flywheel_parameters.png")
    plt.close(fig)

    # ---------------------------------------------------------------
    # 3. Initial gimbal angle sweep: fixed-inner baseline vs aware
    # ---------------------------------------------------------------
    alpha0_list = [-60.0, -30.0, 0.0, 30.0, 60.0]
    beta0_list = [-90.0, -60.0, -30.0, 0.0, 30.0, 60.0, 90.0]
    init_rows = []
    for allocator_name in ("fixed_inner", "singularity_aware"):
        for alpha0 in alpha0_list:
            for beta0 in beta0_list:
                if allocator_name == "fixed_inner":
                    allocator = SingleCMGTorqueAllocator(cmg=cmg, tau_beta=1.0e9)
                else:
                    allocator = SingularityAwareAllocator(cmg=cmg)
                result = run_case(
                    cmg=cmg,
                    period=8.0,
                    controller=PIDController(),
                    allocator=allocator,
                    alpha0_deg=alpha0,
                    beta0_deg=beta0,
                    t_end=60.0,
                )
                m = metrics(result)
                m.update(
                    {
                        "allocator": allocator_name,
                        "alpha0_deg": alpha0,
                        "beta0_deg": beta0,
                    }
                )
                init_rows.append(m)
    write_csv(DATA / "initial_angle_sweep.csv", init_rows)

    def matrix(allocator_name: str, field: str) -> np.ndarray:
        arr = np.empty((len(alpha0_list), len(beta0_list)))
        for i, alpha0 in enumerate(alpha0_list):
            for j, beta0 in enumerate(beta0_list):
                match = next(
                    r
                    for r in init_rows
                    if r["allocator"] == allocator_name
                    and r["alpha0_deg"] == alpha0
                    and r["beta0_deg"] == beta0
                )
                arr[i, j] = match[field]
        return arr

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    title = ["固定内框：后 40% 最大 |φ| (deg)", "奇异规避：后 40% 最大 |φ| (deg)", "奇异规避：后 40% 最小力矩权限"]
    for idx, (ax, name, field) in enumerate(zip(
        axes,
        ("fixed_inner", "singularity_aware", "singularity_aware"),
        ("tail_max_abs_phi_deg", "tail_max_abs_phi_deg", "tail_min_authority_ratio"),
    )):
        image = ax.imshow(
            matrix(name, field),
            origin="lower",
            aspect="auto",
            cmap="viridis",
            extent=[-90, 90, -60, 60],
        )
        ax.set_xticks(beta0_list)
        ax.set_xlabel("内框初始角 β0 (deg)")
        ax.set_ylabel("外框初始角 α0 (deg)")
        ax.set_title(title[list(axes).index(ax)])
        if idx == 2:
            image.set_clim(0.49, 0.51)
        cb = fig.colorbar(image, ax=ax, shrink=0.8)
        cb.formatter.set_useOffset(False)
    fig.tight_layout()
    fig.savefig(FIG / "03_initial_angles.png")
    plt.close(fig)

    # ---------------------------------------------------------------
    # 4. Singularity map
    # ---------------------------------------------------------------
    alphas = np.linspace(-60, 60, 49)
    betas = np.linspace(-90, 90, 73)
    min_sv = np.zeros((len(alphas), len(betas)))
    roll_auth = np.zeros_like(min_sv)
    condition = np.zeros_like(min_sv)
    for i, alpha in enumerate(alphas):
        for j, beta in enumerate(betas):
            values = np.linalg.svd(
                cmg.torque_map(math.radians(alpha), math.radians(beta)), compute_uv=False
            )
            min_sv[i, j] = values[-1] / max(cmg.params.flywheel.spin_angular_momentum, 1.0)
            roll_auth[i, j] = authority_ratio(
                math.radians(alpha), math.radians(beta)
            )
            condition[i, j] = values[0] / max(values[-1], 1.0e-15)
    alpha_grid, beta_grid = np.meshgrid(alphas, betas, indexing="ij")
    np.savetxt(
        DATA / "singularity_grid.csv",
        np.column_stack(
            [
                alpha_grid.ravel(),
                beta_grid.ravel(),
                min_sv.ravel(),
                roll_auth.ravel(),
                condition.ravel(),
            ]
        ),
        delimiter=",",
        header="alpha_deg,beta_deg,min_sv_over_h,roll_authority_ratio,condition_number",
        comments="",
        fmt="%.10g",
    )
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    for ax, data, label, title_text in zip(
        axes,
        (min_sv, roll_auth, np.clip(np.log10(np.maximum(condition, 1.0)), 0.0, 4.0)),
        ("min σ / h", "roll authority", "log10(condition number)，上限 4"),
        ("完整 3×2 力矩映射最小奇异值", "横摇通道力矩权限", "力矩映射条件数（对数）"),
    ):
        image = ax.pcolormesh(betas, alphas, data, shading="auto", cmap="magma")
        ax.set_xlabel("内框角 β (deg)")
        ax.set_ylabel("外框角 α (deg)")
        ax.set_title(title_text)
        fig.colorbar(image, ax=ax, shrink=0.8, label=label)
    fig.tight_layout()
    fig.savefig(FIG / "04_singularity_map.png")
    plt.close(fig)

    # ---------------------------------------------------------------
    # 5. Controller comparison and representative time series
    # ---------------------------------------------------------------
    scaled = scaled_ship_parameters(ShipRollParameters(), 1e-3)
    controller_cases = [
        ("CMG off", None, None, False),
        ("PID + fixed inner", PIDController(), SingleCMGTorqueAllocator(cmg=cmg, tau_beta=1.0e9), True),
        ("PID + aware", PIDController(), SingularityAwareAllocator(cmg=cmg), True),
        ("LQR + aware", LQRController(ship=scaled), SingularityAwareAllocator(cmg=cmg), True),
        ("MPC + aware", FiniteHorizonMPC(ship=scaled), SingularityAwareAllocator(cmg=cmg), True),
    ]
    comp_rows = []
    for label, controller, allocator, enabled in controller_cases:
        result = run_case(
            cmg=cmg,
            period=8.0,
            controller=controller,
            allocator=allocator,
            t_end=80.0,
            enabled=enabled,
        )
        m = metrics(result)
        m.update({"controller": label})
        comp_rows.append(m)
        if label in {"PID + aware", "MPC + aware", "LQR + aware"}:
            write_time_series(result, DATA / ("timeseries_T8_" + label.split(" + ")[0].lower() + ".csv"))
    write_csv(DATA / "controller_compare.csv", comp_rows)

    # Representative singular initial pose time series (beta0=90 deg)
    for label, allocator in (
        ("PID_fixed_beta90", SingleCMGTorqueAllocator(cmg=cmg, tau_beta=1.0e9)),
        ("PID_aware_beta90", SingularityAwareAllocator(cmg=cmg)),
    ):
        result = run_case(
            cmg=cmg,
            period=8.0,
            controller=PIDController(),
            allocator=allocator,
            beta0_deg=90.0,
            t_end=60.0,
        )
        write_time_series(result, DATA / f"timeseries_{label}.csv")

    labels = [r["controller"] for r in comp_rows]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(10, 5.2))
    width = 0.36
    ax.bar(x - width / 2, [r["tail_max_abs_phi_deg"] for r in comp_rows], width, label="后 40% 最大 |φ|")
    ax.bar(x + width / 2, [r["tail_rms_phi_deg"] for r in comp_rows], width, label="后 40% RMS |φ|")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=18, ha="right")
    ax.set_ylabel("横摇角 (deg)")
    ax.set_title("控制器/分配器对比：1:1000 等效船，T=8 s，H=2 m")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "05_controller_compare.png")
    plt.close(fig)

    # ---------------------------------------------------------------
    # Summary
    # ---------------------------------------------------------------
    best_freq_pid = min(freq_rows, key=lambda r: r["PID_tail_max_deg"])
    worst_freq_pid = max(freq_rows, key=lambda r: r["PID_tail_max_deg"])
    summary = {
        "n_frequency_cases": len(freq_rows),
        "n_flywheel_cases": len(fly_rows),
        "n_initial_angle_cases": len(init_rows),
        "n_singularity_points": int(min_sv.size),
        "n_controller_cases": len(comp_rows),
        "full_ship_natural_period_s": full_ship.natural_period,
        "full_ship_open_loop_peak_deg": max(r["open_loop_rao_deg"] for r in freq_rows),
        "pid_worst_period_s": worst_freq_pid["period_s"],
        "pid_worst_tail_max_deg": worst_freq_pid["PID_tail_max_deg"],
        "pid_best_period_s": best_freq_pid["period_s"],
        "pid_best_tail_max_deg": best_freq_pid["PID_tail_max_deg"],
        "mpc_worst_tail_max_deg": max(r["MPC_tail_max_deg"] for r in freq_rows),
        "controller_tail_max": {r["controller"]: r["tail_max_abs_phi_deg"] for r in comp_rows},
        "initial_angle_worst_fixed": max(
            r["tail_max_abs_phi_deg"] for r in init_rows if r["allocator"] == "fixed_inner"
        ),
        "initial_angle_worst_aware": max(
            r["tail_max_abs_phi_deg"] for r in init_rows if r["allocator"] == "singularity_aware"
        ),
        "initial_angle_min_authority_aware": min(
            r["tail_min_authority_ratio"] for r in init_rows if r["allocator"] == "singularity_aware"
        ),
        "initial_angle_min_authority_fixed": min(
            r["tail_min_authority_ratio"] for r in init_rows if r["allocator"] == "fixed_inner"
        ),
        "singularity_zero_roll_authority_points": [
            {"alpha_deg": 0.0, "beta_deg": 90.0},
            {"alpha_deg": 0.0, "beta_deg": -90.0},
        ],
        "full_scale_single_cmg_note": "full-scale 1200 t with h=750 has negligible authority; the 1:1000 scaled bench is used for control studies",
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
