"""Consolidate simulation experiments for the stage report."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from visualization.coupled_response import _configure_chinese_font

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "simulation_analysis"
TAB = OUT / "tables"
FIG = OUT / "figures"
for p in (TAB, FIG):
    p.mkdir(parents=True, exist_ok=True)


def read_csv(path):
    with path.open(encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def main():
    _configure_chinese_font()
    control = read_csv(ROOT / "results" / "coupled_control" / "summary.csv")
    fault = read_csv(ROOT / "results" / "fault_tolerant" / "summary.csv")
    innov = json.loads((ROOT / "results" / "innovation_study" / "summary.json").read_text(encoding="utf-8"))
    validation_control = read_csv(ROOT / "results" / "modelica_validation_control" / "summary.csv")
    validation_fault = read_csv(ROOT / "results" / "modelica_validation_fault" / "comparison.csv")
    validation_coupled = read_csv(ROOT / "results" / "modelica_validation_coupled" / "summary.csv")
    validation_innov = read_csv(ROOT / "results" / "modelica_validation_innovation" / "summary.csv")

    # --- Figure 1: coupled control comparison ---------------------------
    labels, off, pid, lqr = [], [], [], []
    groups = [("regular", "1.0", "全尺寸"), ("regular", "0.001", "1:1000 缩比")]
    for scenario, scale, name in groups:
        rows = [r for r in control if r["scenario"] == scenario and f(r["inertia_scale"]) == float(scale)]
        by = {r["controller"]: r for r in rows}
        labels.append(name + " 规则波")
        off.append(f(by["off"]["tail_max_abs_phi_deg"]))
        pid.append(f(by["PID"]["tail_max_abs_phi_deg"]))
        lqr.append(f(by["LQR"]["tail_max_abs_phi_deg"]))
    x = np.arange(len(labels))
    width = 0.26
    fig, ax = plt.subplots(figsize=(10.5, 5.2), constrained_layout=True)
    ax.bar(x - width, off, width, label="CMG 关闭", color="#888888")
    ax.bar(x, pid, width, label="PID", color="#d62728")
    ax.bar(x + width, lqr, width, label="LQR", color="#1f77b4")
    ax.set_yscale("log")
    ax.set_ylim(0.05, 12.0)
    ax.set_xticks(x, labels)
    ax.set_ylabel("后 40% 时间最大 |φ| (deg，对数)")
    ax.set_title("船-CMG 耦合闭环：全尺寸与 1:1000 缩比对比", pad=12)
    ax.grid(True, axis="y", ls=":", alpha=0.4)
    ax.legend(ncol=3)
    for i, vals in enumerate(zip(off, pid, lqr)):
        for j, v in enumerate(vals):
            ax.text(i + (j - 1) * width, v * 1.08, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    fig.savefig(FIG / "01_coupled_control_comparison.png", dpi=300)
    plt.close(fig)

    # --- Figure 2: fault tolerance --------------------------------------
    order = [
        ("healthy_ftt", "健康", None),
        ("outer_stuck_base", "外框卡滞", "outer_stuck_ftt"),
        ("roll_sensor_frozen_base", "横摇传感器冻结", "roll_sensor_frozen_ftt"),
        ("flywheel_degraded_base", "飞轮 h 下降 45%", "flywheel_degraded_ftt"),
    ]
    base, ftt, names = [], [], []
    byf = {r["tag"]: r for r in fault}
    for tag, name, ftt_tag in order:
        names.append(name)
        if tag == "healthy_ftt":
            base.append(np.nan)
            ftt.append(f(byf[tag]["tail_max_abs_phi_deg"]))
        else:
            base.append(f(byf[tag]["tail_max_abs_phi_deg"]))
            ftt.append(f(byf[ftt_tag]["tail_max_abs_phi_deg"]))
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(10.5, 5.2), constrained_layout=True)
    ax.bar(x - 0.18, [0 if np.isnan(v) else v for v in base], 0.36, label="无 FTT", color="#777777")
    ax.bar(x + 0.18, ftt, 0.36, label="FTT（诊断 + 重构）", color="#d62728")
    ax.set_xticks(x, names)
    ax.set_ylabel("后 40% 时间最大 |φ| (deg)")
    ax.set_title("故障诊断与容错运行：尾段横摇对比")
    ax.grid(True, axis="y", ls=":", alpha=0.4)
    ax.legend()
    for i in range(len(names)):
        if np.isfinite(base[i]):
            ax.text(i - 0.18, base[i] + 0.03, f"{base[i]:.3f}", ha="center", fontsize=8)
        ax.text(i + 0.18, ftt[i] + 0.03, f"{ftt[i]:.3f}", ha="center", fontsize=8)
    fig.savefig(FIG / "02_fault_tolerance_summary.png", dpi=300)
    plt.close(fig)

    # --- Figure 3: MWORKS validation envelopes --------------------------
    # Max |Δφ| and max |Δτ| across each stage; values come from the
    # validation summary files (except CMG, which reports 4e-9 in README).
    stages = ["横摇基准", "CMG 本体", "耦合系统", "基础控制", "故障容错", "创新代表"]
    phi_err = [
        3.7e-7,
        np.nan,
        max(f(r["max_abs_diff_phi_rad"]) for r in validation_coupled),
        max(f(r["max_abs_diff_phi_rad"]) for r in validation_control),
        max(f(r["max_abs_phi_rad"]) for r in validation_fault),
        max(f(r["phi"]) for r in validation_innov),
    ]
    tau_err = [
        np.nan,
        4.0e-9,
        max(f(r["max_abs_diff_tau_cmg_Nm"]) for r in validation_coupled),
        max(f(r["max_abs_diff_tau_cmg_Nm"]) for r in validation_control),
        max(f(r["max_abs_tau_cmg_Nm"]) for r in validation_fault),
        max(f(r["tau"]) for r in validation_innov),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.8), constrained_layout=True)
    for ax, vals, title, unit in [
        (axes[0], phi_err, "最大横摇角偏差", "rad"),
        (axes[1], tau_err, "最大 CMG 力矩偏差", "N·m"),
    ]:
        xs = np.arange(len(stages))
        ax.bar(xs, np.nan_to_num(vals, nan=0.0), color="#1f77b4")
        ax.set_yscale("log")
        ax.set_xticks(xs, stages, rotation=25)
        ax.set_ylabel(f"max |Δ| ({unit}，对数)")
        ax.set_title(title)
        ax.grid(True, axis="y", ls=":", alpha=0.4)
        for xi, v in zip(xs, vals):
            if np.isfinite(v):
                ax.text(xi, v * 1.4, f"{v:.2g}", ha="center", fontsize=8)
            else:
                ax.text(xi, 1e-9, "n/a", ha="center", fontsize=8)
    fig.suptitle("MWORKS/Sysplorer 与 Python 的最大偏差（各阶段最坏工况）")
    fig.savefig(FIG / "03_mwoks_validation_envelope.png", dpi=300)
    plt.close(fig)

    # --- Experiment matrix table ---------------------------------------
    rows = []

    def add(group, experiment, setting, cases, metric, result, source):
        rows.append({
            "group": group,
            "experiment": experiment,
            "setting": setting,
            "cases": cases,
            "key_metric": metric,
            "key_result": result,
            "source": source,
        })

    add("E1", "一自由度横摇基准", "1200 t 全尺寸船", "自由衰减/规则波/不规则波/近共振", "尾段最大 |φ|",
        "1.666 / 2.605 / 2.814 / 12.726°", "results/ship_roll_baseline/")
    add("E2", "CMG 本体与力矩映射", "h=750 N·m·s", "机动/零姿态/奇异扫描", "最大数值偏差",
        "≤4e-9（CSV 舍入量级）", "results/modelica_validation_cmg/")
    add("E3", "船-CMG 耦合", "全尺寸 vs 1:1000 缩比", "自由衰减/规则波，CMG 开/关", "耦合模型一致性",
        "缩比规则波 tail 2.605°（关闭）", "results/coupled_ship_cmg/")
    add("E4", "基础控制与约束", "缩比船，h=750", "PID/LQR/MPC，全/缩比，自由/规则", "规则波缩比 tail",
        f"PID {f(next(r for r in control if r['case']=='regular_scaled_PID')['tail_max_abs_phi_deg']):.3f}°；LQR {f(next(r for r in control if r['case']=='regular_scaled_LQR')['tail_max_abs_phi_deg']):.3f}°", "results/coupled_control/")
    add("E5", "故障诊断与容错", "台架 1.2 t，h=79.2", "外框卡滞/传感器冻结/飞轮 h -45%", "FTT 相对无 FTT 的 tail 改善",
        "外框卡滞 3.163→3.057°；传感器 2.795→2.750°", "results/fault_tolerant/")
    add("E6", "创新参数与奇异性", "1:1000 缩比，h=79.2–2000", "周期 6–16 s，h 扫描，70 组初始角，49×73 奇异网格", "尾段最大横摇",
        "PID T=6–16 s ≤0.444°；固定内框 β=±90° 最差 3.157°，aware 0.155°", "results/innovation_study/")
    add("E7", "MWORKS 互校", "Sysplorer 2026b", "横摇/CMG/耦合/控制/故障/创新代表", "最大偏差",
        "各阶段见 validation_envelope", "results/modelica_validation_*/")
    add("E8", "MPC 对比", "缩比船，h=750", "T=8 s，PID/LQR/MPC，受约束分配", "tail max",
        "PID 0.1265°，LQR 0.8956°，MPC 0.0903°", "results/innovation_study/")
    with (TAB / "simulation_experiment_matrix.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # --- Validation summary table ---------------------------------------
    val_rows = [
        {"stage": "横摇基准", "model": "ShipRoll.mo", "cases": "FreeDecay/RegularWave/Resonant", "max_abs_phi_rad": 3.7e-7,
         "max_abs_tau_Nm": None, "note": "近共振 7.1e-3° 来自 11.647 vs Tn 取整", "file": "results/modelica_validation_shiproll/"},
        {"stage": "CMG 本体", "model": "CMG.mo", "cases": "Maneuver/ZeroPose/SingularitySweep", "max_abs_phi_rad": None,
         "max_abs_tau_Nm": 4.0e-9, "note": "CSV 12 位有效数字舍入", "file": "results/modelica_validation_cmg/"},
        {"stage": "船-CMG 耦合", "model": "CoupledShipCMG.mo", "cases": "4 工况，120 s", "max_abs_phi_rad": max(f(r["max_abs_diff_phi_rad"]) for r in validation_coupled),
         "max_abs_tau_Nm": max(f(r["max_abs_diff_tau_cmg_Nm"]) for r in validation_coupled), "note": "全尺寸/缩比、规则/自由衰减", "file": "results/modelica_validation_coupled/"},
        {"stage": "基础控制", "model": "CoupledShipCMGControl.mo", "cases": "8 工况，PID/LQR", "max_abs_phi_rad": max(f(r["max_abs_diff_phi_rad"]) for r in validation_control),
         "max_abs_tau_Nm": max(f(r["max_abs_diff_tau_cmg_Nm"]) for r in validation_control), "note": "含事件/限幅", "file": "results/modelica_validation_control/"},
        {"stage": "故障容错", "model": "CMGFaultTolerant.mo", "cases": "8 工况，含故障注入", "max_abs_phi_rad": max(f(r["max_abs_phi_rad"]) for r in validation_fault),
        "max_abs_tau_Nm": max(f(r["max_abs_tau_cmg_Nm"]) for r in validation_fault), "note": "事件时序/诊断阈值差异导致较大峰值", "file": "results/modelica_validation_fault/"},
        {"stage": "创新代表", "model": "CMGInnovationStudy.mo", "cases": "T=12/h=500/β0=90°", "max_abs_phi_rad": max(f(r["phi"]) for r in validation_innov),
         "max_abs_tau_Nm": max(f(r["tau"]) for r in validation_innov), "note": "仅三个代表工况，MPC/aware 未入 Modelica", "file": "results/modelica_validation_innovation/"},
    ]
    with (TAB / "mwoks_validation_summary.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(val_rows[0].keys()))
        writer.writeheader()
        writer.writerows(val_rows)

    print("wrote", TAB / "simulation_experiment_matrix.csv")
    print("wrote", TAB / "mwoks_validation_summary.csv")
    print("innovation summary", innov["controller_tail_max"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
