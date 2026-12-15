"""横摇响应绘图。"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

from simulation.parameters import ShipRollParameters


def _configure_chinese_font() -> None:
    """优先使用本机可用的中文字体，避免图中中文显示为方块。"""
    candidates = [
        "Microsoft YaHei",
        "SimHei",
        "SimSun",
        "Noto Sans CJK SC",
        "WenQuanYi Zen Hei",
    ]
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in installed:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            break
    plt.rcParams["axes.unicode_minus"] = False


def plot_roll_response(
    t: np.ndarray,
    phi_deg: np.ndarray,
    wave_elevation: np.ndarray | None,
    wave_moment: np.ndarray | None,
    case: str,
    params: ShipRollParameters,
    out_path: str | Path,
    title: str | None = None,
) -> Path:
    """绘制横摇角、波浪升高和波浪力矩时程曲线并保存 PNG。"""
    _configure_chinese_font()
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    t = np.asarray(t, dtype=float)
    phi_deg = np.asarray(phi_deg, dtype=float)
    has_wave = wave_elevation is not None and wave_moment is not None

    if has_wave:
        fig, axes = plt.subplots(
            3,
            1,
            figsize=(12, 8.5),
            sharex=True,
            gridspec_kw={"height_ratios": [2.0, 1.0, 1.0]},
            constrained_layout=True,
        )
        ax_roll, ax_wave, ax_moment = axes
    else:
        fig, ax_roll = plt.subplots(figsize=(12, 4.8), constrained_layout=True)
        ax_wave = ax_moment = None

    ax_roll.plot(t, phi_deg, color="#1f5fa8", linewidth=1.4, label="横摇角 φ")
    ax_roll.axhline(0.0, color="0.5", linewidth=0.6)
    ax_roll.set_ylabel("横摇角 φ (deg)")
    ax_roll.grid(True, alpha=0.3)
    ax_roll.legend(loc="upper right")
    if title:
        ax_roll.set_title(title, fontsize=13, fontweight="bold")

    info = (
        f"T_n = {params.natural_period:.2f} s\n"
        f"ζ = {params.damping_ratio:.3f}\n"
        f"GM = {params.gm:.2f} m"
    )
    ax_roll.text(
        0.01,
        0.97,
        info,
        transform=ax_roll.transAxes,
        va="top",
        ha="left",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "white", "edgecolor": "0.7", "alpha": 0.9},
    )

    if has_wave:
        ax_wave.plot(t, np.asarray(wave_elevation), color="#2a8c82", linewidth=1.2)
        ax_wave.axhline(0.0, color="0.5", linewidth=0.6)
        ax_wave.set_ylabel("波面升高 η (m)")
        ax_wave.grid(True, alpha=0.3)

        ax_moment.plot(t, np.asarray(wave_moment) / 1e3, color="#b5651d", linewidth=1.1)
        ax_moment.axhline(0.0, color="0.5", linewidth=0.6)
        ax_moment.set_ylabel("波浪力矩 M_w (kN·m)")
        ax_moment.set_xlabel("时间 t (s)")
        ax_moment.grid(True, alpha=0.3)
    else:
        ax_roll.set_xlabel("时间 t (s)")

    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path
