# -*- coding: utf-8 -*-
"""Mechanical baseline calculations, BOM and design charts for the CMG bench.

Run: python -m scripts.mechanical_design
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from visualization.control_response import _configure_chinese_font

ROOT = Path(__file__).resolve().parents[1]
MECH = ROOT / "hardware" / "mech"
BOM = ROOT / "hardware" / "bom"
OUT = ROOT / "results" / "mechanical_design"

DENSITY_STEEL = 7850.0
DENSITY_AL = 2700.0


def disc_props(od_mm: float, thickness_mm: float, density: float) -> tuple[float, float]:
    r = od_mm / 2000.0
    t = thickness_mm / 1000.0
    mass = math.pi * r * r * t * density
    inertia = 0.5 * mass * r * r
    return mass, inertia


def ring_props(od_mm: float, id_mm: float, length_mm: float, density: float) -> tuple[float, float]:
    ro = od_mm / 2000.0
    ri = id_mm / 2000.0
    length = length_mm / 1000.0
    mass = math.pi * (ro * ro - ri * ri) * length * density
    inertia = 0.5 * mass * (ro * ro + ri * ri)
    return mass, inertia


def box_mass(x_mm: float, y_mm: float, z_mm: float, density: float) -> float:
    return x_mm * y_mm * z_mm * 1e-9 * density


def calc() -> dict:
    # Flywheel: 40Cr solid disc + hub, bench configuration.
    m_disc, j_disc = disc_props(300.0, 40.0, DENSITY_STEEL)
    m_hub, j_hub = ring_props(80.0, 40.0, 80.0, DENSITY_STEEL)
    m_fly = m_disc + m_hub
    j_fly = j_disc + j_hub
    n_rpm = 3000.0
    omega = 2.0 * math.pi * n_rpm / 60.0
    h_bench = j_fly * omega
    e_fly = 0.5 * j_fly * omega * omega
    v_rim = omega * 0.15
    hoop_stress = DENSITY_STEEL * v_rim * v_rim / 1e6

    # Frame masses.
    m_outer = (
        2 * box_mass(320.0, 348.0, 20.0, DENSITY_AL)
        + 2 * box_mass(400.0, 320.0, 20.0, DENSITY_AL)
    )
    m_inner = (
        2 * box_mass(190.0, 230.0, 20.0, DENSITY_AL)
        + 2 * box_mass(310.0, 20.0, 80.0, DENSITY_AL)
    )
    m_base = box_mass(480.0, 480.0, 20.0, DENSITY_STEEL)
    m_shaft = box_mass(40.0, 40.0, 260.0, DENSITY_STEEL)  # cylinder approx via prism; correction below
    m_shaft = math.pi * (20.0 / 1000.0) ** 2 * 0.260 * DENSITY_STEEL
    m_ear = math.pi * (20.0 / 1000.0) ** 2 * 0.060 * DENSITY_STEEL

    # Motor sizing.
    t_ramp = 20.0
    alpha_fly = omega / t_ramp
    t_fly_req = j_fly * alpha_fly
    p_fly_req = t_fly_req * omega / 1000.0
    t_fly_rated = 2000.0 / (2.0 * math.pi * 3000.0 / 60.0)  # kW / rad/s

    # Gimbal: h * rate + inertia term; rated output torque at 60 rpm after 50:1.
    t_outer_req = h_bench * 1.0 + 0.35 * 0.5
    t_inner_req = h_bench * 0.5 + 0.12 * 0.5
    eta = 0.80
    ratio = 50.0
    t_outer_rated = (750.0 / (2.0 * math.pi * 3000.0 / 60.0)) * ratio * eta
    t_inner_rated = (400.0 / (2.0 * math.pi * 3000.0 / 60.0)) * ratio * eta
    n_out = 3000.0 / ratio
    omega_out = 2.0 * math.pi * n_out / 60.0

    # Shaft torsion and bearing life.
    shaft_shear = 16.0 * t_fly_req / (math.pi * 0.04**3) / 1e6
    bearing_c = 17.0e3
    bearing_p = 300.0
    l10_rev = (bearing_c / bearing_p) ** 3 * 1e6
    l10_h = l10_rev / (60.0 * n_rpm)

    return {
        "flywheel": {
            "material": "40Cr",
            "disc_od_mm": 300.0,
            "disc_thickness_mm": 40.0,
            "hub_od_mm": 80.0,
            "hub_id_mm": 40.0,
            "hub_length_mm": 80.0,
            "mass_kg": round(m_fly, 2),
            "inertia_kg_m2": round(j_fly, 4),
            "speed_rpm": n_rpm,
            "omega_rad_s": round(omega, 1),
            "h_N_m_s": round(h_bench, 1),
            "energy_kJ": round(e_fly / 1000.0, 1),
            "rim_speed_m_s": round(v_rim, 1),
            "hoop_stress_MPa": round(hoop_stress, 1),
        },
        "mass": {
            "base_kg": round(m_base, 2),
            "outer_frame_kg": round(m_outer, 2),
            "inner_frame_kg": round(m_inner, 2),
            "flywheel_kg": round(m_fly, 2),
            "shaft_kg": round(m_shaft, 2),
            "ear_shaft_kg": round(m_ear, 2),
        },
        "motors": {
            "flywheel": {
                "rated_power_kW": 2.0,
                "rated_torque_Nm_at_3000rpm": round(t_fly_rated, 2),
                "required_torque_Nm": round(t_fly_req, 2),
                "margin": round(t_fly_rated / t_fly_req, 2),
                "required_power_kW": round(p_fly_req, 2),
                "ramp_time_s": t_ramp,
            },
            "outer_gimbal": {
                "servo_W": 750.0,
                "ratio": ratio,
                "output_rated_Nm": round(t_outer_rated, 1),
                "required_Nm": round(t_outer_req, 1),
                "margin": round(t_outer_rated / t_outer_req, 2),
                "output_rated_rpm": round(n_out, 1),
                "output_rated_rad_s": round(omega_out, 2),
            },
            "inner_gimbal": {
                "servo_W": 400.0,
                "ratio": ratio,
                "output_rated_Nm": round(t_inner_rated, 1),
                "required_Nm": round(t_inner_req, 1),
                "margin": round(t_inner_rated / t_inner_req, 2),
                "output_rated_rpm": round(n_out, 1),
                "output_rated_rad_s": round(omega_out, 2),
            },
        },
        "checks": {
            "shaft_shear_MPa": round(shaft_shear, 3),
            "bearing_static_load_N": bearing_p,
            "bearing_L10_h": round(l10_h, 0),
            "guard_note": "2 mm 304 + 4 mm PC window; 110% overspeed containment test before operation",
        },
    }


BOM_ROWS = [
    ("01", "CMG-01", "底板", "480×480×20，4×φ18@400，中心φ100过线孔", "Q235A", 1, 36.17, "调质，平面度0.1；与转台轴承外圈H7配合"),
    ("02", "CMG-02", "转台轴承", "交叉滚子 φ180×φ100×20", "GCr15", 1, 3.00, "外圈8×M8，内圈8×M8；额定动载≥20 kN"),
    ("03", "CMG-03", "转台法兰", "φ160×12，8×M8@φ130", "45钢", 1, 1.89, "调质，两端面平行度0.02"),
    ("04", "CMG-04", "外框架", "440×320×348，板厚20", "6061-T6", 1, 25.85, "焊后去应力+精加工；两侧板轴承孔同轴φ0.02"),
    ("05", "CMG-05", "内框架", "350×190×230，板厚20", "6061-T6", 1, 7.40, "整体加工；两侧耳轴孔同轴φ0.02；±90°可转"),
    ("06", "CMG-06", "飞轮", "φ300×40，实心盘", "40Cr", 1, 22.20, "调质；动平衡G2.5；残余不平衡≤1.5 g·mm"),
    ("07", "CMG-07", "飞轮轮毂", "φ80/φ40×80，键槽12×8", "40Cr", 1, 2.37, "与主轴H7/h6；端面跳动≤0.02"),
    ("08", "CMG-08", "飞轮主轴", "φ40×260，两端φ40k6", "40Cr", 1, 2.56, "两轴颈同轴φ0.01；表面Ra0.8"),
    ("09", "CMG-09", "深沟球轴承", "6008-2RS，40×68×15", "GCr15", 4, 0.14, "GB/T 276；H7/k6；L10≥10^5 h"),
    ("10", "CMG-10", "轴承端盖", "φ90×12，4×M6", "6061-T6", 4, 0.22, "与轴承外圈间配0.1~0.3 mm垫片"),
    ("11", "CMG-11", "飞轮伺服电机", "2.0 kW，3000 r/min，额定6.37 N·m", "成品", 1, 5.50, "带23位编码器；1:1同步带；峰值≥15 N·m"),
    ("12", "CMG-12", "增量编码器", "φ50×20，2500 ppr", "成品", 1, 0.30, "轴端安装，防护IP65"),
    ("13", "CMG-13", "内框驱动单元", "400 W伺服 + 谐波50:1，输出≥50 N·m", "成品", 1, 6.00, "输出60 r/min；额定输出51 N·m"),
    ("14", "CMG-14", "内框耳轴", "φ40×60，平键槽", "40Cr", 2, 0.59, "与内框侧板过盈/键联接；同轴φ0.01"),
    ("15", "CMG-15", "平键", "12×8×80", "45钢", 1, 0.06, "GB/T 1096，键侧间隙0.02~0.04"),
    ("16", "CMG-16", "外框驱动单元", "750 W伺服 + 谐波50:1，输出≥95 N·m", "成品", 1, 8.00, "装底板下方；输出60 r/min"),
    ("17", "CMG-17", "调整垫片", "0.1/0.2/0.3 mm", "304", 1, 0.05, "轴承预紧/端盖间隙调整"),
    ("18", "CMG-18", "防护罩", "2 mm 304 + 4 mm PC观察窗，快拆", "304/PC", 1, 8.00, "覆盖前后开口；110%超速试验前不得拆除"),
    ("19", "CMG-19", "限位块/缓冲垫", "内框±90°，外框±60°", "304/PU", 4, 0.12, "聚氨酯硬度80A；可调"),
    ("20", "CMG-20", "紧固件", "M6/M8/M10/M12 10.9级", "合金钢", 1, 1.50, "螺纹胶；按扭矩表拧紧"),
    ("21", "CMG-21", "线缆与拖链", "电机线/编码器线/屏蔽线", "成品", 1, 0.80, "内框走线留±90°余量；分开布线"),
]


def write_bom(design: dict) -> list[dict]:
    BOM.mkdir(parents=True, exist_ok=True)
    rows = []
    total = 0.0
    for i, (no, dwg, name, spec, mat, qty, unit, note) in enumerate(BOM_ROWS, start=2):
        row_total = qty * unit
        total += row_total
        rows.append(
            {
                "序号": no,
                "图号": dwg,
                "名称": name,
                "规格/型号": spec,
                "材料": mat,
                "数量": qty,
                "单件质量kg": unit,
                "总质量kg": round(row_total, 2),
                "关键要求/备注": note,
            }
        )
    with (BOM / "CMG_BOM_v1.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    wb = Workbook()
    ws = wb.active
    ws.title = "BOM"
    ws["A1"] = "双框架 CMG 船舶减摇装置机械 BOM（台架配置）"
    ws["A1"].font = Font(size=14, bold=True)
    ws.merge_cells("A1:I1")
    ws["A2"] = "版本：A；飞轮 φ300×40，3000 r/min，h≈79 N·m·s；单位为 mm；质量 kg；不含控制柜与线缆附件"
    ws.merge_cells("A2:I2")
    headers = list(rows[0].keys())
    for j, h in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=j, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="B0B0B0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for i, row in enumerate(rows, start=5):
        for j, h in enumerate(headers, start=1):
            cell = ws.cell(row=i, column=j, value=row[h])
            cell.border = border
            cell.alignment = Alignment(horizontal="center" if h not in ("名称", "规格/型号", "关键要求/备注") else "left",
                                       vertical="center", wrap_text=True)
    last = 4 + len(rows)
    ws.cell(row=last + 1, column=1, value="合计").font = Font(bold=True)
    ws.merge_cells(start_row=last + 1, start_column=1, end_row=last + 1, end_column=7)
    ws.cell(row=last + 1, column=8, value=round(total, 2)).font = Font(bold=True)
    ws.cell(row=last + 1, column=9, value="不含飞轮电机、框架电机等外购件包装与线缆；总质量约 %.1f kg" % total)
    widths = [8, 12, 18, 40, 14, 8, 12, 12, 48]
    for j, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    for i in range(5, last + 2):
        ws.row_dimensions[i].height = 32
    ws.freeze_panes = "A5"
    wb.save(BOM / "CMG_BOM_v1.xlsx")
    design["bom_total_kg"] = round(total, 1)
    return rows


def make_charts(design: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    FIG = OUT / "figures"
    FIG.mkdir(parents=True, exist_ok=True)

    # 1. Flywheel speed vs angular momentum
    j = design["flywheel"]["inertia_kg_m2"]
    rpm = np.linspace(0, 30000, 400)
    h = j * (2 * np.pi * rpm / 60)
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    ax.plot(rpm / 1000, h, lw=2.0, label=f"台架飞轮 J={j:.4f} kg·m²")
    ax.axhline(750, color="0.5", ls="--", lw=1.0, label="控制仿真目标 h=750 N·m·s")
    ax.plot(3000 / 1000, design["flywheel"]["h_N_m_s"], "o", color="#d62728",
            label=f"台架 3000 r/min, h={design['flywheel']['h_N_m_s']:.1f}")
    ax.set_xlabel("飞轮转速 (×10³ r/min)")
    ax.set_ylabel("角动量 h (N·m·s)")
    ax.set_title("台架飞轮角动量—转速关系与全尺寸目标对比")
    ax.grid(True, ls=":", alpha=0.4)
    ax.legend(fontsize=8)
    fig.savefig(FIG / "01_flywheel_speed_momentum.png", dpi=300)
    plt.close(fig)

    # 2. Motor margins
    labels = ["飞轮主轴", "外框摇架", "内框摇架"]
    req = [design["motors"]["flywheel"]["required_torque_Nm"],
           design["motors"]["outer_gimbal"]["required_Nm"],
           design["motors"]["inner_gimbal"]["required_Nm"]]
    rated = [design["motors"]["flywheel"]["rated_torque_Nm_at_3000rpm"],
             design["motors"]["outer_gimbal"]["output_rated_Nm"],
             design["motors"]["inner_gimbal"]["output_rated_Nm"]]
    x = np.arange(len(labels))
    w = 0.36
    fig, ax = plt.subplots(figsize=(8, 4.8), constrained_layout=True)
    ax.bar(x - w / 2, req, w, label="需求扭矩 (N·m)", color="#d62728")
    ax.bar(x + w / 2, rated, w, label="额定输出 (N·m)", color="#1f77b4")
    for i, (r, q) in enumerate(zip(req, rated)):
        ax.text(i - w / 2, r + 2, f"{r:.1f}", ha="center", fontsize=8)
        ax.text(i + w / 2, q + 2, f"{q:.1f}", ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("扭矩 (N·m)")
    ax.set_title("电机选型：需求扭矩与额定输出（台架 h≈79 N·m·s）")
    ax.grid(True, axis="y", ls=":", alpha=0.4)
    ax.legend()
    fig.savefig(FIG / "02_motor_selection_margins.png", dpi=300)
    plt.close(fig)

    # 3. Mass budget
    masses = {
        "底板": design["mass"]["base_kg"],
        "外框架": design["mass"]["outer_frame_kg"],
        "内框架": design["mass"]["inner_frame_kg"],
        "飞轮+轮毂": design["mass"]["flywheel_kg"],
        "电机/传动/轴承/防护": design["bom_total_kg"]
        - design["mass"]["base_kg"]
        - design["mass"]["outer_frame_kg"]
        - design["mass"]["inner_frame_kg"]
        - design["mass"]["flywheel_kg"],
    }
    fig, ax = plt.subplots(figsize=(8, 4.8), constrained_layout=True)
    names = list(masses)
    vals = [masses[n] for n in names]
    bars = ax.barh(names[::-1], vals[::-1], color=["#6c757d", "#2ca02c", "#1f77b4", "#ff7f0e", "#9467bd"])
    for b, v in zip(bars, vals[::-1]):
        ax.text(v + 1, b.get_y() + b.get_height() / 2, f"{v:.1f} kg", va="center", fontsize=8)
    ax.set_xlabel("质量 (kg)")
    ax.set_title(f"质量预算（合计约 {design['bom_total_kg']:.1f} kg）")
    ax.grid(True, axis="x", ls=":", alpha=0.4)
    fig.savefig(FIG / "03_mass_budget.png", dpi=300)
    plt.close(fig)


TABLE_ROWS = [
    ("飞轮", "φ300×40 实心盘 + φ80/φ40×80 轮毂", "40Cr", "24.57 kg", "J=0.2521 kg·m²；3000 r/min；h=79.2 N·m·s"),
    ("外框架", "440×320×348，侧板/横梁20 mm", "6061-T6", "25.85 kg", "内腔400×320×308；轴承孔同轴φ0.02"),
    ("内框架", "350×190×230，侧板20 mm，横梁310×80 mm", "6061-T6", "7.40 kg", "绕X轴±90°；回转半径149 mm；与飞轮间隙5 mm"),
    ("主轴/轴承", "φ40；2×6008-2RS；P=300 N", "40Cr/GCr15", "2.56 kg", "剪应力0.32 MPa；L10>10^5 h"),
    ("飞轮电机", "2.0 kW，3000 r/min，额定6.37 N·m", "成品", "5.5 kg", "20 s加速需3.96 N·m；裕度1.61"),
    ("外框电机", "750 W + 谐波50:1，输出95.6 N·m@60 rpm", "成品", "8.0 kg", "需求78.6 N·m；裕度1.22"),
    ("内框电机", "400 W + 谐波50:1，输出50.9 N·m@60 rpm", "成品", "6.0 kg", "需求39.3 N·m；裕度1.30"),
    ("防护罩", "2 mm 304 + 4 mm PC观察窗", "304/PC", "8.0 kg", "110%超速试验前必须安装"),
]


def write_tables(design: dict) -> None:
    MECH.mkdir(parents=True, exist_ok=True)
    with (MECH / "design_summary.json").open("w", encoding="utf-8") as fh:
        json.dump(design, fh, ensure_ascii=False, indent=2)
    with (MECH / "component_sizing.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(["分系统", "规格", "材料", "质量/参数", "关键结果"])
        writer.writerows(TABLE_ROWS)
    lines = ["# 机械设计计算表（由 scripts/mechanical_design.py 生成）", ""]
    lines.append("## 飞轮")
    for k, v in design["flywheel"].items():
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## 电机")
    for k, v in design["motors"].items():
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## 校核")
    for k, v in design["checks"].items():
        lines.append(f"- {k}: {v}")
    lines.append(f"- BOM 总质量: {design['bom_total_kg']} kg")
    (MECH / "calculations.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (MECH / "bom_table.md").write_text(
        "\n".join(
            ["| 序号 | 图号 | 名称 | 规格/型号 | 材料 | 数量 | 单件质量 kg | 总质量 kg |",
             "|---|---|---|---|---|---:|---:|---:|"]
            + [
                f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]:.2f} | {r[5] * r[6]:.2f} |"
                for r in BOM_ROWS
            ]
        ) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    _configure_chinese_font()
    design = calc()
    rows = write_bom(design)
    write_tables(design)
    make_charts(design)
    print(json.dumps(design, ensure_ascii=False, indent=2))
    print("BOM rows:", len(rows), "total kg:", design["bom_total_kg"])


if __name__ == "__main__":
    main()
