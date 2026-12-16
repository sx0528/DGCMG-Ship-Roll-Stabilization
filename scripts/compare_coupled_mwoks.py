"""Export MWORKS coupled results and compare them with the Python baseline.

Run after the four CoupledShipCMG benches have been simulated in Sysplorer and
their Result.msr files copied to results/modelica_validation_coupled/raw/.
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
from visualization.coupled_response import _configure_chinese_font

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "modelica_validation_coupled"
RAW = OUT / "raw"
DATA = OUT / "data"
FIG = OUT / "figures"
PY_DATA = ROOT / "results" / "coupled_ship_cmg" / "data"

CASES = {
    "FullScaleRegularWave": ("regular_full_cmg_pd", "全尺寸 1200 t 规则波"),
    "ScaledRegularWave": ("regular_scaled_cmg_pd", "缩比 1.2 t 等效规则波"),
    "FullScaleFreeDecay": ("free_decay_full_cmg_pd", "全尺寸 1200 t 自由衰减"),
    "ScaledFreeDecay": ("free_decay_scaled_cmg_pd", "缩比 1.2 t 等效自由衰减"),
}

VARIABLES = [
    "phi", "omega", "alpha", "beta", "alpha_des", "alpha_dot", "beta_dot",
    "tau_cmg", "cmg.tau_red[1]", "wave.M",
]


def export_case(name: str) -> Path:
    msr = RAW / f"{name}_Result.msr"
    if not msr.exists():
        raise FileNotFoundError(msr)
    time, values = read_msr(msr)
    present = [v for v in VARIABLES if v in values]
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


def load_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    return {k: np.array([float(r[k]) for r in rows]) for k in reader.fieldnames}


def compare_case(name: str, py_name: str, title: str) -> dict:
    mw = load_csv(DATA / f"{name}.csv")
    py = load_csv(PY_DATA / f"{py_name}.csv")
    t = mw["time"]
    cols = {
        "phi_rad": (mw["phi"], np.radians(py["phi_deg"])),
        "omega_rad_s": (mw["omega"], np.radians(py["phi_dot_deg_s"])),
        "alpha_rad": (mw["alpha"], np.radians(py["alpha_deg"])),
        "beta_rad": (mw["beta"], np.radians(py["beta_deg"])),
        "alpha_dot_rad_s": (mw["alpha_dot"], np.radians(py["alpha_dot_deg_s"])),
        "beta_dot_rad_s": (mw["beta_dot"], np.radians(py["beta_dot_deg_s"])),
        "tau_cmg_Nm": (mw["tau_cmg"], py["torque_cmg_Nm"]),
    }
    if "wave.M" in mw:
        cols["wave_moment_Nm"] = (mw["wave.M"], py["wave_moment_Nm"])
    metrics = {
        "case": name,
        "python_case": py_name,
        "title": title,
        "rows": int(t.size),
        "t_end": float(t[-1]),
    }
    # Python output may contain duplicate sample times at output-grid boundaries.
    # Keep the first sample of each distinct time so linear interpolation is monotone.
    py_t = py["time_s"]
    keep = np.concatenate(([True], np.diff(py_t) > 1e-12))
    py_on_t = {
        key: np.interp(t, py_t[keep], value[keep])
        for key, (_, value) in cols.items()
    }
    for key, (mw_value, _) in cols.items():
        diff = mw_value - py_on_t[key]
        scale = max(float(np.max(np.abs(py_on_t[key]))), 1e-12)
        metrics[f"max_abs_diff_{key}"] = float(np.max(np.abs(diff)))
        metrics[f"rms_diff_{key}"] = float(np.sqrt(np.mean(diff**2)))
        metrics[f"max_rel_diff_{key}"] = float(np.max(np.abs(diff)) / scale)
    metrics["max_abs_phi_deg_mw"] = float(np.degrees(np.max(np.abs(mw["phi"]))))
    metrics["max_abs_phi_deg_py"] = float(np.degrees(np.max(np.abs(np.radians(py["phi_deg"])))))
    metrics["max_abs_tau_mw"] = float(np.max(np.abs(mw["tau_cmg"])))
    return metrics


def plot_regular(name: str, title: str, out: Path) -> None:
    mw = load_csv(DATA / f"{name}.csv")
    py = load_csv(PY_DATA / f"{CASES[name][0]}.csv")
    t = mw["time"]
    py_phi = np.degrees(np.radians(py["phi_deg"]))
    py_tau = py["torque_cmg_Nm"]
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True,
                             constrained_layout=True)
    axes[0].plot(t, np.degrees(mw["phi"]), color="#1f77b4", lw=1.0, label="MWORKS/Sysplorer", zorder=2)
    axes[0].plot(py["time_s"], py_phi, "k--", lw=1.3, label="Python 基线", zorder=3)
    axes[0].set_ylabel("横摇角 φ (deg)")
    axes[0].set_title(title)
    axes[0].grid(True, ls=":", alpha=0.35)
    axes[0].legend(loc="upper right", ncol=2, fontsize=8)
    axes[1].plot(t, mw["tau_cmg"], color="#d62728", lw=1.0, label="MWORKS/Sysplorer", zorder=2)
    axes[1].plot(py["time_s"], py_tau, "k--", lw=1.3, label="Python 基线", zorder=3)
    axes[1].set_ylabel("CMG 横摇力矩 (N·m)")
    axes[1].set_xlabel("时间 t (s)")
    axes[1].grid(True, ls=":", alpha=0.35)
    axes[1].legend(loc="upper right", ncol=2, fontsize=8)
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_states(name: str, title: str, out: Path) -> None:
    mw = load_csv(DATA / f"{name}.csv")
    py = load_csv(PY_DATA / f"{CASES[name][0]}.csv")
    t = mw["time"]
    fig, axes = plt.subplots(4, 1, figsize=(11, 8.4), sharex=True,
                             constrained_layout=True)
    panels = [
        ("phi", "横摇角 φ (deg)", np.degrees, lambda d: np.radians(d["phi_deg"])),
        ("alpha", "外框角 α (deg)", np.degrees, lambda d: np.radians(d["alpha_deg"])),
        ("alpha_dot", "外框角速度 (deg/s)", np.degrees, lambda d: np.radians(d["alpha_dot_deg_s"])),
        ("tau_cmg", "CMG 横摇力矩 (N·m)", lambda x: x, lambda d: d["torque_cmg_Nm"]),
    ]
    for ax, (col, ylabel, mw_scale, py_value) in zip(axes, panels):
        py_series = py_value(py)
        if col != "tau_cmg":
            py_series = np.degrees(py_series)
        ax.plot(t, mw_scale(mw[col]), color="#1f77b4", lw=1.0, label="MWORKS/Sysplorer", zorder=2)
        ax.plot(py["time_s"], py_series, "k--", lw=1.2, label="Python 基线", zorder=3)
        ax.set_ylabel(ylabel)
        ax.grid(True, ls=":", alpha=0.35)
    axes[0].set_title(title)
    axes[0].legend(loc="upper right", ncol=2, fontsize=8)
    axes[-1].set_xlabel("时间 t (s)")
    fig.savefig(out, dpi=300)
    plt.close(fig)


def main() -> None:
    _configure_chinese_font()
    OUT.mkdir(parents=True, exist_ok=True)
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

    plot_regular("FullScaleRegularWave", "全尺寸船规则波：耦合闭环 MWORKS vs Python",
                 FIG / "01_full_regular_phi_tau.png")
    plot_regular("ScaledRegularWave", "缩比船规则波：耦合闭环 MWORKS vs Python",
                 FIG / "02_scaled_regular_phi_tau.png")
    plot_states("ScaledRegularWave", "缩比船规则波：状态与控制量 MWORKS vs Python",
                FIG / "03_scaled_regular_states.png")
    plot_states("ScaledFreeDecay", "缩比船自由衰减：状态与控制量 MWORKS vs Python",
                FIG / "04_scaled_free_decay_states.png")

    # error bar summary
    fig, ax = plt.subplots(figsize=(10, 4.4), constrained_layout=True)
    labels = [CASES[name][1] for name in CASES]
    vars_to_show = [
        ("max_abs_diff_phi_rad", "|Δφ|max (rad)"),
        ("max_abs_diff_alpha_rad", "|Δα|max (rad)"),
        ("max_abs_diff_tau_cmg_Nm", "|Δτ|max (N·m)"),
    ]
    x = np.arange(len(labels))
    w = 0.26
    for j, (key, label) in enumerate(vars_to_show):
        vals = [m[key] for m in metrics]
        ax.bar(x + (j - 1) * w, vals, width=w, label=label)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=0, fontsize=8)
    ax.set_ylabel("最大绝对误差（对数坐标）")
    ax.set_title("MWORKS vs Python：四个耦合算例的时域误差")
    ax.grid(True, axis="y", ls=":", alpha=0.4)
    ax.legend(fontsize=8)
    fig.savefig(FIG / "05_validation_error_summary.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
