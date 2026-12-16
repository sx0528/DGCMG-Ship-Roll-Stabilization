"""Report/PPT figures for PID, LQR and constrained torque allocation."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib import font_manager
import numpy as np

from models.controlled_coupled import ControlledCoupledResult


def _configure_chinese_font() -> None:
    candidates = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Source Han Sans SC"]
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in installed:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            break
    plt.rcParams["axes.unicode_minus"] = False


_configure_chinese_font()


def plot_roll_comparison(
    off: ControlledCoupledResult,
    pid: ControlledCoupledResult,
    lqr: ControlledCoupledResult,
    title: str,
    out_path: Path,
    note: str | None = None,
) -> Path:
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True, constrained_layout=True)
    ax = axes[0]
    ax.plot(off.t, np.degrees(off.phi), color="0.45", lw=1.2, label="CMG 关闭")
    ax.plot(pid.t, np.degrees(pid.phi), color="#d62728", lw=1.6, label="PID")
    ax.plot(lqr.t, np.degrees(lqr.phi), color="#1f77b4", lw=1.4, label="LQR")
    ax.axhline(0, color="0.35", lw=0.7)
    ax.set_ylabel("横摇角 φ (deg)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", ncol=3, fontsize=9)
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax = axes[1]
    ax.plot(pid.t, pid.torque_cmg, color="#d62728", lw=1.2, label="PID 实际 τ_cmg")
    ax.plot(lqr.t, lqr.torque_cmg, color="#1f77b4", lw=1.2, label="LQR 实际 τ_cmg")
    ax.axhline(0, color="0.35", lw=0.7)
    ax.set_xlabel("时间 t (s)")
    ax.set_ylabel("CMG 横摇力矩 (N·m)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", ncol=2, fontsize=9)
    if note:
        fig.supxlabel(note, fontsize=8.5, color="0.25")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_constraint_details(
    result: ControlledCoupledResult,
    title: str,
    out_path: Path,
    alpha_limit_deg: float = 60.0,
    rate_limit: float = 2.0,
) -> Path:
    fig, axes = plt.subplots(4, 1, figsize=(11, 11), sharex=True, constrained_layout=True)
    ax = axes[0]
    ax.plot(result.t, np.degrees(result.phi), color="#1f77b4", lw=1.3, label="横摇角 φ")
    ax.set_ylabel("φ (deg)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.legend(loc="upper right", fontsize=9)

    ax = axes[1]
    ax.plot(result.t, np.degrees(result.alpha), color="#2ca02c", lw=1.3, label="外框角 α")
    ax.axhline(alpha_limit_deg, color="0.35", ls="--", lw=1.0, label="机械限位 ±60°")
    ax.axhline(-alpha_limit_deg, color="0.35", ls="--", lw=1.0)
    ax.set_ylabel("α (deg)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)

    ax = axes[2]
    ax.plot(result.t, np.degrees(result.alpha_dot), color="#ff7f0e", lw=1.1, label="外框角速度 α_dot")
    ax.plot(result.t, np.degrees(result.beta_dot), color="0.55", lw=0.8, alpha=0.7, label="内框角速度 β_dot")
    ax.axhline(np.degrees(rate_limit), color="0.35", ls="--", lw=1.0, label="速率限幅 ±2 rad/s")
    ax.axhline(-np.degrees(rate_limit), color="0.35", ls="--", lw=1.0)
    ax.set_ylabel("角速度 (deg/s)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=8)

    ax = axes[3]
    ax.plot(result.t, result.tau_desired, color="#9467bd", lw=1.0, label="期望力矩 τ_des")
    ax.plot(result.t, result.torque_cmg, color="#d62728", lw=1.2, label="实际力矩 τ_cmg")
    ax.axhline(0, color="0.35", lw=0.7)
    ax.set_xlabel("时间 t (s)")
    ax.set_ylabel("力矩 (N·m)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)
    saturation = float(np.mean(result.torque_limited))
    fig.supxlabel(f"分配饱和占比 {saturation * 100:.1f}%", fontsize=8.5, color="0.25")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_summary_bars(rows: list[dict], out_path: Path) -> Path:
    labels = [row["plot_label"] for row in rows]
    values = [row["tail_max_abs_phi_deg"] for row in rows]
    colors = [{"off": "0.55", "PID": "#d62728", "LQR": "#1f77b4"}.get(row["controller"], "0.3") for row in rows]
    fig, ax = plt.subplots(figsize=(12, 5.2), constrained_layout=True)
    x = np.arange(len(labels))
    bars = ax.bar(x, values, color=colors, width=0.7)
    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.03, f"{val:.3f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8.5)
    ax.set_ylabel("后 40% 时间最大 |φ| (deg)")
    ax.set_title("基础减摇控制器：稳态横摇幅值对比", fontsize=13, fontweight="bold")
    ax.grid(True, axis="y", ls="--", alpha=0.3)
    ax.legend(
        handles=[
            Patch(facecolor="0.55", label="CMG 关闭"),
            Patch(facecolor="#d62728", label="PID"),
            Patch(facecolor="#1f77b4", label="LQR"),
        ],
        loc="upper right",
        fontsize=9,
    )
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_energy_balance(pid: ControlledCoupledResult, lqr: ControlledCoupledResult, title: str, out_path: Path) -> Path:
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True, constrained_layout=True)
    for ax, res, label in [(axes[0], pid, "PID"), (axes[1], lqr, "LQR")]:
        work = res.work_integral
        ax.plot(res.t, res.energy - res.energy[0], color="#1f77b4", lw=1.3, label=f"{label}: ΔE")
        ax.plot(res.t, work, color="#d62728", ls="--", lw=1.3, label=f"{label}: ∫P dt")
        ax.set_ylabel("机械能变化 (J)")
        ax.grid(True, ls="--", alpha=0.3)
        ax.legend(loc="upper right", fontsize=9)
    axes[0].set_title(title, fontsize=13, fontweight="bold")
    axes[1].set_xlabel("时间 t (s)")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path
