"""双框架 CMG 模型的 Python 验证与报告/PPT 图表导出。

本阶段只验证 CMG 本体（运动学、角动量、力矩映射、奇异性和工作包线），
不包含船体横摇耦合与控制闭环。所有输出写入 ``results/cmg_model``。

运行:
    python scripts/run_cmg_validation.py
    python scripts/run_cmg_validation.py --out results/cmg_model
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from models.dgcmg import CMGParameters, DualFrameCMG
from visualization.roll_response import _configure_chinese_font


def _json_dump(path: Path, payload: Any) -> None:
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def _write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def _finite_difference_errors(cmg: DualFrameCMG) -> dict[str, float]:
    """用中心差分核对解析力矩，返回最大绝对误差。"""
    alpha0, beta0 = 0.35, 0.40
    alpha_dot0, beta_dot0 = 0.80, -0.60
    alpha_ddot, beta_ddot = 0.30, -0.20
    omega_b0 = np.array([0.10, 0.05, -0.07])
    omega_b_dot = np.array([0.02, -0.01, 0.015])
    omega0 = cmg.params.flywheel.omega_spin_rad_s
    omega_dot = 50.0
    eps = 1e-6

    def full_H(t: float) -> np.ndarray:
        a = alpha0 + alpha_dot0 * t + 0.5 * alpha_ddot * t * t
        b = beta0 + beta_dot0 * t + 0.5 * beta_ddot * t * t
        ad = alpha_dot0 + alpha_ddot * t
        bd = beta_dot0 + beta_ddot * t
        wb = omega_b0 + omega_b_dot * t
        om = omega0 + omega_dot * t
        return cmg.angular_momentum(
            a, b, ad, bd, wb, include_frames=True, omega_spin=om
        )

    def reduced_H(t: float) -> np.ndarray:
        a = alpha0 + alpha_dot0 * t
        b = beta0 + beta_dot0 * t
        wb = omega_b0 + omega_b_dot * t
        return cmg.angular_momentum(
            a, b, alpha_dot0, beta_dot0, wb, include_frames=False
        )

    H0 = full_H(0.0)
    dH = (full_H(eps) - full_H(-eps)) / (2.0 * eps)
    tau_num_full = -(dH + np.cross(omega_b0, H0))
    tau_ana_full = cmg.reaction_torque(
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

    H0_red = reduced_H(0.0)
    dH_red = (reduced_H(eps) - reduced_H(-eps)) / (2.0 * eps)
    tau_num_red = -(dH_red + np.cross(omega_b0, H0_red))
    tau_ana_red = cmg.torque_reduced(
        alpha0, beta0, alpha_dot0, beta_dot0, omega_b0
    )

    alpha_grid = np.deg2rad(np.linspace(-60.0, 60.0, 25))
    beta_grid = np.deg2rad(np.linspace(-90.0, 90.0, 37))
    col_err = 0.0
    sv_err = 0.0
    for a in alpha_grid:
        for b in beta_grid:
            A = cmg.torque_map(a, b)
            col_err = max(
                col_err,
                float(
                    np.max(
                        np.abs(
                            A[:, 0]
                            - cmg.torque_reduced(a, b, 1.0, 0.0, np.zeros(3))
                        )
                    )
                ),
                float(
                    np.max(
                        np.abs(
                            A[:, 1]
                            - cmg.torque_reduced(a, b, 0.0, 1.0, np.zeros(3))
                        )
                    )
                ),
            )
            sv = cmg.singular_values(a, b)
            h = cmg.params.flywheel.angular_momentum
            expected = sorted([h, h * abs(math.cos(b))], reverse=True)
            sv_err = max(sv_err, float(np.max(np.abs(sv - np.asarray(expected)))))

    rot_err = 0.0
    for alpha in np.linspace(-1.0, 1.0, 11):
        for beta in np.linspace(-1.4, 1.4, 11):
            _, _, r = cmg.rotation_matrices(alpha, beta)
            rot_err = max(rot_err, float(np.max(np.abs(r.T @ r - np.eye(3)))))

    return {
        "torque_map_column_max_abs_err_N_m_s": col_err,
        "singular_value_analytic_max_abs_err_N_m_s": sv_err,
        "full_reaction_torque_fd_max_abs_err_N_m": float(
            np.max(np.abs(tau_ana_full - tau_num_full))
        ),
        "reduced_reaction_torque_fd_max_abs_err_N_m": float(
            np.max(np.abs(tau_ana_red - tau_num_red))
        ),
        "rotation_orthogonality_max_abs_err": rot_err,
    }


def _maneuver(cmg: DualFrameCMG) -> dict[str, Any]:
    """平滑摆角机动：0→45°→0（α）和 0→30°→0（β），首尾角速度为零。"""
    duration = 8.0
    t = np.linspace(0.0, duration, 1601)
    alpha_max = math.radians(45.0)
    beta_max = math.radians(30.0)
    env = 0.5 * (1.0 - np.cos(2.0 * math.pi * t / duration))
    denv = (math.pi / duration) * np.sin(2.0 * math.pi * t / duration)
    ddenv = (2.0 * math.pi**2 / duration**2) * np.cos(
        2.0 * math.pi * t / duration
    )
    alpha = alpha_max * env
    beta = beta_max * env
    alpha_dot = alpha_max * denv
    beta_dot = beta_max * denv
    alpha_ddot = alpha_max * ddenv
    beta_ddot = beta_max * ddenv
    zeros = np.zeros(3)

    rows = []
    tau_red = []
    tau_full = []
    H_norm = []
    for i in range(len(t)):
        a, b = float(alpha[i]), float(beta[i])
        ad, bd = float(alpha_dot[i]), float(beta_dot[i])
        add, bdd = float(alpha_ddot[i]), float(beta_ddot[i])
        tr = cmg.torque_reduced(a, b, ad, bd, zeros)
        tf = cmg.reaction_torque(
            a,
            b,
            ad,
            bd,
            zeros,
            alpha_ddot=add,
            beta_ddot=bdd,
            include_frames=True,
        )
        tau_red.append(tr)
        tau_full.append(tf)
        H_norm.append(float(np.linalg.norm(cmg.spin_momentum(a, b))))
        rows.append(
            [
                float(t[i]),
                a,
                b,
                ad,
                bd,
                add,
                bdd,
                *[float(x) for x in tr],
                *[float(x) for x in tf],
                *[float(x) for x in (tf - tr)],
                H_norm[-1],
            ]
        )
    tau_red_arr = np.asarray(tau_red)
    tau_full_arr = np.asarray(tau_full)
    diff = tau_full_arr - tau_red_arr
    return {
        "t": t,
        "alpha": alpha,
        "beta": beta,
        "alpha_dot": alpha_dot,
        "beta_dot": beta_dot,
        "alpha_ddot": alpha_ddot,
        "beta_ddot": beta_ddot,
        "tau_red": tau_red_arr,
        "tau_full": tau_full_arr,
        "diff": diff,
        "H_norm": np.asarray(H_norm),
        "rows": rows,
        "duration": duration,
        "alpha_max_deg": math.degrees(alpha_max),
        "beta_max_deg": math.degrees(beta_max),
        "max_alpha_dot": float(np.max(np.abs(alpha_dot))),
        "max_beta_dot": float(np.max(np.abs(beta_dot))),
    }


def _plot_flywheel(out_dir: Path, cmg: DualFrameCMG) -> None:
    fw = cmg.params.flywheel
    rpm = np.linspace(0.0, 35000.0, 701)
    omega = rpm * 2.0 * math.pi / 60.0
    h_solid = fw.inertia_spin_kg_m2 * omega
    h_rim = fw.mass_kg * fw.radius_m**2 * omega
    required_rpm = fw.speed_rpm
    cad_h = fw.cad_reference_angular_momentum
    rim_h_cad = fw.mass_kg * fw.radius_m**2 * fw.cad_reference_speed_rpm * 2.0 * math.pi / 60.0

    fig, ax = plt.subplots(figsize=(9.2, 5.4), constrained_layout=True)
    ax.plot(
        rpm,
        h_solid,
        color="#1f5fa8",
        lw=2.2,
        label=f"实心圆盘 Js = {fw.inertia_spin_kg_m2:.4f} kg·m²（方案 A 采用）",
    )
    ax.plot(
        rpm,
        h_rim,
        color="#d98c2b",
        lw=1.8,
        ls="--",
        label=f"全部质量在轮缘 J = mR² = {fw.mass_kg * fw.radius_m**2:.4f} kg·m²",
    )
    ax.axhline(fw.target_angular_momentum, color="#2e8b57", lw=1.2, ls=":")
    ax.axvline(required_rpm, color="#2e8b57", lw=1.2, ls=":")
    ax.scatter([required_rpm], [fw.target_angular_momentum], color="#2e8b57", zorder=5)
    ax.annotate(
        f"目标 h = {fw.target_angular_momentum:.0f} N·m·s\n需 {required_rpm:,.0f} r/min",
        xy=(required_rpm, fw.target_angular_momentum),
        xytext=(-150, -60),
        textcoords="offset points",
        fontsize=9,
        arrowprops=dict(arrowstyle="->", color="#2e8b57"),
    )
    ax.scatter([fw.cad_reference_speed_rpm], [cad_h], color="#c0392b", zorder=5)
    ax.annotate(
        f"CAD 3000 r/min\nh = {cad_h:.1f} N·m·s",
        xy=(fw.cad_reference_speed_rpm, cad_h),
        xytext=(30, 80),
        textcoords="offset points",
        fontsize=9,
        arrowprops=dict(arrowstyle="->", color="#c0392b"),
    )
    ax.scatter([fw.cad_reference_speed_rpm], [rim_h_cad], color="#d98c2b", zorder=5)
    ax.annotate(
        f"即使全在轮缘：{rim_h_cad:.0f} N·m·s",
        xy=(fw.cad_reference_speed_rpm, rim_h_cad),
        xytext=(45, -32),
        textcoords="offset points",
        fontsize=8.5,
        arrowprops=dict(arrowstyle="->", color="#d98c2b"),
    )
    ax.set_xlabel("飞轮转速 (r/min)")
    ax.set_ylabel("自转角动量 h (N·m·s)")
    ax.set_title("飞轮角动量与转速：CAD 标注 3000 r/min 与目标 h=750 N·m·s 不自洽")
    ax.set_xlim(0, 35000)
    ax.set_ylim(0, 850)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left", fontsize=8.5)
    fig.savefig(out_dir / "figures" / "01_flywheel_speed_vs_momentum.png", dpi=300)
    plt.close(fig)

    _write_csv(
        out_dir / "data" / "flywheel_speed_momentum.csv",
        ["speed_rpm", "omega_rad_s", "h_solid_kg_m2", "h_rim_kg_m2"],
        [
            [float(r), float(w), float(hs), float(hr)]
            for r, w, hs, hr in zip(rpm, omega, h_solid, h_rim)
        ],
    )


def _plot_authority(out_dir: Path, cmg: DualFrameCMG) -> None:
    alpha_deg = np.linspace(-60.0, 60.0, 241)
    beta_deg = np.linspace(-90.0, 90.0, 361)
    A, B = np.meshgrid(np.deg2rad(alpha_deg), np.deg2rad(beta_deg))
    authority = np.abs(np.cos(A) * np.cos(B))
    p = cmg.params

    fig, axes = plt.subplots(
        1, 2, figsize=(12.4, 5.0), gridspec_kw={"width_ratios": [1.25, 1.0]}, constrained_layout=True
    )
    ax = axes[0]
    im = ax.pcolormesh(
        alpha_deg,
        beta_deg,
        authority,
        shading="auto",
        cmap="viridis",
        vmin=0.0,
        vmax=1.0,
    )
    for b, style, label in [
        (p.beta_soft_limit_deg, "--", "β 软限位 ±85°"),
        (p.beta_max_deg, "-", "β 机械限位 ±90°（奇异）"),
    ]:
        ax.axhline(b, color="white", lw=1.0, ls=style)
        ax.axhline(-b, color="white", lw=1.0, ls=style)
    ax.axvline(p.alpha_max_deg, color="white", lw=1.0, ls="-")
    ax.axvline(p.alpha_min_deg, color="white", lw=1.0, ls="-")
    ax.set_xlabel("外框角 α (deg)，横摇控制通道")
    ax.set_ylabel("内框角 β (deg)")
    ax.set_title("归一化横摇力矩系数 |cosα·cosβ|")
    cbar = fig.colorbar(im, ax=ax, pad=0.02)
    cbar.set_label("|A_xα| / h")

    ax = axes[1]
    alpha_line = np.linspace(-60.0, 60.0, 241)
    for beta in [0.0, 30.0, 60.0, 85.0]:
        ax.plot(
            alpha_line,
            np.abs(np.cos(np.deg2rad(alpha_line)) * math.cos(math.radians(beta))),
            label=f"β = {beta:.0f}°",
        )
    ax.axvline(p.alpha_min_deg, color="0.4", lw=0.8, ls=":")
    ax.axvline(p.alpha_max_deg, color="0.4", lw=0.8, ls=":")
    ax.set_xlabel("外框角 α (deg)")
    ax.set_ylabel("|cosα·cosβ|")
    ax.set_title("不同 β 下的横摇控制能力")
    ax.set_ylim(-0.02, 1.05)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.savefig(out_dir / "figures" / "02_roll_authority_map.png", dpi=300)
    plt.close(fig)

    rows = []
    for a in np.deg2rad(np.linspace(-60.0, 60.0, 121)):
        for b in np.deg2rad(np.linspace(-90.0, 90.0, 181)):
            amap = cmg.torque_map(a, b)
            sv = cmg.singular_values(a, b)
            rows.append(
                [
                    math.degrees(a),
                    math.degrees(b),
                    float(abs(np.cos(a) * np.cos(b))),
                    float(sv[0]),
                    float(sv[1]),
                    cmg.rank(a, b),
                    *[float(x) for x in amap.reshape(-1)],
                ]
            )
    _write_csv(
        out_dir / "data" / "torque_map_grid.csv",
        [
            "alpha_deg",
            "beta_deg",
            "normalized_roll_authority",
            "sigma1_N_m_s",
            "sigma2_N_m_s",
            "rank",
            "A_x_alpha",
            "A_x_beta",
            "A_y_alpha",
            "A_y_beta",
            "A_z_alpha",
            "A_z_beta",
        ],
        rows,
    )


def _plot_singularity(out_dir: Path, cmg: DualFrameCMG) -> None:
    p = cmg.params
    h = p.flywheel.angular_momentum
    beta_deg = np.linspace(-90.0, 90.0, 721)
    sv1 = np.full_like(beta_deg, h)
    sv2 = h * np.abs(np.cos(np.deg2rad(beta_deg)))
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.5), constrained_layout=True)
    ax = axes[0]
    ax.plot(beta_deg, sv1, label=r"$\sigma_1 = h$", lw=2.0)
    ax.plot(beta_deg, sv2, label=r"$\sigma_2 = h|\cos\beta|$", lw=2.0)
    for b in [p.beta_soft_limit_deg, -p.beta_soft_limit_deg]:
        ax.axvline(b, color="0.5", ls="--", lw=0.8)
    for b in [p.beta_max_deg, -p.beta_max_deg]:
        ax.axvline(b, color="0.3", ls=":", lw=0.9)
    ax.scatter([90.0, -90.0], [0.0, 0.0], color="#c0392b", zorder=5)
    ax.annotate("β = ±90°：第二个奇异值 = 0\n矩阵降为秩 1", xy=(90.0, 0.0), xytext=(-130, 90), textcoords="offset points", fontsize=9, arrowprops=dict(arrowstyle="->"))
    ax.set_xlabel("内框角 β (deg)")
    ax.set_ylabel("奇异值 (N·m·s)")
    ax.set_title("力矩映射奇异值：β=±90° 为奇异位形")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=9)

    ax = axes[1]
    alpha_demo, beta_demo = math.radians(30.0), math.radians(45.0)
    A_demo = cmg.torque_map(alpha_demo, beta_demo)
    im = ax.imshow(A_demo, cmap="RdBu_r", vmin=-600.0, vmax=600.0, aspect="auto")
    for i in range(3):
        for j in range(2):
            ax.text(
                j,
                i,
                f"{A_demo[i, j]:.1f}",
                ha="center",
                va="center",
                fontsize=11,
                color="black",
            )
    ax.set_xticks([0, 1], [r"$\dot{\alpha}$", r"$\dot{\beta}$"])
    ax.set_yticks([0, 1, 2], ["x", "y", "z"])
    ax.set_xlabel("框架角速度输入")
    ax.set_ylabel("B 系力矩分量")
    ax.set_title("示例位形 α=30°, β=45° 的力矩映射 A (N·m·s)")
    cbar = fig.colorbar(im, ax=ax, pad=0.02)
    cbar.set_label("A 元素 (N·m·s)")
    fig.savefig(out_dir / "figures" / "03_singularity_and_output.png", dpi=300)
    plt.close(fig)

    _write_csv(
        out_dir / "data" / "singular_values_vs_beta.csv",
        ["beta_deg", "sigma1_N_m_s", "sigma2_N_m_s", "rank_proxy"],
        [
            [
                float(b),
                float(h),
                float(h * abs(math.cos(math.radians(b)))),
                1 if abs(abs(b) - 90.0) < 1e-9 else 2,
            ]
            for b in beta_deg
        ],
    )


def _plot_maneuver(out_dir: Path, cmg: DualFrameCMG, maneuver: dict[str, Any]) -> None:
    t = maneuver["t"]
    tr = maneuver["tau_red"]
    tf = maneuver["tau_full"]
    diff = maneuver["diff"]
    fig, axes = plt.subplots(2, 2, figsize=(12.0, 7.2), sharex=True, constrained_layout=True)
    labels = ["x（横摇轴）", "y（左舷）", "z（垂向）"]
    for i, ax in enumerate(axes.flat[:3]):
        ax.plot(t, tr[:, i], color="#1f5fa8", lw=2.0, label="简化模型（只有飞轮主导角动量）")
        ax.plot(t, tf[:, i], color="#d98c2b", lw=1.5, ls="--", label="完整模型（含框架惯量）")
        ax.set_ylabel(f"τ_{labels[i]} (N·m)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7.5)
    axes[0, 0].set_title("反作用力矩：简化模型 vs 完整模型")
    axes[0, 1].set_title("")
    axes[1, 0].set_title("")
    ax = axes[1, 1]
    ax.plot(t, np.linalg.norm(diff, axis=1), color="#c0392b", lw=1.8)
    ax.set_ylabel("|τ_full − τ_red| (N·m)")
    ax.set_title("框架惯量贡献（差值）")
    ax.grid(alpha=0.3)
    for ax in axes[1, :]:
        ax.set_xlabel("时间 t (s)")
    for ax in axes.flat:
        ax.axvline(maneuver["duration"] / 2.0, color="0.6", lw=0.7, ls=":")
    max_diff = float(np.max(np.linalg.norm(diff, axis=1)))
    max_red = float(np.max(np.linalg.norm(tr, axis=1)))
    fig.suptitle(
        f"平滑摆角机动：α: 0→45°→0，β: 0→30°→0；最大 |τ_red|={max_red:.1f} N·m，最大差值={max_diff:.2f} N·m",
        fontsize=11,
    )
    fig.savefig(out_dir / "figures" / "04_maneuver_reduced_vs_full_torque.png", dpi=300)
    plt.close(fig)

    header = [
        "time_s",
        "alpha_rad",
        "beta_rad",
        "alpha_dot_rad_s",
        "beta_dot_rad_s",
        "alpha_ddot_rad_s2",
        "beta_ddot_rad_s2",
        "tau_red_x_N_m",
        "tau_red_y_N_m",
        "tau_red_z_N_m",
        "tau_full_x_N_m",
        "tau_full_y_N_m",
        "tau_full_z_N_m",
        "diff_x_N_m",
        "diff_y_N_m",
        "diff_z_N_m",
        "spin_momentum_norm_N_m_s",
    ]
    _write_csv(out_dir / "data" / "maneuver_time_series.csv", header, maneuver["rows"])


def _plot_validation(out_dir: Path, errors: dict[str, float]) -> None:
    labels = [
        "A 列 vs 简化力矩",
        "奇异值解析",
        "完整力矩有限差分",
        "简化力矩有限差分",
        "旋转矩阵正交性",
    ]
    keys = [
        "torque_map_column_max_abs_err_N_m_s",
        "singular_value_analytic_max_abs_err_N_m_s",
        "full_reaction_torque_fd_max_abs_err_N_m",
        "reduced_reaction_torque_fd_max_abs_err_N_m",
        "rotation_orthogonality_max_abs_err",
    ]
    values = [max(errors[k], 1e-16) for k in keys]
    fig, ax = plt.subplots(figsize=(9.2, 4.4), constrained_layout=True)
    bars = ax.bar(labels, values, color="#1f5fa8")
    ax.set_yscale("log")
    ax.set_ylabel("最大绝对误差（对数坐标）")
    ax.set_title("CMG 模型数值自检：解析式/矩阵与有限差分对照")
    ax.tick_params(axis="x", rotation=18)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    for bar, value, key in zip(bars, values, keys):
        shown = "0（精确相等）" if errors[key] == 0.0 else f"{value:.2e}"
        ax.annotate(
            shown,
            xy=(bar.get_x() + bar.get_width() / 2, value),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )
    fig.savefig(out_dir / "figures" / "05_validation_checks.png", dpi=300)
    plt.close(fig)


def _write_readme(out_dir: Path, cmg: DualFrameCMG, summary: dict[str, Any]) -> None:
    p = cmg.params
    fw = p.flywheel
    lines = [
        "# 双框架 CMG 模型：Python 验证结果与图表",
        "",
        "本文件夹由 `scripts/run_cmg_validation.py` 生成，对应 `models/dgcmg.py`、"
        "`models/gimbal.py`、`models/flywheel.py`，是后续 MWORKS/Sysplorer 建模的 Python 基准。",
        "",
        "本阶段**只验证 CMG 本体**（运动学、角动量、力矩映射、奇异性、工作限位），"
        "尚未接入船体横摇模型，也没有控制闭环。",
        "",
        "## 1. 关键口径",
        "",
        f"- 飞轮方案 A：h = {fw.angular_momentum:.0f} N·m·s，J_s = {fw.inertia_spin_kg_m2:.4f} kg·m²，"
        f"等效 Ω = {fw.omega_spin_rad_s:.1f} rad/s = {fw.speed_rpm:,.0f} r/min。",
        f"- CAD 标注 3000 r/min 对应 h ≈ {fw.cad_reference_angular_momentum:.1f} N·m·s；"
        f"即使把全部质量放到轮缘也只有约 {fw.mass_kg * fw.radius_m**2 * fw.cad_reference_speed_rpm * 2.0 * math.pi / 60.0:.0f} N·m·s。"
        "**这是待修正项，后续飞轮选型/控制闭环前必须提醒用户。**",
        f"- 坐标：B 系 x 纵轴（横摇轴）、y 左舷、z 向上；α 外框绕 z，β 内框绕 x，s_B = Rz(α)Rx(β)e_y。",
        "- **横摇控制通道是外框 α**：A_xα = h cosα cosβ；β 主要提供偏航（z 轴）力矩，并缩放横摇控制能力。",
        f"- 工作限位：α ∈ [{p.alpha_min_deg:.0f}°, {p.alpha_max_deg:.0f}°]，"
        f"β ∈ [{p.beta_min_deg:.0f}°, {p.beta_max_deg:.0f}°]，β 软限位 ±{p.beta_soft_limit_deg:.0f}°。",
        "",
        "## 2. 主要结果",
        "",
        "| 项目 | 数值 |",
        "|---|---:|",
        f"| 飞轮自转惯量 J_s | {fw.inertia_spin_kg_m2:.4f} kg·m² |",
        f"| 目标角动量 h | {fw.angular_momentum:.0f} N·m·s |",
        f"| 等效转速 | {fw.speed_rpm:,.0f} r/min |",
        f"| 与 CAD 3000 r/min 的倍数 | {fw.speed_rpm / fw.cad_reference_speed_rpm:.2f}× |",
        f"| β=0° 时奇异值 | {cmg.singular_values(0.0, 0.0)[0]:.1f}, {cmg.singular_values(0.0, 0.0)[1]:.1f} N·m·s |",
        f"| β=90° 时秩 | {cmg.rank(0.0, math.pi / 2.0)} |",
        f"| 平稳机动最大 |τ_red| | {summary['maneuver']['max_tau_red_norm_N_m']:.1f} N·m |",
        f"| 完整模型与简化模型最大差值 | {summary['maneuver']['max_tau_diff_norm_N_m']:.2f} N·m |",
        f"| 完整/简化最大相对差值 | {100.0 * summary['maneuver']['max_tau_diff_norm_N_m'] / summary['maneuver']['max_tau_red_norm_N_m']:.4f} % |",
        "",
        "## 3. 图表与数据",
        "",
        "| 文件 | 用途 |",
        "|---|---|",
        "| `figures/01_flywheel_speed_vs_momentum.png` | 说明 3000 r/min 与目标 h=750 的矛盾，及方案 A 对应转速 |",
        "| `figures/02_roll_authority_map.png` | 横摇控制能力 abs(cosα·cosβ) 随 α、β 的分布；标出软/硬限位 |",
        "| `figures/03_singularity_and_output.png` | 奇异性（β=±90° 降秩）与单位 β̇ 输出力矩 |",
        "| `figures/04_maneuver_reduced_vs_full_torque.png` | 简化模型与完整模型的反作用力矩对比 |",
        "| `figures/05_validation_checks.png` | 解析式/矩阵与有限差分的数值自检 |",
        "| `data/flywheel_speed_momentum.csv` | 图 1 原始数据 |",
        "| `data/torque_map_grid.csv` | α-β 网格上的控制能力、奇异值、秩、力矩映射矩阵 |",
        "| `data/singular_values_vs_beta.csv` | 图 3 奇异值原始数据 |",
        "| `data/maneuver_time_series.csv` | 机动时域数据（角度、角速度、角加速度、简化/完整力矩） |",
        "| `tables/parameters.json` | 全部参数与派生量 |",
        "| `tables/validation_summary.json` / `.csv` | 数值自检误差 |",
        "| `tables/maneuver_summary.json` / `.csv` | 机动验证指标 |",
        "",
        "## 4. 复现与验证",
        "",
        "```powershell",
        "cd D:\\DGCMG-Ship-Roll-Stabilization",
        "python -m unittest discover -s tests -v",
        "python scripts/run_cmg_validation.py",
        "```",
        "",
        "模型约定、公式推导、适用边界见 `docs/cmg_model/CMG建模过程详解.md`。"
        "本阶段之后才进入 MWORKS/Sysplorer：按同一套参数和工况建立 CMG 组件，"
        "并把这组 Python 结果作为对照基准。",
    ]
    (out_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run DGCMG Python validation and export figures.")
    parser.add_argument(
        "--out",
        default=str(PROJECT_ROOT / "results" / "cmg_model"),
        help="output directory (default: results/cmg_model)",
    )
    args = parser.parse_args()
    out_dir = Path(args.out)
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "figures").mkdir(parents=True, exist_ok=True)
    (out_dir / "tables").mkdir(parents=True, exist_ok=True)

    _configure_chinese_font()
    cmg = DualFrameCMG()
    fw = cmg.params.flywheel

    errors = _finite_difference_errors(cmg)
    maneuver = _maneuver(cmg)
    maneuver_summary = {
        "duration_s": maneuver["duration"],
        "alpha_max_deg": maneuver["alpha_max_deg"],
        "beta_max_deg": maneuver["beta_max_deg"],
        "max_abs_alpha_dot_rad_s": maneuver["max_alpha_dot"],
        "max_abs_beta_dot_rad_s": maneuver["max_beta_dot"],
        "max_tau_red_norm_N_m": float(np.max(np.linalg.norm(maneuver["tau_red"], axis=1))),
        "max_tau_full_norm_N_m": float(np.max(np.linalg.norm(maneuver["tau_full"], axis=1))),
        "max_tau_diff_norm_N_m": float(np.max(np.linalg.norm(maneuver["diff"], axis=1))),
        "max_abs_tau_diff_component_N_m": float(np.max(np.abs(maneuver["diff"]))),
        "max_spin_momentum_norm_N_m_s": float(np.max(maneuver["H_norm"])),
    }
    summary = {
        "parameters": cmg.parameter_summary(),
        "derived": {
            "J_s_kg_m2": fw.inertia_spin_kg_m2,
            "J_t_kg_m2": fw.inertia_transverse_kg_m2,
            "J_rim_kg_m2": fw.mass_kg * fw.radius_m**2,
            "h_rim_at_cad_rpm_N_m_s": fw.mass_kg * fw.radius_m**2 * fw.cad_reference_speed_rpm * 2.0 * math.pi / 60.0,
            "omega_spin_rad_s": fw.omega_spin_rad_s,
            "speed_rpm": fw.speed_rpm,
            "speed_ratio_vs_cad": fw.speed_rpm / fw.cad_reference_speed_rpm,
            "singular_values_at_beta0": [float(x) for x in cmg.singular_values(0.0, 0.0)],
            "singular_values_at_beta90": [float(x) for x in cmg.singular_values(0.0, math.pi / 2.0)],
            "rank_at_beta90": cmg.rank(0.0, math.pi / 2.0),
            "roll_authority_at_zero_pose_N_m_s": cmg.roll_authority(0.0, 0.0),
            "torque_map_zero_pose": cmg.torque_map(0.0, 0.0).tolist(),
        },
        "validation_errors": errors,
        "maneuver": maneuver_summary,
    }
    _json_dump(out_dir / "tables" / "parameters.json", summary["parameters"])
    _json_dump(out_dir / "tables" / "model_summary.json", summary)
    _json_dump(out_dir / "tables" / "validation_errors.json", errors)
    _json_dump(out_dir / "tables" / "maneuver_summary.json", maneuver_summary)

    _write_csv(
        out_dir / "tables" / "validation_errors.csv",
        ["check", "max_abs_error", "unit"],
        [
            ["torque_map_columns_vs_reduced_torque", errors["torque_map_column_max_abs_err_N_m_s"], "N·m·s"],
            ["singular_values_analytic", errors["singular_value_analytic_max_abs_err_N_m_s"], "N·m·s"],
            ["full_reaction_torque_finite_difference", errors["full_reaction_torque_fd_max_abs_err_N_m"], "N·m"],
            ["reduced_reaction_torque_finite_difference", errors["reduced_reaction_torque_fd_max_abs_err_N_m"], "N·m"],
            ["rotation_matrix_orthogonality", errors["rotation_orthogonality_max_abs_err"], "1"],
        ],
    )
    _write_csv(
        out_dir / "tables" / "maneuver_summary.csv",
        ["metric", "value", "unit"],
        [
            ["duration", maneuver_summary["duration_s"], "s"],
            ["alpha_max", maneuver_summary["alpha_max_deg"], "deg"],
            ["beta_max", maneuver_summary["beta_max_deg"], "deg"],
            ["max_abs_alpha_dot", maneuver_summary["max_abs_alpha_dot_rad_s"], "rad/s"],
            ["max_abs_beta_dot", maneuver_summary["max_abs_beta_dot_rad_s"], "rad/s"],
            ["max_tau_red_norm", maneuver_summary["max_tau_red_norm_N_m"], "N·m"],
            ["max_tau_full_norm", maneuver_summary["max_tau_full_norm_N_m"], "N·m"],
            ["max_tau_diff_norm", maneuver_summary["max_tau_diff_norm_N_m"], "N·m"],
            ["max_abs_tau_diff_component", maneuver_summary["max_abs_tau_diff_component_N_m"], "N·m"],
            ["max_spin_momentum_norm", maneuver_summary["max_spin_momentum_norm_N_m_s"], "N·m·s"],
        ],
    )

    _plot_flywheel(out_dir, cmg)
    _plot_authority(out_dir, cmg)
    _plot_singularity(out_dir, cmg)
    _plot_maneuver(out_dir, cmg, maneuver)
    _plot_validation(out_dir, errors)
    _write_readme(out_dir, cmg, summary)

    print("CMG validation exported to:", out_dir)
    print("required speed rpm:", f"{fw.speed_rpm:.2f}")
    print("CAD h at 3000 rpm:", f"{fw.cad_reference_angular_momentum:.2f}")
    print("singular values at beta=0:", cmg.singular_values(0.0, 0.0))
    print("rank at beta=90:", cmg.rank(0.0, math.pi / 2.0))
    print("maneuver max |tau_red|:", f"{maneuver_summary['max_tau_red_norm_N_m']:.2f}")
    print("maneuver max diff:", f"{maneuver_summary['max_tau_diff_norm_N_m']:.4f}")
    for key, value in errors.items():
        print(f"{key}: {value:.3e}")


if __name__ == "__main__":
    main()
