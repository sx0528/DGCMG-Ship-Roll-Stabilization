"""Run the fault-diagnosis / fault-tolerant performance campaign.

All runs use the 1:1000 bench roll plant and the CAD-derived bench CMG.
The same fault is run twice for the three main faults: once with the
supervisor disabled (baseline) and once with the supervisor enabled (FTT).
"""
from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from simulation.fault_tolerant import (
    MODE_NAMES,
    FaultSpec,
    FaultTolerantConfig,
    simulate_fault_tolerant,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "fault_tolerant"
DATA = OUT / "data"
FIG = OUT / "figures"
DATA.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "axes.grid": True,
        "grid.alpha": 0.3,
    }
)

SCENARIOS = [
    ("healthy", FaultSpec(), None),
    ("outer_stuck", FaultSpec("outer_stuck", 6.0), "outer_stuck"),
    ("roll_sensor_frozen", FaultSpec("roll_sensor_frozen", 6.0), "roll_sensor_frozen"),
    ("flywheel_degraded", FaultSpec("flywheel_degraded", 6.0, 0.55), "flywheel_degraded"),
    ("inner_stuck", FaultSpec("inner_stuck", 0.2), "inner_stuck"),
]


def _run(name: str, fault: FaultSpec, ftt: bool, t_end: float = 60.0) -> dict:
    cfg = FaultTolerantConfig(t_end=t_end, use_ftt=ftt)
    result = simulate_fault_tolerant(fault, cfg)
    row = result.summary()
    row["tag"] = f"{name}_{'ftt' if ftt else 'base'}"
    return {"name": name, "ftt": ftt, "result": result, "row": row}


def _save_series(run: dict) -> None:
    r = run["result"]
    tag = run["row"]["tag"]
    path = DATA / f"timeseries_{tag}.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "time_s", "phi_deg", "phi_dot_deg_s", "phi_meas_deg", "phi_est_deg",
                "alpha_deg", "beta_deg", "tau_desired_Nm", "tau_cmg_Nm",
                "alpha_dot_rad_s", "beta_dot_rad_s", "wave_moment_Nm",
                "mode", "h_est_Nms", "res_alpha", "res_beta", "res_fw", "res_sensor",
            ]
        )
        for k in range(len(r.t)):
            w.writerow(
                [
                    f"{r.t[k]:.6f}", f"{np.degrees(r.phi[k]):.9f}",
                    f"{np.degrees(r.phi_dot[k]):.9f}", f"{np.degrees(r.phi_meas[k]):.9f}",
                    f"{np.degrees(r.phi_est[k]):.9f}", f"{np.degrees(r.alpha[k]):.9f}",
                    f"{np.degrees(r.beta[k]):.9f}", f"{r.tau_desired[k]:.9f}",
                    f"{r.tau_cmg[k]:.9f}", f"{r.alpha_dot[k]:.9f}", f"{r.beta_dot[k]:.9f}",
                    f"{r.wave_moment[k]:.9f}", MODE_NAMES[int(r.mode[k])], f"{r.h_est[k]:.6f}",
                    f"{r.residuals['alpha_rate'][k]:.9f}", f"{r.residuals['beta_rate'][k]:.9f}",
                    f"{r.residuals['flywheel_ratio'][k]:.9f}", f"{r.residuals['roll_sensor'][k]:.9f}",
                ]
            )


