"""Export MWORKS PID/LQR control results and compare with the Python design.

Run after the eight CoupledShipCMGControl benches have been simulated in
Sysplorer and their Result.msr files copied to
results/modelica_validation_control/raw/.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from scripts.export_mwoks_cmg import read_msr
from visualization.control_response import _configure_chinese_font

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "modelica_validation_control"
RAW = OUT / "raw"
DATA = OUT / "data"
FIG = OUT / "figures"
PY_DATA = ROOT / "results" / "coupled_control" / "data"

CASES = {
    "FullRegPID": ("regular_full_PID", "全尺寸船规则波 PID"),
    "FullRegLQR": ("regular_full_LQR", "全尺寸船规则波 LQR"),
    "ScaledRegPID": ("regular_scaled_PID", "缩比船规则波 PID"),
    "ScaledRegLQR": ("regular_scaled_LQR", "缩比船规则波 LQR"),
    "FullFreePID": ("free_decay_full_PID", "全尺寸船自由衰减 PID"),
    "FullFreeLQR": ("free_decay_full_LQR", "全尺寸船自由衰减 LQR"),
    "ScaledFreePID": ("free_decay_scaled_PID", "缩比船自由衰减 PID"),
    "ScaledFreeLQR": ("free_decay_scaled_LQR", "缩比船自由衰减 LQR"),
}

VARIABLES = [
    "phi", "omega", "alpha", "beta", "int_phi", "tau_des", "tau_cmg",
    "alpha_dot", "beta_dot", "wave.M",
]


def load_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    return {k: np.array([float(r[k]) for r in rows]) for k in reader.fieldnames}


def export_case(name: str) -> Path:
    msr = RAW / f"{name}_Result.msr"
    if not msr.exists():
        raise FileNotFoundError(msr)
    time, values = read_msr(msr)
    present = [v for v in VARIABLES if v in values]
    if "wave.M" not in present and name.endswith("PID") and "Free" in name:
        # Free-decay benches have no wave component; keep the CSV schema stable
        # by adding a zero column.
        present.append("wave.M")
        values["wave.M"] = np.zeros_like(time)
    missing = [v for v in ("phi", "omega", "alpha", "beta", "int_phi", "tau_des", "tau_cmg") if v not in present]
    if missing:
        raise KeyError(f"{name} missing MSR variables: {missing}")
    rows = np.column_stack([time] + [values[v] for v in present])
    DATA.mkdir(parents=True, exist_ok=True)
    out = DATA / f"{name}.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["time"] + present)
        for row in rows:
            writer.writerow([f"{v:.12g}" for v in row])
    print(f"exported {out.name}: {len(time)} rows, {len(present)} variables")
    return out


def compare_case(name: str, py_name: str, title: str) -> dict:
    mw = load_csv(DATA / f"{name}.csv")
    py = load_csv(PY_DATA / f"{py_name}.csv")
    t = mw["time"]
    py_t = py["time_s"]
    keep = np.concatenate(([True], np.diff(py_t) > 1e-12))

    def py_on_t(col: str) -> np.ndarray:
        return np.interp(t, py_t[keep], py[col][keep])

    cols = {
        "phi_rad": (mw["phi"], np.radians(py_on_t("phi_deg"))),
        "omega_rad_s": (mw["omega"], np.radians(py_on_t("phi_dot_deg_s"))),
        "alpha_rad": (mw["alpha"], np.radians(py_on_t("alpha_deg"))),
        "beta_rad": (mw["beta"], np.radians(py_on_t("beta_deg"))),
        "int_phi_rad_s": (mw["int_phi"], py_on_t("integral_phi_rad_s")),
        "tau_des_Nm": (mw["tau_des"], py_on_t("tau_desired_Nm")),
        "tau_cmg_Nm": (mw["tau_cmg"], py_on_t("torque_cmg_Nm")),
        "alpha_dot_rad_s": (mw["alpha_dot"], np.radians(py_on_t("alpha_dot_deg_s"))),
        "beta_dot_rad_s": (mw["beta_dot"], np.radians(py_on_t("beta_dot_deg_s"))),
    }
    if "wave.M" in mw and "wave_moment_Nm" in py:
        cols["wave_moment_Nm"] = (mw["wave.M"], py_on_t("wave_moment_Nm"))
    metrics = {
        "case": name,
        "python_case": py_name,
        "title": title,
        "rows": int(t.size),
        "t_end": float(t[-1]),
    }
    for key, (mw_value, py_value) in cols.items():
        diff = mw_value - py_value
        scale = max(float(np.max(np.abs(py_value))), 1e-12)
        metrics[f"max_abs_diff_{key}"] = float(np.max(np.abs(diff)))
        metrics[f"rms_diff_{key}"] = float(np.sqrt(np.mean(diff**2)))
        metrics[f"max_rel_diff_{key}"] = float(np.max(np.abs(diff)) / scale)
    metrics["max_abs_phi_deg_mw"] = float(np.degrees(np.max(np.abs(mw["phi"]))))
    metrics["max_abs_tau_mw"] = float(np.max(np.abs(mw["tau_cmg"])))
    return metrics


def plot_case(name: str, title: str, out: Path, panels: list[tuple[str, str]]) -> None:
    mw = load_csv(DATA / f"{name}.csv")
    py = load_csv(PY_DATA / f"{CASES[name][0]}.csv")
    t = mw["time"]
    fig, axes = plt.subplots(len(panels), 1, figsize=(11, 2.9 * len(panels)),
                             sharex=True, constrained_layout=True)
    if len(panels) == 1:
        axes = [axes]
    for ax, (key, ylabel) in zip(axes, panels):
        if key == "phi":
            ax.plot(t, np.degrees(mw["phi"]), color="#1f77b4", lw=1.0,
                    label="MWORKS/Sysplorer", zorder=2)
            ax.plot(py["time_s"], py["phi_deg"], "k--", lw=1.3,
                    label="Python 基线", zorder=3)
        elif key == "alpha":
            ax.plot(t, np.degrees(mw["alpha"]), color="#2ca02c", lw=1.0,
                    label="MWORKS/Sysplorer", zorder=2)
            ax.plot(py["time_s"], py["alpha_deg"], "k--", lw=1.3,
                    label="Python 基线", zorder=3)
        elif key == "tau":
            ax.plot(t, mw["tau_cmg"], color="#d62728", lw=1.0,
                    label="MWORKS/Sysplorer", zorder=2)
            ax.plot(py["time_s"], py["torque_cmg_Nm"], "k--", lw=1.3,
                    label="Python 基线", zorder=3)
        ax.set_ylabel(ylabel)
        ax.grid(True, ls=":", alpha=0.35)
    axes[0].set_title(title)
    axes[0].legend(loc="upper right", ncol=2, fontsize=8)
    axes[-1].set_xlabel("时间 t (s)")
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_free_scaled(out: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True, constrained_layout=True)
    for ax, ctrl in zip(axes, ("PID", "LQR")):
        name = f"ScaledFree{ctrl}"
        mw = load_csv(DATA / f"{name}.csv")
        py = load_csv(PY_DATA / f"{CASES[name][0]}.csv")
        ax.plot(mw["time"], np.degrees(mw["phi"]), color="#1f77b4", lw=1.0,
                label=f"MWORKS {ctrl}", zorder=2)
        ax.plot(py["time_s"], py["phi_deg"], "k--", lw=1.3,
                label=f"Python {ctrl}", zorder=3)
        ax.set_ylabel("横摇角 φ (deg)")
        ax.grid(True, ls=":", alpha=0.35)
        ax.legend(loc="upper right", ncol=2, fontsize=8)
        ax.set_title(f"缩比船自由衰减：{ctrl} 闭环", fontsize=10)
    axes[-1].set_xlabel("时间 t (s)")
    fig.suptitle("缩比船自由衰减：MWORKS vs Python", fontsize=12)
    fig.savefig(out, dpi=300)
    plt.close(fig)


def main() -> None:
    _configure_chinese_font()
    DATA.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    for name in CASES:
        export_case(name)
    metrics = [compare_case(name, py, title) for name, (py, title) in CASES.items()]
    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
        keys = list(metrics[0].keys())
        writer = csv.DictWriter(fh, fieldnames=keys)
        writer.writeheader()
        for row in metrics:
            writer.writerow(row)
    with (OUT / "summary.json").open("w", encoding="utf-8") as fh:
        json.dump({"cases": metrics, "variables": VARIABLES}, fh, ensure_ascii=False, indent=2)
    for row in metrics:
        print(
            f"{row['case']}: max|Δφ|={row['max_abs_diff_phi_rad']:.3e} rad, "
            f"max|Δα|={row['max_abs_diff_alpha_rad']:.3e} rad, "
            f"max|Δτ|={row['max_abs_diff_tau_cmg_Nm']:.3e} N.m"
        )
    plot_case("ScaledRegPID", "缩比船规则波 PID：MWORKS vs Python",
              FIG / "01_scaled_regular_pid_mwoks_vs_python.png",
              [("phi", "横摇角 φ (deg)"), ("alpha", "外框角 α (deg)"), ("tau", "CMG 横摇力矩 (N·m)")])
    plot_case("ScaledRegLQR", "缩比船规则波 LQR：MWORKS vs Python",
              FIG / "02_scaled_regular_lqr_mwoks_vs_python.png",
              [("phi", "横摇角 φ (deg)"), ("alpha", "外框角 α (deg)"), ("tau", "CMG 横摇力矩 (N·m)")])
    plot_free_scaled(FIG / "03_free_decay_scaled_mwoks_vs_python.png")
    # full-scale regular: both controllers overlap the uncontrolled response
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True, constrained_layout=True)
    off = load_csv(PY_DATA / "regular_full_off.csv")
    axes[0].plot(off["time_s"], off["phi_deg"], color="0.55", lw=1.0, label="Python CMG 关闭")
    for ctrl, color in (("PID", "#d62728"), ("LQR", "#1f77b4")):
        name = f"FullReg{ctrl}"
        mw = load_csv(DATA / f"{name}.csv")
        py = load_csv(PY_DATA / f"{CASES[name][0]}.csv")
        axes[0].plot(mw["time"], np.degrees(mw["phi"]), color=color, lw=0.9, label=f"MWORKS {ctrl}")
        axes[0].plot(py["time_s"], py["phi_deg"], "k--", lw=1.0, label=f"Python {ctrl}")
        axes[1].plot(mw["time"], mw["tau_cmg"], color=color, lw=0.8, label=f"MWORKS {ctrl}")
        axes[1].plot(py["time_s"], py["torque_cmg_Nm"], "k--", lw=0.9, label=f"Python {ctrl}")
    axes[0].set_ylabel("横摇角 φ (deg)")
    axes[1].set_ylabel("CMG 横摇力矩 (N·m)")
    axes[1].set_xlabel("时间 t (s)")
    for ax in axes:
        ax.grid(True, ls=":", alpha=0.35)
        ax.legend(loc="upper right", ncol=2, fontsize=7)
    fig.suptitle("全尺寸船规则波：PID/LQR 受限控制（单台 CMG）", fontsize=12)
    fig.savefig(FIG / "04_full_regular_control_mwoks_vs_python.png", dpi=300)
    plt.close(fig)

    labels = [CASES[n][1] for n in CASES]
    fig, ax = plt.subplots(figsize=(11, 4.6), constrained_layout=True)
    x = np.arange(len(labels))
    width = 0.25
    for i, (key, label, color) in enumerate([
        ("max_abs_diff_phi_rad", "max|Δφ| (rad)", "#1f77b4"),
        ("max_abs_diff_alpha_rad", "max|Δα| (rad)", "#2ca02c"),
        ("max_abs_diff_tau_cmg_Nm", "max|Δτ_cmg| (N·m)", "#d62728"),
    ]):
        values = [max(r[key], 1e-16) for r in metrics]
        ax.bar(x + (i - 1) * width, values, width, label=label, color=color)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("最大绝对误差（对数刻度）")
    ax.set_title("MWORKS vs Python：PID/LQR 控制器误差汇总")
    ax.grid(True, axis="y", ls=":", alpha=0.35)
    ax.legend(fontsize=8)
    fig.savefig(FIG / "05_error_summary.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
