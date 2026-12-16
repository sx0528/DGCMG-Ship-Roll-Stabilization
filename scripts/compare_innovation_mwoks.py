"""Compare representative MWORKS innovation models against Python."""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from controllers.allocator import SingleCMGTorqueAllocator
from controllers.pid import PIDController
from scripts.export_mwoks_cmg import read_msr
from simulation.innovation import SingularityAwareAllocator
from scripts.innovation_study import make_cmg, run_case, write_csv
from visualization.coupled_response import _configure_chinese_font

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "modelica_validation_innovation"
RAW = OUT / "raw"
DATA = OUT / "data"
PY = OUT / "python_data"
FIG = OUT / "figures"
for p in (DATA, PY, FIG):
    p.mkdir(parents=True, exist_ok=True)

VARS = ["phi", "omega", "alpha", "beta", "tau_cmg", "wave.M"]


def save_py(tag, result):
    path = PY / f"{tag}.csv"
    table = np.column_stack([
        result.t, result.phi, result.phi_dot, result.alpha, result.beta,
        result.torque_cmg, result.wave_moment,
    ])
    np.savetxt(path, table, delimiter=",",
               header="time_s,phi_rad,omega_rad_s,alpha_rad,beta_rad,tau_cmg_Nm,wave_moment_Nm",
               comments="", fmt="%.12g")


def load_csv(path):
    with path.open(encoding="utf-8") as fh:
        r = csv.DictReader(fh)
        rows = list(r)
    return {k: np.array([float(x[k]) for x in rows]) for k in r.fieldnames}


def compare(tag, title):
    msr = RAW / f"{tag}_Result.msr"
    time, values = read_msr(msr)
    present = [v for v in VARS if v in values]
    data = np.column_stack([time] + [values[v] for v in present])
    with (DATA / f"{tag}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["time"] + present)
        for row in data:
            w.writerow([f"{v:.12g}" for v in row])
    py = load_csv(PY / f"{tag}.csv")
    keep = np.concatenate(([True], np.diff(py["time_s"]) > 1e-12))
    pairs = {
        "phi": (values["phi"], py["phi_rad"]),
        "alpha": (values["alpha"], py["alpha_rad"]),
        "beta": (values["beta"], py["beta_rad"]),
        "tau": (values["tau_cmg"], py["tau_cmg_Nm"]),
    }
    errs = {}
    for k, (mw, p) in pairs.items():
        p = np.interp(time, py["time_s"][keep], p[keep])
        errs[k] = float(np.max(np.abs(mw - p)))
    print(tag, " | ".join(f"max|d{d}|={v:.3e}" for d, v in errs.items()))

    fig, axes = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True, constrained_layout=True)
    axes[0].plot(time, np.degrees(values["phi"]), color="#1f77b4", lw=1.0, label="MWORKS/Sysplorer", zorder=2)
    axes[0].plot(py["time_s"], np.degrees(py["phi_rad"]), "k--", lw=1.2, label="Python", zorder=3)
    axes[0].set_ylabel("横摇角 φ (deg)")
    axes[0].set_title(title)
    axes[0].grid(True, ls=":", alpha=0.35)
    axes[0].legend(loc="upper right", ncol=2, fontsize=8)
    axes[1].plot(time, values["tau_cmg"], color="#d62728", lw=1.0, label="MWORKS/Sysplorer", zorder=2)
    axes[1].plot(py["time_s"], py["tau_cmg_Nm"], "k--", lw=1.2, label="Python", zorder=3)
    axes[1].set_ylabel("CMG 横摇力矩 (N·m)")
    axes[1].set_xlabel("时间 t (s)")
    axes[1].grid(True, ls=":", alpha=0.35)
    axes[1].legend(loc="upper right", ncol=2, fontsize=8)
    fig.savefig(FIG / f"{tag}_mwoks_vs_python.png", dpi=300)
    plt.close(fig)
    return {"case": tag, **errs}


def main():
    _configure_chinese_font()
    scaled = make_cmg(750.0)
    # T = 12 s
    res = run_case(cmg=scaled, period=12.0, controller=PIDController(),
                   allocator=SingularityAwareAllocator(cmg=scaled), t_end=120.0)
    save_py("ScaledT12PID", res)
    # h = 500 Nms
    h500 = make_cmg(500.0)
    res = run_case(cmg=h500, period=8.0, controller=PIDController(),
                   allocator=SingularityAwareAllocator(cmg=h500), t_end=120.0)
    save_py("ScaledH500PID", res)
    # initial beta=90 deg, fixed allocator
    res = run_case(cmg=scaled, period=8.0, controller=PIDController(), allocator=SingleCMGTorqueAllocator(cmg=scaled, tau_beta=1.0e9),
                   beta0_deg=90.0, t_end=120.0)
    save_py("ScaledBeta90FixedPID", res)
    rows = [
        compare("ScaledT12PID", "缩比船 T=12 s PID: MWORKS vs Python"),
        compare("ScaledH500PID", "缩比船 h=500 N·m·s PID: MWORKS vs Python"),
        compare("ScaledBeta90FixedPID", "缩比船 β0=90° 固定内框: MWORKS vs Python"),
    ]
    write_csv(OUT / "summary.csv", rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
