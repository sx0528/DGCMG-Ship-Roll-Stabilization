"""Export MWORKS Sysplorer CMG test results (*.msr, HDF5) to CSV.

The .msr file stores:
  * Variable Name Table / Variable Index Table (type + column index + sign)
  * Fixed Data Table (type 1, scalar parameters)
  * Continuous Data Table (type 3, time series)
  * Discrete Data Table (type 4, rank-like discrete outputs)

Run with normal Python (h5py required):
    python scripts/export_mwoks_cmg.py
"""
from __future__ import annotations

import csv
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "modelica_validation_cmg"
RAW = OUT / "raw"
DATA = OUT / "data"

SELECTION = {
    "ManeuverTest": [
        "alpha", "beta", "alpha_dot", "beta_dot", "alpha_ddot", "beta_ddot",
        "body.H[1]", "body.H[2]", "body.H[3]",
        "body.H_red[1]", "body.H_red[2]", "body.H_red[3]",
        "body.tau_red[1]", "body.tau_red[2]", "body.tau_red[3]",
        "body.tau_full[1]", "body.tau_full[2]", "body.tau_full[3]",
        "body.singular_values[1]", "body.singular_values[2]",
        "body.roll_authority", "body.h_eff", "body.speed_rpm",
    ],
    "ZeroPoseTest": [
        "body.H[1]", "body.H[2]", "body.H[3]",
        "body.H_red[1]", "body.H_red[2]", "body.H_red[3]",
        "body.tau_red[1]", "body.tau_red[2]", "body.tau_red[3]",
        "body.tau_full[1]", "body.tau_full[2]", "body.tau_full[3]",
        "body.tau_map[1,1]", "body.tau_map[1,2]",
        "body.tau_map[2,1]", "body.tau_map[2,2]",
        "body.tau_map[3,1]", "body.tau_map[3,2]",
        "body.singular_values[1]", "body.singular_values[2]",
        "body.roll_authority",
    ],
    "SingularitySweep": [
        "beta", "beta_dot",
        "body.tau_map[1,1]", "body.tau_map[1,2]",
        "body.tau_map[2,1]", "body.tau_map[2,2]",
        "body.tau_map[3,1]", "body.tau_map[3,2]",
        "body.singular_values[1]", "body.singular_values[2]",
        "body.roll_authority", "body.rank_value",
    ],
}


def read_msr(path: Path) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Return (time, {variable_name: array}) from one .msr file."""
    with h5py.File(path, "r") as f:
        raw = np.asarray(f["Variable Name Table"][()]).ravel().astype(np.uint8)
        names = raw.tobytes().rstrip(b"\x00").decode("utf-8", "replace").split("\x00")
        index = np.asarray(f["Variable Index Table"][()])
        has_continuous = "Continuous Data Table" in f
        continuous = (
            np.asarray(f["Continuous Data Table"][()])
            if has_continuous
            else np.empty((0, 0))
        )
        fixed = (
            np.asarray(f["Fixed Data Table"][()])[0]
            if "Fixed Data Table" in f
            else np.array([])
        )
        discrete = (
            np.asarray(f["Discrete Data Table"][()])
            if "Discrete Data Table" in f
            else np.empty((0, 0))
        )
        time = continuous[:, 0].copy() if has_continuous else np.array([0.0])
        values: dict[str, np.ndarray] = {}
        for i, name in enumerate(names):
            kind = int(index[1, i])
            col = int(index[2, i])
            sign = -1.0 if col < 0 else 1.0
            c = abs(col)
            if kind == 1:
                values[name] = np.full(time.size, sign * fixed[c - 1])
            elif kind == 3:
                values[name] = sign * continuous[:, c - 1]
            elif kind == 4 and discrete.size:
                t_d = discrete[:, 0]
                y_d = discrete[:, c - 1]
                if t_d.size == time.size and np.allclose(t_d, time):
                    values[name] = sign * y_d
                else:
                    values[name] = sign * np.interp(time, t_d, y_d)
        return time, values


def export(name: str) -> Path:
    msr = RAW / f"{name}_Result.msr"
    time, values = read_msr(msr)
    names = SELECTION[name]
    rows = np.column_stack([time] + [values[n] for n in names])
    out = DATA / f"{name}.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["time"] + names)
        for row in rows:
            writer.writerow([f"{v:.12g}" for v in row])
    print(f"exported {out} ({len(time)} rows, {len(names)} variables)")
    return out


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    for name in SELECTION:
        if not (RAW / f"{name}_Result.msr").exists():
            print(f"skip {name}: missing {RAW / f'{name}_Result.msr'}")
            continue
        export(name)


if __name__ == "__main__":
    main()
