"""船体横摇—双框架 CMG 联合仿真的报告/PPT 图表。"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from scipy.integrate import cumulative_trapezoid

from models.coupled_system import CoupledSimulationResult


def _configure_chinese_font() -> None:
    """尽量选择本机可用的中文字体，避免中文显示成方框。"""
    candidates = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Source Han Sans SC"]
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in installed:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            break
    plt.rcParams["axes.unicode_minus"] = False


_configure_chinese_font()


def _deg(x: np.ndarray) -> np.ndarray:
    return np.degrees(x)


def plot_case_comparison(
    cases: list[tuple[str, CoupledSimulationResult, str]],
    title: str,
    out_path: Path,
    ylim: tuple[float, float] | None = None,
    note: str | None = None,
) -> Path:
    """同工况 CMG 开/关横摇曲线对比。cases: (label, result, color)。"""
    fig, ax = plt.subplots(figsize=(11, 4.8), constrained_layout=True)
    for label, result, color in cases:
        ax.plot(result.t, _deg(result.phi), color=color, lw=1.7, label=label)
    ax.axhline(0, color="0.35", lw=0.8)
    ax.set_xlabel("时间 t (s)")
    ax.set_ylabel("横摇角 φ (deg)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.set_title(title, fontsize=13, fontweight="bold")
    if ylim is not None:
        ax.set_ylim(*ylim)
    ax.legend(loc="upper right", fontsize=9)
    if note:
        fig.supxlabel(note, fontsize=8.5, color="0.25")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_scaled_control_states(
    off: CoupledSimulationResult,
    on: CoupledSimulationResult,
    out_path: Path,
) -> Path:
    """缩比算例闭环控制量：横摇、外框角、外框角速度、CMG 力矩。"""
    fig, axes = plt.subplots(4, 1, figsize=(11, 10), sharex=True, constrained_layout=True)
    ax = axes[0]
    ax.plot(off.t, _deg(off.phi), color="0.45", lw=1.2, label="CMG 关闭")
    ax.plot(on.t, _deg(on.phi), color="#d62728", lw=1.6, label="PD 控制")
    ax.set_ylabel("φ (deg)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_title("缩比船（1000× 低惯量/复原刚度）规则波 H=2 m, T=8 s 闭环响应", fontsize=13, fontweight="bold")

    ax = axes[1]
    ax.plot(on.t, _deg(on.alpha), color="#1f77b4", lw=1.5, label="外框角 α")
    ax.plot(on.t, _deg(on.alpha_des), color="#ff7f0e", lw=1.0, ls="--", label="期望角 α_des")
    ax.set_ylabel("α (deg)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)

    ax = axes[2]
    ax.plot(on.t, _deg(on.alpha_dot), color="#2ca02c", lw=1.2, label="外框角速度")
    ax.plot(on.t, _deg(on.beta_dot), color="#9467bd", lw=1.0, ls=":", label="内框角速度")
    ax.set_ylabel("角速度 (deg/s)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)

    ax = axes[3]
    ax.plot(on.t, on.torque_cmg, color="#8c564b", lw=1.2, label="CMG 横摇力矩 τ_x")
    ax.axhline(0, color="0.35", lw=0.8)
    ax.set_xlabel("时间 t (s)")
    ax.set_ylabel("τ_x (N·m)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)

    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_energy_balance(
    result_off: CoupledSimulationResult,
    result_on: CoupledSimulationResult,
    out_path: Path,
) -> Path:
    """自由衰减能量与功率平衡校核。"""
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), constrained_layout=True)
    ax = axes[0]
    ax.plot(result_off.t, result_off.energy, color="0.4", lw=1.4, label="CMG 关闭")
    ax.plot(result_on.t, result_on.energy, color="#d62728", lw=1.6, label="PD 控制")
    ax.set_ylabel("机械能 E (J)")
    ax.set_title("自由衰减（缩比船，初始横摇 5°）：机械能与能量平衡", fontsize=13, fontweight="bold")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)

    ax = axes[1]
    for result, color, label in [
        (result_off, "0.45", "关闭：ΔE"),
        (result_on, "#d62728", "PD：ΔE"),
    ]:
        work = cumulative_trapezoid(
            result.power_damping + result.power_cmg + result.power_wave,
            result.t,
            initial=0.0,
        )
        delta_e = result.energy - result.energy[0]
        ax.plot(result.t, delta_e, color=color, lw=1.5, label=label)
        ax.plot(result.t, work, color=color, lw=1.0, ls="--", label=label.replace("ΔE", "∫P dt"))
    ax.set_xlabel("时间 t (s)")
    ax.set_ylabel("能量变化 (J)")
    ax.grid(True, ls="--", alpha=0.3)
    ax.legend(loc="upper right", ncol=2, fontsize=8)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_summary_bars(summary_rows: list[dict], out_path: Path) -> Path:
    """规则波工况最大/后段横摇幅值汇总柱状图。"""
    rows = [r for r in summary_rows if r["wave_case"] == "regular"]
    labels = [r["label"].replace("规则波 ", "") for r in rows]
    x = np.arange(len(rows))
    width = 0.36
    max_vals = [r["max_abs_phi_deg"] for r in rows]
    tail_vals = [r["tail_max_abs_phi_deg"] for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5.2), constrained_layout=True)
    b1 = ax.bar(x - width / 2, max_vals, width, color="#1f77b4", label="全时段最大 |φ|")
    b2 = ax.bar(x + width / 2, tail_vals, width, color="#ff7f0e", label="后 40% 时间最大 |φ|")
    ax.set_ylabel("横摇角幅值 (deg)")
    ax.set_xticks(x, labels, rotation=15)
    ax.grid(True, axis="y", ls="--", alpha=0.3)
    ax.set_title("规则波 H=2 m, T=8 s：CMG 开/关与尺度对比", fontsize=13, fontweight="bold")
    ax.legend(loc="upper right", fontsize=9)
    for bars in (b1, b2):
        for bar in bars:
            ax.annotate(
                f"{bar.get_height():.3f}",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                ha="center",
                va="bottom",
                fontsize=8,
                xytext=(0, 2),
                textcoords="offset points",
            )
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path