def _save_detection(run: dict) -> None:
    r = run["result"]
    tag = run["row"]["tag"]
    info = {
        "tag": tag,
        "fault": asdict(r.fault),
        "use_ftt": r.config.use_ftt,
        "detected": r.detected,
        "detection_time": r.detection_time,
        "summary": run["row"],
        "mode_names": {str(k): v for k, v in MODE_NAMES.items()},
    }
    (DATA / f"detection_{tag}.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _plot_pair(name: str, runs: dict[str, dict], title: str, fault_time: float) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True, constrained_layout=True)
    base, ftt = runs["base"], runs["ftt"]
    rb, rf = base["result"], ftt["result"]
    axes[0].plot(rb.t, np.degrees(rb.phi), color="#555", lw=1.4, label="无 FTT（故障后原控制）")
    axes[0].plot(rf.t, np.degrees(rf.phi), color="#d62728", lw=1.4, label="FTT（诊断 + 重构）")
    axes[0].axvline(fault_time, color="#1f77b4", ls="--", lw=1.2, label="故障注入")
    axes[0].set_ylabel("横摇角 φ (deg)")
    axes[0].set_title(title)
    axes[0].legend(loc="best", fontsize=8)

    axes[1].plot(rb.t, np.degrees(rb.alpha), color="#555", lw=1.0, ls="--", label="无 FTT：外框 α")
    axes[1].plot(rf.t, np.degrees(rf.alpha), color="#1f77b4", lw=1.2, label="FTT：外框 α")
    axes[1].plot(rf.t, np.degrees(rf.beta), color="#2ca02c", lw=1.2, label="FTT：内框 β")
    axes[1].set_ylabel("框架角 (deg)")
    axes[1].legend(loc="best", fontsize=8, ncol=2)

    axes[2].plot(rf.t, rf.tau_cmg, color="#ff7f0e", lw=1.2, label="FTT：CMG 横摇力矩")
    axes[2].plot(rb.t, rb.tau_cmg, color="#555", lw=0.9, alpha=0.65, label="无 FTT：CMG 横摇力矩")
    axes[2].set_ylabel("力矩 τ_cmg (N·m)")
    axes[2].set_xlabel("时间 t (s)")
    axes[2].legend(loc="best", fontsize=8, ncol=2)
    for ax in axes:
        ax.set_xlim(0, rf.t[-1])
    fig.savefig(FIG / f"{name}.png", dpi=300)
    plt.close(fig)


def _plot_modes(runs: list[dict]) -> None:
    names = [r["row"]["tag"] for r in runs]
    fig, ax = plt.subplots(figsize=(10, 0.7 * len(names) + 2.2), constrained_layout=True)
    for row, run in enumerate(runs):
        mode = run["result"].mode
        t = run["result"].t
        # draw blocks per contiguous mode segment
        start = 0
        for k in range(1, len(mode) + 1):
            if k == len(mode) or mode[k] != mode[start]:
                ax.broken_barh(
                    [(t[start], t[k - 1] - t[start] + (t[-1] - t[-2]))],
                    (row - 0.35, 0.7),
                    facecolors=plt.cm.tab10(int(mode[start]) % 10),
                    edgecolors="none",
                )
                start = k
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=9)
    ax.set_xlabel("时间 t (s)")
    ax.set_title("故障诊断与容错模式时间线")
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=plt.cm.tab10(k % 10)) for k in MODE_NAMES
    ]
    ax.legend(handles, [MODE_NAMES[k] for k in MODE_NAMES], loc="upper center", ncol=6, fontsize=8, bbox_to_anchor=(0.5, -0.25))
    ax.grid(False)
    fig.savefig(FIG / "06_mode_timeline.png", dpi=300)
    plt.close(fig)


