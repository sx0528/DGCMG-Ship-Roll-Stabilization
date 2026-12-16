"""Export MWORKS fault benches and compare with the Python FTT results."""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from scripts.export_mwoks_cmg import read_msr
from visualization.control_response import _configure_chinese_font

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "modelica_validation_fault"
RAW = OUT / "raw"
DATA = OUT / "data"
FIG = OUT / "figures"
PY_DATA = ROOT / "results" / "fault_tolerant" / "data"

CASES = {
    "Healthy": "healthy_ftt",
    "OuterStuckBase": "outer_stuck_base",
    "OuterStuckFTT": "outer_stuck_ftt",
    "SensorFrozenBase": "roll_sensor_frozen_base",
    "SensorFrozenFTT": "roll_sensor_frozen_ftt",
    "FlywheelDegradedBase": "flywheel_degraded_base",
    "FlywheelDegradedFTT": "flywheel_degraded_ftt",
    "InnerStuckFTT": "inner_stuck_ftt",
}
VARIABLES = ["phi", "omega", "alpha", "beta", "tau_des", "tau_cmg", "alpha_dot_act", "beta_dot_act", "h_actual", "phi_meas"]


def export_case(name: str) -> Path:
    msr = RAW / f"{name}_Result.msr"
    if not msr.exists():
        raise FileNotFoundError(msr)
    time, values = read_msr(msr)
    present = [v for v in VARIABLES if v in values]
    missing = [v for v in ("phi", "alpha", "beta", "tau_cmg") if v not in present]
    if missing:
        raise KeyError(f"{name} missing {missing}")
    DATA.mkdir(parents=True, exist_ok=True)
    out = DATA / f"{name}.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["time"] + present)
        for row in np.column_stack([time] + [values[v] for v in present]):
            w.writerow([f"{v:.12g}" for v in row])
    print(f"exported {out.name}: {len(time)} rows, {len(present)} vars")
    return out


def load_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open(encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    out: dict[str, np.ndarray] = {}
    for k in rows[0]:
        k = k.lstrip("\ufeff")
        try:
            out[k] = np.array([float(r[k]) for r in rows])
        except ValueError:
            continue
    return out


def compare_case(name: str, py_name: str) -> dict:
    mw = load_csv(DATA / f"{name}.csv")
    py = load_csv(PY_DATA / f"timeseries_{py_name}.csv")
    t = mw["time"]
    keep = np.concatenate(([True], np.diff(py["time_s"]) > 1e-12))

    def interp(col: str) -> np.ndarray:
        return np.interp(t, py["time_s"][keep], py[col][keep])

    pairs = {
        "phi_rad": (mw["phi"], np.radians(interp("phi_deg"))),
        "alpha_rad": (mw["alpha"], np.radians(interp("alpha_deg"))),
        "beta_rad": (mw["beta"], np.radians(interp("beta_deg"))),
        "tau_cmg_Nm": (mw["tau_cmg"], interp("tau_cmg_Nm")),
    }
    row = {"case": name, "python": py_name, "n": len(t)}
    for col, (a, b) in pairs.items():
        d = np.abs(a - b)
        row[f"max_abs_{col}"] = float(np.max(d))
        row[f"rms_abs_{col}"] = float(np.sqrt(np.mean(d ** 2)))
    return row


def plot_phi_row(ax, t, mw, py, key: str, label: str) -> None:
    keep = np.concatenate(([True], np.diff(py["time_s"]) > 1e-12))
    py_phi = np.interp(t, py["time_s"][keep], py["phi_deg"][keep])
    ax.plot(t, np.degrees(mw["phi"]), color="#1f77b4", lw=1.0, label="MWORKS", zorder=2)
    ax.plot(t, py_phi, "k--", lw=1.2, label="Python", zorder=3)
    ax.set_ylabel("φ (deg)")
    ax.set_title(label, fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7, loc="upper right")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in CASES:
        export_case(name)
    rows = [compare_case(name, py) for name, py in CASES.items()]
    with (OUT / "comparison.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(
            f"{r['case']}: max|dphi|={r['max_abs_phi_rad']:.3e} rad, "
            f"max|dalpha|={r['max_abs_alpha_rad']:.3e} rad, "
            f"max|dbeta|={r['max_abs_beta_rad']:.3e} rad, "
            f"max|dtau|={r['max_abs_tau_cmg_Nm']:.3e} N.m"
        )

    _configure_chinese_font()
    FIG.mkdir(parents=True, exist_ok=True)
    # One figure per representative FTT case (phi and torque)
    for name in ("Healthy", "OuterStuckFTT", "SensorFrozenFTT", "FlywheelDegradedFTT"):
        mw = load_csv(DATA / f"{name}.csv")
        py = load_csv(PY_DATA / f"timeseries_{CASES[name]}.csv")
        keep = np.concatenate(([True], np.diff(py["time_s"]) > 1e-12))
        fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
        t = mw["time"]
        axes[0].plot(t, np.degrees(mw["phi"]), color="#1f77b4", lw=1.0, label="MWORKS/Sysplorer")
        axes[0].plot(py["time_s"], py["phi_deg"], "k--", lw=1.2, label="Python")
        axes[0].set_ylabel("横摇角 φ (deg)")
        axes[0].set_title(f"{name}: MWORKS vs Python")
        axes[0].grid(True, alpha=0.3)
        axes[0].legend(fontsize=8)
        axes[1].plot(t, mw["tau_cmg"], color="#d62728", lw=1.0, label="MWORKS")
        axes[1].plot(py["time_s"], py["tau_cmg_Nm"], "k--", lw=1.2, label="Python")
        axes[1].set_ylabel("CMG 横摇力矩 (N·m)")
        axes[1].set_xlabel("时间 t (s)")
        axes[1].grid(True, alpha=0.3)
        axes[1].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(FIG / f"{name.lower()}_mwoks_vs_python.png", dpi=300)
        plt.close(fig)

    # Summary figure: max phi error for all cases
    labels = [r["case"] for r in rows]
    vals = [max(r["max_abs_phi_rad"], 1e-12) for r in rows]
    fig, ax = plt.subplots(figsize=(11, 4.6))
    ax.bar(range(len(labels)), vals, color="#1f77b4")
    ax.set_yscale("log")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("max |Δφ| (rad, log)")
    ax.set_title("故障工况 MWORKS 与 Python 的横摇角误差")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "phi_error_summary.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
