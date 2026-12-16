"""Compare the MWORKS/Sysplorer ShipRoll outputs with the Python baseline.

Reads the three Sysplorer CSV exports from ``archive/legacy_ship_roll/results_data`` and the matching
Python baseline CSVs from ``results/ship_roll_baseline/data``, then writes
report-ready comparison figures and a validation summary table to
``results/modelica_validation_shiproll``.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_ROOT = PROJECT_ROOT / "results" / "modelica_validation_shiproll"
FIG_ROOT = OUT_ROOT / "figures"
TABLE_ROOT = OUT_ROOT / "tables"

CASES = [
    {
        "id": "01",
        "slug": "free_decay_phi0-5deg",
        "name": "自由衰减（初始横摇 5°）",
        "mwoks": "FreeDecayTest.csv",
        "python": "01_free_decay_phi0-5deg_timeseries.csv",
        "has_wave": False,
        "t_end": 60.0,
    },
    {
        "id": "02",
        "slug": "regular_wave_H2m_T8s",
        "name": "规则波（H = 2.0 m，T = 8.0 s）",
        "mwoks": "RegularWaveTest.csv",
        "python": "02_regular_wave_H2m_T8s_timeseries.csv",
        "has_wave": True,
        "t_end": 120.0,
    },
    {
        "id": "04",
        "slug": "resonant_wave_H2m_Tn11p65s",
        "name": "近共振规则波（H = 2.0 m，T ≈ 11.647 s）",
        "mwoks": "RegularWaveResonantTest.csv",
        "python": "04_resonant_wave_H2m_Tn11p65s_timeseries.csv",
        "has_wave": True,
        "t_end": 240.0,
    },
]


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _values(rows: list[dict[str, str]], key: str) -> list[float]:
    return [float(row[key]) for row in rows]


def _stats(values: list[float], tail_start: int) -> tuple[float, float, float, float]:
    overall_max = max(abs(v) for v in values)
    overall_rms = math.sqrt(sum(v * v for v in values) / len(values))
    tail = values[tail_start:]
    tail_max = max(abs(v) for v in tail)
    tail_rms = math.sqrt(sum(v * v for v in tail) / len(tail))
    return overall_max, overall_rms, tail_max, tail_rms


def _configure_chinese_font() -> None:
    import sys

    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    from visualization.roll_response import _configure_chinese_font as configure

    configure()


def _plot_case(
    case: dict,
    t: list[float],
    phi_mw: list[float],
    phi_py: list[float],
    omega_mw: list[float],
    omega_py: list[float],
    eta_mw: list[float] | None,
    eta_py: list[float] | None,
    moment_mw: list[float] | None,
    moment_py: list[float] | None,
    tail_start_s: float,
    max_phi_diff: float,
    max_omega_diff: float,
    out_path: Path,
) -> None:
    _configure_chinese_font()
    has_wave = case["has_wave"]
    if has_wave:
        fig, axes = plt.subplots(
            3,
            1,
            figsize=(12, 8.4),
            sharex=True,
            gridspec_kw={"height_ratios": [2.0, 1.0, 1.0]},
            constrained_layout=True,
        )
        ax_phi, ax_eta, ax_moment = axes
    else:
        fig, axes = plt.subplots(
            2,
            1,
            figsize=(12, 6.4),
            sharex=True,
            gridspec_kw={"height_ratios": [2.0, 1.0]},
            constrained_layout=True,
        )
        ax_phi, ax_omega = axes

    mw_style = dict(color="#1f5fa8", linewidth=1.25, label="MWORKS/Sysplorer")
    py_style = dict(color="#d9822b", linewidth=1.5, linestyle="--", label="Python 基线")

    ax_phi.plot(t, phi_mw, **mw_style)
    ax_phi.plot(t, phi_py, **py_style)
    ax_phi.axhline(0.0, color="0.55", linewidth=0.5)
    ax_phi.axvline(tail_start_s, color="0.45", linewidth=0.8, linestyle=":")
    ax_phi.set_ylabel("横摇角 φ (deg)")
    ax_phi.grid(True, alpha=0.3)
    ax_phi.legend(loc="upper right", ncol=2, fontsize=9)
    title = f"MWORKS vs Python：{case['name']}"
    if has_wave:
        title += (
            f"\n最大 |φ| = {max(abs(v) for v in phi_mw):.3f}°，"
            f"后段最大 |φ| = {max(abs(v) for v in phi_mw[int(tail_start_s / (t[1] - t[0])):]):.3f}°，"
            f"max |Δφ| = {max_phi_diff:.2e}°"
        )
    else:
        title += f"\n最大 |φ| = {max(abs(v) for v in phi_mw):.3f}°，max |Δφ| = {max_phi_diff:.2e}°"
    ax_phi.set_title(title, fontsize=11.5, fontweight="bold")

    if has_wave:
        ax_eta.plot(t, eta_mw, **mw_style)
        ax_eta.plot(t, eta_py, **py_style)
        ax_eta.set_ylabel("波面升高 η (m)")
        ax_eta.grid(True, alpha=0.3)

        ax_moment.plot(t, [v / 1000.0 for v in moment_mw], **mw_style)
        ax_moment.plot(t, [v / 1000.0 for v in moment_py], **py_style)
        ax_moment.set_ylabel("波浪力矩 M (kN·m)")
        ax_moment.set_xlabel("时间 t (s)")
        ax_moment.grid(True, alpha=0.3)
    else:
        ax_omega.plot(t, omega_mw, **mw_style)
        ax_omega.plot(t, omega_py, **py_style)
        ax_omega.set_ylabel("横摇角速度 ω (deg/s)")
        ax_omega.set_xlabel("时间 t (s)")
        ax_omega.grid(True, alpha=0.3)
        ax_omega.text(
            0.01,
            0.92,
            f"max |Δω| = {max_omega_diff:.2e} deg/s",
            transform=ax_omega.transAxes,
            fontsize=8.5,
        )

    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def main() -> None:
    FIG_ROOT.mkdir(parents=True, exist_ok=True)
    TABLE_ROOT.mkdir(parents=True, exist_ok=True)
    summary_rows: list[dict[str, object]] = []

    for case in CASES:
        mw_path = PROJECT_ROOT / "archive" / "legacy_ship_roll" / "results_data" / case["mwoks"]
        py_path = (
            PROJECT_ROOT / "results" / "ship_roll_baseline" / "data" / case["python"]
        )
        mw_rows = _read_rows(mw_path)
        py_rows = _read_rows(py_path)

        t = _values(mw_rows, "Time(s)")
        t_py = _values(py_rows, "time_s")
        if len(t) != len(t_py):
            raise ValueError(f"{case['id']}: sample count differs ({len(t)} vs {len(t_py)})")
        if max(abs(a - b) for a, b in zip(t, t_py)) > 1e-6:
            raise ValueError(f"{case['id']}: time grid differs")

        phi_mw = _values(mw_rows, "body.phi_deg")
        phi_py = _values(py_rows, "roll_deg")
        omega_mw = _values(mw_rows, "body.omega_deg")
        omega_py = _values(py_rows, "roll_rate_deg_s")
        tail_start_s = 0.6 * case["t_end"]
        tail_start = int(round(tail_start_s / (t[1] - t[0])))

        max_phi, rms_phi, tail_max, tail_rms = _stats(phi_mw, tail_start)
        max_omega, _, _, _ = _stats(omega_mw, tail_start)
        max_phi_diff = max(abs(a - b) for a, b in zip(phi_mw, phi_py))
        rmse_phi = math.sqrt(
            sum((a - b) ** 2 for a, b in zip(phi_mw, phi_py)) / len(phi_mw)
        )
        max_omega_diff = max(abs(a - b) for a, b in zip(omega_mw, omega_py))

        eta_mw = eta_py = moment_mw = moment_py = None
        max_eta = max_moment = max_moment_diff = None
        if case["has_wave"]:
            eta_mw = _values(mw_rows, "wave.eta")
            eta_py = _values(py_rows, "wave_elevation_m")
            moment_mw = _values(mw_rows, "body.M_wave")
            moment_py = _values(py_rows, "wave_moment_Nm")
            max_eta = max(abs(v) for v in eta_mw)
            max_moment = max(abs(v) for v in moment_mw)
            max_moment_diff = max(abs(a - b) for a, b in zip(moment_mw, moment_py))

        fig_name = f"{case['id']}_{case['slug']}_mwoks_vs_python.png"
        _plot_case(
            case,
            t,
            phi_mw,
            phi_py,
            omega_mw,
            omega_py,
            eta_mw,
            eta_py,
            moment_mw,
            moment_py,
            tail_start_s,
            max_phi_diff,
            max_omega_diff,
            FIG_ROOT / fig_name,
        )

        passed = (
            max_phi_diff <= 0.05
            and abs(tail_max - _stats(phi_py, tail_start)[2]) <= 0.05
        )
        summary_rows.append(
            {
                "case_id": case["id"],
                "case_name": case["name"],
                "mwoks_csv": f"archive/legacy_ship_roll/results_data/{case['mwoks']}",
                "python_csv": f"results/ship_roll_baseline/data/{case['python']}",
                "t_end_s": case["t_end"],
                "dt_s": round(t[1] - t[0], 6),
                "n_samples": len(t),
                "tail_window_start_s": tail_start_s,
                "max_abs_phi_deg": round(max_phi, 6),
                "tail_max_abs_phi_deg": round(tail_max, 6),
                "rms_phi_deg": round(rms_phi, 6),
                "tail_rms_phi_deg": round(tail_rms, 6),
                "max_abs_omega_deg_s": round(max_omega, 6),
                "py_tail_max_abs_phi_deg": round(_stats(phi_py, tail_start)[2], 6),
                "max_abs_phi_diff_deg": float(f"{max_phi_diff:.6g}"),
                "rmse_phi_deg": float(f"{rmse_phi:.6g}"),
                "max_abs_omega_diff_deg_s": float(f"{max_omega_diff:.6g}"),
                "max_abs_wave_elevation_m": None if max_eta is None else round(max_eta, 6),
                "max_abs_wave_moment_Nm": None if max_moment is None else round(max_moment, 2),
                "max_abs_wave_moment_diff_Nm": None
                if max_moment_diff is None
                else round(max_moment_diff, 3),
                "status": "PASS" if passed else "FAIL",
                "figure": f"figures/{fig_name}",
            }
        )
        print(
            f"[{case['id']}] {case['slug']}: max|φ|={max_phi:.6f} deg, "
            f"tail={tail_max:.6f} deg, max|Δφ|={max_phi_diff:.3e} deg -> "
            f"{'PASS' if passed else 'FAIL'}"
        )

    fieldnames: list[str] = []
    for row in summary_rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    summary_path = TABLE_ROOT / "mwoks_vs_python_summary.csv"
    with summary_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"summary: {summary_path}")
    print(f"figures: {FIG_ROOT}")


if __name__ == "__main__":
    main()