def main() -> None:
    runs_by_name: dict[str, dict[str, dict]] = {}
    all_runs: list[dict] = []
    rows: list[dict] = []
    for name, fault, compare_kind in SCENARIOS:
        if compare_kind is None:
            run = _run(name, fault, True)
            runs_by_name[name] = {"ftt": run}
            all_runs.append(run)
            rows.append(run["row"])
            _save_series(run)
            _save_detection(run)
            continue
        for ftt in ((False, True) if name != "inner_stuck" else (True,)):
            run = _run(name, fault, ftt)
            runs_by_name.setdefault(name, {})["ftt" if ftt else "base"] = run
            all_runs.append(run)
            rows.append(run["row"])
            _save_series(run)
            _save_detection(run)

    # summary CSV
    keys = list(rows[0].keys())
    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    (OUT / "summary.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # pair plots for the three main faults
    _plot_pair("01_outer_stuck_compare", runs_by_name["outer_stuck"], "外框卡滞故障：横摇与框架响应", 6.0)
    _plot_pair("02_roll_sensor_frozen_compare", runs_by_name["roll_sensor_frozen"], "横摇角传感器冻结：横摇与框架响应", 6.0)
    _plot_pair("03_flywheel_degraded_compare", runs_by_name["flywheel_degraded"], "飞轮角动量下降（h=0.55h0）：横摇与框架响应", 6.0)

    # healthy
    r = runs_by_name["healthy"]["ftt"]["result"]
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, constrained_layout=True)
    axes[0].plot(r.t, np.degrees(r.phi), label="横摇角 φ")
    axes[0].set_ylabel("φ (deg)")
    axes[0].set_title("健康工况：FTT 监测不误报、内外框协调")
    axes[0].legend(loc="best")
    axes[1].plot(r.t, np.degrees(r.alpha), label="外框 α")
    axes[1].plot(r.t, np.degrees(r.beta), label="内框 β（启动自检后回零）")
    axes[1].set_ylabel("框架角 (deg)")
    axes[1].legend(loc="best", ncol=2)
    axes[2].plot(r.t, r.residuals["alpha_rate"], label="外框速度残差")
    axes[2].plot(r.t, r.residuals["beta_rate"], label="内框速度残差")
    axes[2].plot(r.t, r.residuals["flywheel_ratio"], label="飞轮 h 比值")
    axes[2].plot(r.t, r.residuals["roll_sensor"], label="横摇角/陀螺残差")
    axes[2].set_ylabel("残差")
    axes[2].set_xlabel("时间 t (s)")
    axes[2].legend(loc="best", ncol=2, fontsize=8)
    fig.savefig(FIG / "04_healthy_residuals.png", dpi=300)
    plt.close(fig)

    # detection figures (residual + mode)
    _plot_modes(all_runs)

    # performance bars for main faults: tail RMS, max abs phi, recovery metric
    names = ["outer_stuck", "roll_sensor_frozen", "flywheel_degraded"]
    labels = ["外框卡滞", "横摇角传感器冻结", "飞轮角动量下降 45%"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), constrained_layout=True)
    x = np.arange(len(names))
    w = 0.35
    tail_b = [runs_by_name[n]["base"]["row"]["tail_rms_phi_deg"] for n in names]
    tail_f = [runs_by_name[n]["ftt"]["row"]["tail_rms_phi_deg"] for n in names]
    max_b = [runs_by_name[n]["base"]["row"]["max_abs_phi_deg"] for n in names]
    max_f = [runs_by_name[n]["ftt"]["row"]["max_abs_phi_deg"] for n in names]
    axes[0].bar(x - w / 2, tail_b, w, label="无 FTT", color="#7f7f7f")
    axes[0].bar(x + w / 2, tail_f, w, label="FTT", color="#d62728")
    axes[0].set_xticks(x, labels)
    axes[0].set_ylabel("后 40% 时间 |φ| RMS (deg)")
    axes[0].set_title("故障后稳态横摇 RMS")
    axes[0].legend()
    for i, (b, f) in enumerate(zip(tail_b, tail_f)):
        axes[0].text(i - w / 2, b + 0.03, f"{b:.3f}", ha="center", fontsize=8)
        axes[0].text(i + w / 2, f + 0.03, f"{f:.3f}", ha="center", fontsize=8)
    axes[1].bar(x - w / 2, max_b, w, label="无 FTT", color="#7f7f7f")
    axes[1].bar(x + w / 2, max_f, w, label="FTT", color="#d62728")
    axes[1].set_xticks(x, labels)
    axes[1].set_ylabel("全过程 max |φ| (deg)")
    axes[1].set_title("全过程最大横摇角")
    axes[1].legend()
    for i, (b, f) in enumerate(zip(max_b, max_f)):
        axes[1].text(i - w / 2, b + 0.03, f"{b:.2f}", ha="center", fontsize=8)
        axes[1].text(i + w / 2, f + 0.03, f"{f:.2f}", ha="center", fontsize=8)
    fig.savefig(FIG / "05_performance_compare.png", dpi=300)
    plt.close(fig)

    # detection time bars
    fig, ax = plt.subplots(figsize=(8.5, 4.2), constrained_layout=True)
    det_names = ["outer_stuck", "roll_sensor_frozen", "flywheel_degraded", "inner_stuck"]
    det_labels = ["外框卡滞", "横摇角冻结", "飞轮 h 下降", "内框卡滞（启动自检）"]
    vals = []
    for n in det_names:
        run = runs_by_name[n]["ftt"]["result"]
        tdet = run.detection_time["primary"]
        vals.append(
            float(tdet - run.fault.start_time) if tdet is not None else float("nan")
        )
    ax.bar(range(len(vals)), vals, color=["#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd"])
    ax.set_xticks(range(len(vals)), det_labels)
    ax.set_ylabel("从故障注入到确认的时间 (s)")
    ax.set_title("故障诊断延迟（阈值 + 去抖确认）")
    for i, v in enumerate(vals):
        ax.text(i, v + 0.05, f"{v:.2f}", ha="center", fontsize=9)
    fig.savefig(FIG / "07_detection_time.png", dpi=300)
    plt.close(fig)

    print(f"rows: {len(rows)}")
    for row in rows:
        print(
            row["tag"],
            f"tail_rms={row['tail_rms_phi_deg']:.3f}",
            f"max={row['max_abs_phi_deg']:.3f}",
            f"det={row['detection_time_s']}",
        )


if __name__ == "__main__":
    main()
