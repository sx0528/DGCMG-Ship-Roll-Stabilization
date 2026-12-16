# -*- coding: utf-8 -*-
"""Electrical system sizing, protection, BOM and design charts for the CMG bench.

Run: python -m scripts.electrical_design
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
ELEC = ROOT / "hardware" / "electrical"
OUT = ROOT / "results" / "electrical_system"

BUS_V = 48.0
PSU_V = 48.0
PSU_A = 100.0
PSU_W = PSU_V * PSU_A
AC_V = 230.0
PSU_PF = 0.95
PSU_EFF = 0.94
AUX_DC_DC_W = 300.0
AUX_DC_DC_EFF = 0.92
PRE_R = 47.0
PRE_P = 100.0
BUS_C = 3 * 2200e-6 + 2 * 4700e-6  # three drives + two bulk capacitors


def calc() -> dict:
    motors = [
        {
            "name": "飞轮主轴",
            "rated_W": 2000.0,
            "efficiency": 0.92,
            "drive_A": 50.0,
            "fuse_A": 63.0,
            "wire_mm2": 16.0,
            "connector": "XT60",
        },
        {
            "name": "外框摇架",
            "rated_W": 750.0,
            "efficiency": 0.92,
            "drive_A": 25.0,
            "fuse_A": 32.0,
            "wire_mm2": 6.0,
            "connector": "XT30",
        },
        {
            "name": "内框摇架",
            "rated_W": 400.0,
            "efficiency": 0.90,
            "drive_A": 15.0,
            "fuse_A": 20.0,
            "wire_mm2": 4.0,
            "connector": "XT30",
        },
    ]
    for m in motors:
        m["input_W"] = m["rated_W"] / m["efficiency"]
        m["current_A"] = m["input_W"] / BUS_V
        m["drive_margin"] = m["drive_A"] / m["current_A"]
        m["fuse_margin"] = m["fuse_A"] / m["current_A"]

    aux_loads = [
        ("主控板 24V 输入", 24.0),
        ("安全继电器", 6.0),
        ("主接触器线圈", 15.0),
        ("预充继电器", 2.0),
        ("散热风扇 2×", 14.4),
        ("编码器/IMU/传感器", 5.0),
        ("预留 15%", 0.0),
    ]
    aux_base = sum(v for _, v in aux_loads[:-1])
    aux_loads[-1] = ("预留 15%", 0.15 * aux_base)
    aux_W = sum(v for _, v in aux_loads)
    aux_current_24 = aux_W / 24.0
    aux_input_48 = aux_W / AUX_DC_DC_EFF

    motor_W = sum(m["input_W"] for m in motors)
    total_W = motor_W + aux_input_48
    total_A = total_W / BUS_V
    psu_util = total_W / PSU_W
    psu_margin = PSU_W / total_W
    ac_input_A = PSU_W / (AC_V * PSU_PF * PSU_EFF)
    ac_actual_A = total_W / (AC_V * PSU_PF * PSU_EFF)

    tau = PRE_R * BUS_C
    pre_peak_A = BUS_V / PRE_R
    pre_peak_W = BUS_V * pre_peak_A
    pre_energy_J = 0.5 * BUS_C * BUS_V**2
    pre_time_3tau = 3.0 * tau

    # Brake resistor: choose resistance so peak power is ~1.3x motor rating,
    # with wirewound thermal rating above the short-time pulse energy.
    brakes = []
    for m, ohm, watt in zip(motors, (2.0, 10.0, 20.0), (1500.0, 300.0, 150.0)):
        peak_W = BUS_V**2 / ohm
        brakes.append(
            {
                "name": m["name"],
                "ohm": ohm,
                "rated_W": watt,
                "peak_W": round(peak_W, 1),
                "peak_current_A": round(BUS_V / ohm, 2),
            }
        )

    enc_res_deg = 360.0 / 2**14
    enc_res_rad = math.radians(enc_res_deg)
    fly_counts_s = 2**14 * (3000.0 / 60.0)
    enc_speed_quant_1ms = enc_res_rad / 1e-3
    enc_speed_quant_10ms = enc_res_rad / 10e-3
    enc_speed_quant_20ms = enc_res_rad / 20e-3

    checks = {
        "psu_utilization_pct": round(psu_util * 100, 1),
        "psu_margin_ratio": round(psu_margin, 2),
        "total_48V_current_A": round(total_A, 1),
        "psu_available_A": PSU_A,
        "ac_max_input_current_A": round(ac_input_A, 1),
        "ac_actual_input_current_A": round(ac_actual_A, 1),
        "precharge_tau_s": round(tau, 2),
        "precharge_3tau_s": round(pre_time_3tau, 2),
        "precharge_peak_A": round(pre_peak_A, 2),
        "precharge_resistor_peak_W": round(pre_peak_W, 1),
        "precharge_energy_J": round(pre_energy_J, 1),
        "precharge_time_s": 4.0,
        "encoder_resolution_deg": round(enc_res_deg, 5),
        "encoder_resolution_rad": round(enc_res_rad, 6),
        "flywheel_counts_per_s": round(fly_counts_s),
        "speed_quantization_rad_s_at_1ms": round(enc_speed_quant_1ms, 3),
        "speed_quantization_rad_s_at_10ms": round(enc_speed_quant_10ms, 3),
        "speed_quantization_rad_s_at_20ms": round(enc_speed_quant_20ms, 3),
        "main_fuse_A": 125.0,
        "main_contactor_A": 150.0,
        "main_bus_wire_mm2": 25.0,
    }

    return {
        "bus": {
            "nominal_V": BUS_V,
            "psu_V": PSU_V,
            "psu_A": PSU_A,
            "psu_W": PSU_W,
            "ac_input_V": AC_V,
            "psu_pf": PSU_PF,
            "psu_eff": PSU_EFF,
        },
        "motors": motors,
        "aux_loads": aux_loads,
        "aux_W": round(aux_W, 1),
        "aux_current_24V_A": round(aux_current_24, 2),
        "aux_input_48V_W": round(aux_input_48, 1),
        "motor_input_W": round(motor_W, 1),
        "total_48V_W": round(total_W, 1),
        "total_48V_A": round(total_A, 1),
        "brakes": brakes,
        "checks": checks,
    }


# (类别, 位号, 名称, 规格/型号, 数量, 单位, 备注)
BOM_ROWS = [
    ("主控", "U1", "主控 MCU", "STM32H743VIT6，LQFP100，480 MHz，2 MB Flash", 1, "片", "2×FDCAN、6×SPI、3×ADC、16 位定时器"),
    ("主控", "U2", "24V→5V 同步降压", "TPS54360DDAR，60V/3.5A", 1, "片", "主控板 5V 电源"),
    ("主控", "U3", "5V→3.3V 降压", "TPS62133RGTR，3A", 1, "片", "MCU/编码器/IMU/CAN 3.3V"),
    ("主控", "U4,U5", "CAN-FD 收发器", "TCAN334GDCNR，3.3V，5 Mbps", 2, "片", "FDCAN1 驱动器总线；FDCAN2 上位机/扩展"),
    ("主控", "U6", "6 轴 IMU", "ICM-42688-P，SPI，16 位，±2000 dps", 1, "片", "SPI2，1 kHz 采样，中断输入"),
    ("主控", "U7–U10", "磁旋转编码器", "AS5047P-TS，14 位，SPI/ABI", 4, "片", "外框 α、内框 β、飞轮 f、平台横摇 φ"),
    ("主控", "U11", "四路光耦", "TLP291-4(GB,E)，4 通道", 1, "片", "24V 安全/状态输入隔离"),
    ("主控", "U12", "七路达林顿阵列", "ULN2003ADR", 1, "片", "24V 继电器/接触器线圈驱动"),
    ("主控", "U13", "3.3V LDO/基准", "TLV76733，1A", 1, "片", "ADC 基准/模拟电源滤波"),
    ("主控", "Y1,Y2", "晶振", "8 MHz + 32.768 kHz", 1, "套", "HSE/LSE"),
    ("主控", "J4–J7", "编码器连接器", "M8 6 针 A 型，屏蔽", 4, "个", "3.3V/GND/SCK/MISO/MOSI/CSn"),
    ("主控", "J8", "IMU 连接器", "M8 8 针 A 型，屏蔽", 1, "个", "3.3V/GND/SCK/MISO/MOSI/CS/INT"),
    ("主控", "J2,J3", "CAN 连接器", "DB9 公头（CAN_H/CAN_L/GND/SHIELD）", 2, "个", "带 120 Ω 终端跳线"),
    ("主控", "J1", "24V 电源输入", "XT30UPB-M + 3 mm 接地端子", 1, "套", "2×22AWG 以上，保险 3A"),
    ("主控", "J9", "安全输入端子", "4 位 5.08 mm 接线端子", 1, "个", "急停/门开关/接触器反馈/STO 反馈"),
    ("主控", "J10", "STO/继电器输出", "6 位 5.08 mm 接线端子", 1, "个", "STO1/STO2、预充/接触器驱动"),
    ("主控", "J11", "SWD 调试口", "10 针 2.54 mm 排针", 1, "个", "SWDIO/SWCLK/NRST/GND/3.3V"),
    ("主控", "J12", "串口调试", "4 针 2.54 mm 排针", 1, "个", "3.3V TX/RX GND"),
    ("主控", "TVS1,TVS2", "TVS 保护", "SMBJ33A / SMBJ58A", 2, "片", "24V 输入/48V 监测"),
    ("主控", "F1–F3", "板级保护", "3A 保险；5V/3.3V 自恢复保险", 1, "套", "24V/5V/3.3V 支路"),
    ("主控", "C1–C8", "去耦/储能电容", "10 µF/100 µF/100 nF；4700 µF/63V", 1, "套", "MCU 去耦、总线储能"),
    ("主控", "R1–R8", "采样/上下拉电阻", "100 kΩ/4.7 kΩ/120 Ω 等", 1, "套", "电压监测、CAN 终端、光耦限流"),

    ("驱动器", "DRV1", "飞轮伺服驱动器", "48V，≥50A，2.0 kW，CANopen，STO", 1, "台", "与 2.0 kW/3000 r/min 伺服匹配"),
    ("驱动器", "DRV2", "外框伺服驱动器", "48V，≥25A，750 W，CANopen，STO", 1, "台", "50:1 谐波减速器"),
    ("驱动器", "DRV3", "内框伺服驱动器", "48V，≥15A，400 W，CANopen，STO", 1, "台", "50:1 谐波减速器"),
    ("驱动器", "M1", "飞轮伺服电机", "2.0 kW，3000 r/min，额定 6.37 N·m，48V", 1, "台", "带 23 位电机编码器"),
    ("驱动器", "M2", "外框伺服电机", "750 W，3000 r/min，+50:1 谐波，输出 95.5 N·m/60 rpm", 1, "套", "带抱闸（可选）"),
    ("驱动器", "M3", "内框伺服电机", "400 W，3000 r/min，+50:1 谐波，输出 50.9 N·m/60 rpm", 1, "套", "带抱闸（可选）"),
    ("驱动器", "R9", "飞轮制动电阻", "2 Ω，1500 W，线绕，IP20", 1, "只", "48V 峰值约 1152 W"),
    ("驱动器", "R10", "外框制动电阻", "10 Ω，300 W，线绕", 1, "只", "48V 峰值约 230 W"),
    ("驱动器", "R11", "内框制动电阻", "20 Ω，150 W，线绕", 1, "只", "48V 峰值约 115 W"),
    ("驱动器", "K1", "主接触器", "3P/150A，24V DC 线圈，1NO+1NC", 1, "台", "48V 主母线，带辅助反馈"),
    ("驱动器", "K2", "预充继电器", "24V DC 线圈，16A 触点", 1, "只", "与 R1 组成预充支路"),
    ("驱动器", "R1", "预充电阻", "47 Ω，100 W，线绕", 1, "只", "3τ 约 1.5 s；4 s 预充"),
    ("驱动器", "C9,C10", "母线电解电容", "4700 µF/63V，低 ESR", 2, "只", "驱动器母线储能/稳压"),

    ("电源", "PSU1", "48V 主开关电源", "48V，100A，4.8kW，PFC，230VAC 输入", 1, "台", "明纬 RSP-5000-48 或同级"),
    ("电源", "PSU2", "48V→24V DC/DC", "300W，24V 12.5A，隔离", 1, "台", "明纬 RSD-300C-24 或同级"),
    ("电源", "F4", "48V 总保险", "125A，gG/aM，带熔断指示", 1, "只", "主母线短路保护"),
    ("电源", "F5–F7", "分支保险", "63A / 32A / 20A，gG，48V DC", 3, "只", "飞轮/外框/内框驱动器"),
    ("电源", "F8", "24V 分支保险", "10A，gG", 1, "只", "24V 辅助负载"),
    ("电源", "F9", "AC 输入保护", "32A，2P，C 曲线微型断路器", 1, "只", "230VAC 总开关"),
    ("电源", "F10", "漏电保护", "40A，30mA，A 型 RCD", 1, "只", "AC 侧人身保护"),
    ("电源", "FL1", "EMI 滤波器", "30A，单相，230VAC", 1, "台", "传导 EMI 抑制"),
    ("电源", "K3", "安全继电器", "Pilz PNOZ s4（750104）或同级，24VDC", 1, "台", "双通道急停/门开关，3NO+1NC"),
    ("电源", "S1", "急停按钮", "双常闭，蘑菇头，自锁", 1, "只", "安全回路"),
    ("电源", "S2,S3", "门开关", "双常闭，防护罩门", 2, "只", "开门即切断 STO"),
    ("电源", "S4", "主电源开关", "3 极，32A，锁定式隔离开关", 1, "只", "AC 总隔离"),
    ("电源", "J13", "48V 主输入", "Anderson SB120 或 M8 铜排端子", 1, "套", "100A 主母线"),
    ("电源", "J14–J16", "驱动器 48V 插头", "XT60（飞轮）/XT30（外框/内框）", 3, "套", "带防呆/防反"),
    ("电源", "TB1", "24V 分配端子", "DIN 导轨端子，2.5 mm²", 1, "组", "安全/继电器/风扇/主控"),
    ("电源", "PE1", "接地铜排", "6 位，M5", 1, "组", "机箱/驱动器/电机/屏蔽层"),
    ("电源", "FAN1,FAN2", "机箱风扇", "80 mm，24V，带滤网", 2, "只", "机箱通风"),
    ("电源", "EN1", "电控箱", "600×500×250 mm，钢制，IP20", 1, "台", "带 DIN 导轨/接地/观察窗"),

    ("传感器", "ENC1–ENC4", "编码器模块", "AS5047P + 径向充磁磁铁 + 转接板", 4, "套", "14 位，0.02197°；SPI 1 MHz 以上"),
    ("传感器", "ENC-C1–C4", "编码器电缆", "M8 6 针，2 m，屏蔽双绞", 4, "根", "屏蔽层单端接地"),
    ("传感器", "IMU1", "IMU 模块", "ICM-42688-P，SPI，3.3V", 1, "套", "安装于船体横摇基线附近"),
    ("传感器", "IMU-C1", "IMU 电缆", "M8 8 针，1 m，屏蔽", 1, "根", "远离电机动力线"),
    ("传感器", "NTC1–NTC4", "温度传感器", "10 kΩ B3950，NTC", 4, "只", "驱动器/PSU/电机表面"),
    ("传感器", "VD1,VD2", "电压检测", "100 kΩ/4.7 kΩ 分压 + RC 滤波", 2, "套", "48V 母线/24V 辅助电压"),

    ("线缆/辅材", "W1", "AC 输入线", "3×4 mm²，230VAC", 1, "套", "L/N/PE；≤3 m"),
    ("线缆/辅材", "W2", "48V 主母线", "25 mm² 红/黑硅胶线，105°C", 1, "套", "100A，压接铜鼻"),
    ("线缆/辅材", "W3–W5", "48V 分支线", "16 / 6 / 4 mm² 红/黑", 1, "套", "飞轮/外框/内框"),
    ("线缆/辅材", "W6", "24V 线", "1.5 mm²，红/黑", 1, "套", "辅助电源/安全回路"),
    ("线缆/辅材", "W7", "CAN/信号线", "0.25 mm² 屏蔽双绞，120 Ω", 1, "套", "CAN_H/CAN_L/GND"),
    ("线缆/辅材", "W8", "STO/安全线", "0.75 mm²，黄/黑/红", 1, "套", "双通道 STO/急停"),
    ("线缆/辅材", "W9", "线号/冷压端子/热缩", "管型端子、号码管、扎带、热缩管", 1, "套", "按接线表施工"),
    ("线缆/辅材", "W10", "磁环", "铁氧体磁环，夹扣式", 2, "套", "驱动器输入/编码器电缆"),
]


def ensure_dirs() -> None:
    ELEC.mkdir(parents=True, exist_ok=True)
    (ELEC / "schematics").mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "figures").mkdir(parents=True, exist_ok=True)


def write_bom() -> int:
    wb = Workbook()
    ws = wb.active
    ws.title = "电控BOM"
    title = "双框架 CMG 船舶减摇装置 电控系统 BOM（方案版 v1）"
    ws.merge_cells("A1:G1")
    c = ws["A1"]
    c.value = title
    c.font = Font(bold=True, size=14)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    headers = ["序号", "类别", "位号", "名称", "规格/型号", "数量", "单位", "关键参数/备注"]
    for j, h in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=j, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="4472C4")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    thin = Side(style="thin", color="999999")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for i, row in enumerate(BOM_ROWS, start=1):
        r = i + 4
        ws.cell(row=r, column=1, value=i)
        for j, v in enumerate(row, start=2):
            ws.cell(row=r, column=j, value=v)
        for j in range(1, 9):
            cell = ws.cell(row=r, column=j)
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.row_dimensions[r].height = 30
    for j, w in enumerate([6, 12, 14, 20, 48, 7, 6, 42], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:H{len(BOM_ROWS) + 4}"

    ws2 = wb.create_sheet("说明")
    ws2["A1"] = "说明"
    ws2["A1"].font = Font(bold=True, size=12)
    notes = [
        "1. 本 BOM 为原理图级/方案级选型，驱动器、电机以扭矩、电流、通信接口和 STO 要求为准，采购前复核厂家样本。",
        "2. 飞轮 2.0 kW、外框 0.75 kW、内框 0.40 kW；48V 母线总连续电流约 73 A，主电源 48V/100A（4.8 kW）。",
        "3. 48V 主母线 25 mm²；飞轮支路 16 mm²/63A，外框 6 mm²/32A，内框 4 mm²/20A。",
        "4. 急停/门开关采用双通道硬线安全回路，直接切断 STO 与主接触器；MCU 只做监测，不替代安全回路。",
        "5. 48V 母线预充：47 Ω/100W，约 4 s；预充完成且母线 >43 V 后才允许主接触器闭合。",
        "6. 编码器 14 位（0.02197°），飞轮 3000 r/min 时 819.2 kcount/s；飞轮换向/高速控制优先用驱动器电机编码器，AS5047P 作独立监测。",
        "7. 制动电阻按 48V 峰值功率选型：飞轮 2Ω/1500W，外框 10Ω/300W，内框 20Ω/150W；需保证安装散热与超温保护。",
        "8. 原理图文件见 hardware/electrical/schematics/，本阶段不包含 PCB 布局布线。",
    ]
    for i, n in enumerate(notes, start=3):
        ws2.cell(row=i, column=1, value=n)
    ws2.column_dimensions["A"].width = 160
    wb.save(ELEC / "electrical_BOM_v1.xlsx")

    with (ELEC / "electrical_BOM_v1.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        for i, row in enumerate(BOM_ROWS, start=1):
            w.writerow([i, *row])
    return len(BOM_ROWS)


def write_tables(d: dict) -> None:
    with (ELEC / "electrical_summary.json").open("w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)

    with (ELEC / "power_budget.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["负载", "额定功率 W", "效率", "48V 输入功率 W", "48V 电流 A", "驱动器/电源额定 A", "裕度"])
        for m in d["motors"]:
            w.writerow([m["name"], m["rated_W"], m["efficiency"], round(m["input_W"], 1),
                        round(m["current_A"], 1), m["drive_A"], round(m["drive_margin"], 2)])
        w.writerow(["24V 辅助（经 DC/DC）", d["aux_W"], AUX_DC_DC_EFF,
                    d["aux_input_48V_W"], round(d["aux_input_48V_W"] / BUS_V, 1), "DC/DC 300W", ""])
        w.writerow(["合计", round(d["motor_input_W"] + d["aux_W"], 1), "", d["total_48V_W"],
                    d["total_48V_A"], d["bus"]["psu_A"], round(d["bus"]["psu_W"] / d["total_48V_W"], 2)])

    with (ELEC / "protection_schedule.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["位置", "保护器件", "额定值", "保护对象", "选择性/说明"])
        rows = [
            ("AC 输入", "微型断路器 C32/2P", "32 A", "AC 进线/PSU", "PSU 最大输入约 23.4 A；C 曲线躲过启动冲击"),
            ("AC 输入", "RCD 40A/30mA A 型", "30 mA", "人身触电", "AC 侧漏电保护"),
            ("AC 输入", "EMI 滤波 30A", "30 A", "传导干扰", "满足实验室 EMC 基本要求"),
            ("48V 主母线", "gG 125A", "125 A", "PSU/母线", "PSU 100A；短路分断由 PSU 限流+熔断器"),
            ("48V 飞轮支路", "gG 63A", "63 A", "DRV1/16mm²", "额定 45.3 A，1.39×裕度"),
            ("48V 外框支路", "gG 32A", "32 A", "DRV2/6mm²", "额定 17.0 A，1.88×裕度"),
            ("48V 内框支路", "gG 20A", "20 A", "DRV3/4mm²", "额定 9.3 A，2.16×裕度"),
            ("24V 辅助", "gG 10A", "10 A", "DC/DC 300W/主线", "负载约 2.9 A"),
            ("主控 24V", "保险 3A", "3 A", "主控板", "板级输入保护"),
            ("5V/3.3V", "自恢复保险", "3A/2A", "板级电源", "短路/过载保护"),
        ]
        w.writerows(rows)

    with (ELEC / "io_map.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["功能", "MCU 外设/引脚功能", "连接器", "方向", "说明"])
        rows = [
            ("驱动器 CAN-FD", "FDCAN1_TX/RX", "J2", "双向", "DRV1/2/3，1 Mbit/s CANopen，120Ω 终端"),
            ("上位机/扩展 CAN-FD", "FDCAN2_TX/RX", "J3", "双向", "实验监控/数据记录，1 Mbit/s"),
            ("外框 α 编码器", "SPI1_SCK/MISO/MOSI + CS1", "J4", "输入", "AS5047P，14 位，10 kHz 采样"),
            ("内框 β 编码器", "SPI1_SCK/MISO/MOSI + CS2", "J5", "输入", "AS5047P，14 位，10 kHz 采样"),
            ("飞轮 f 编码器", "SPI1_SCK/MISO/MOSI + CS3", "J6", "输入", "独立监测；电机编码器由驱动器读取"),
            ("平台 φ 编码器", "SPI1_SCK/MISO/MOSI + CS4", "J7", "输入", "横摇绝对角，供标定/冗余"),
            ("IMU", "SPI2_SCK/MISO/MOSI + CS + EXTI", "J8", "输入", "ICM-42688-P，1 kHz，中断同步"),
            ("急停/门开关监测", "光耦输入 DI1–DI3", "J9", "输入", "24V 安全回路状态，仅监测"),
            ("接触器/STO 反馈", "光耦输入 DI4–DI5", "J9", "输入", "主接触器辅助触点/STO 反馈"),
            ("预充/接触器/STO 驱动", "DO1–DO3 → ULN2003", "J10", "输出", "24V 继电器线圈；安全回路硬线优先"),
            ("48V 母线电压", "ADC1_IN0（100k/4.7k 分压）", "J1", "输入", "0–60V 映射到 0–3.3V"),
            ("24V 辅助电压", "ADC1_IN1（100k/10k 分压）", "J1", "输入", "0–30V 映射"),
            ("机箱/驱动器温度", "ADC1_IN2–IN5（NTC）", "J10/TB", "输入", "10k NTC，B3950"),
            ("SWD 调试", "SWDIO/SWCLK/NRST", "J11", "双向", "下载/调试"),
            ("串口日志", "USART1_TX/RX", "J12", "双向", "115200–921600 bit/s"),
        ]
        w.writerows(rows)

    with (ELEC / "cable_schedule.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["编号", "起点→终点", "线缆规格", "长度（估）", "保护/备注"])
        rows = [
            ("W1", "AC 输入→隔离开关/S1", "3×4 mm²，230VAC", "2 m", "L/N/PE，PE 4 mm²"),
            ("W2", "PSU1 48V→F4/K1→主母线", "25 mm² 红/黑", "1.5 m", "100A，铜鼻压接"),
            ("W3", "主母线→DRV1", "16 mm² 红/黑", "2 m", "63A 熔断器，XT60"),
            ("W4", "主母线→DRV2", "6 mm² 红/黑", "2 m", "32A 熔断器，XT30"),
            ("W5", "主母线→DRV3", "4 mm² 红/黑", "2 m", "20A 熔断器，XT30"),
            ("W6", "PSU2 24V→安全继电器/主控/风扇", "1.5 mm² 红/黑", "3 m", "10A 支路，DIN 端子"),
            ("W7", "主控 J2→DRV1/2/3", "0.25 mm² 屏蔽双绞", "3 m", "CAN_H/CAN_L/GND，120Ω 终端"),
            ("W8", "主控 J9/J10→安全回路/STO", "0.75 mm²", "2 m", "双通道，黄/黑/红"),
            ("W9", "编码器→主控 J4–J7", "M8 6 针屏蔽，0.14 mm²", "2 m", "屏蔽层单端接 PE"),
            ("W10", "IMU→主控 J8", "M8 8 针屏蔽，0.14 mm²", "1 m", "远离动力线"),
            ("W11", "DRV1/2/3→电机", "驱动器原配动力+编码器线", "2 m", "按驱动器手册"),
            ("W12", "DRV1/2/3→制动电阻", "2.5 mm² 高温线", "1 m", "散热≥100 mm 净空"),
        ]
        w.writerows(rows)


def make_charts(d: dict) -> None:
    FIG = OUT / "figures"
    FIG.mkdir(parents=True, exist_ok=True)

    # 1. Power budget
    names = [m["name"] for m in d["motors"]] + ["24V 辅助", "预留/余量"]
    vals = [m["input_W"] for m in d["motors"]] + [d["aux_input_48V_W"]]
    vals.append(d["bus"]["psu_W"] - sum(vals))
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd", "#c7c7c7"]
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    bars = ax.barh(names[::-1], vals[::-1], color=colors[::-1])
    for b, v in zip(bars, vals[::-1]):
        ax.text(v + 40, b.get_y() + b.get_height() / 2, f"{v:.0f} W", va="center", fontsize=8)
    ax.set_xlabel("48V 输入功率 (W)")
    ax.set_title(f"48V 功率预算：负载 {d['total_48V_W']:.0f} W / PSU {d['bus']['psu_W']:.0f} W"
                 f"（利用率 {d['checks']['psu_utilization_pct']:.0f}%）")
    ax.set_xlim(0, d["bus"]["psu_W"] * 1.08)
    ax.grid(True, axis="x", ls=":", alpha=0.4)
    fig.savefig(FIG / "01_power_budget.png", dpi=300)
    plt.close(fig)

    # 2. Protection coordination
    labels = ["AC MCB", "PSU 额定", "48V 总熔断", "飞轮支路", "外框支路", "内框支路", "24V 支路"]
    currents = [32, 100, 125, 63, 32, 20, 10]
    colors = ["#9467bd", "#7f7f7f", "#d62728", "#1f77b4", "#ff7f0e", "#2ca02c", "#17becf"]
    fig, ax = plt.subplots(figsize=(10, 4.6), constrained_layout=True)
    y = np.arange(len(labels))
    ax.barh(y, currents, color=colors, alpha=0.85)
    ax.set_xscale("log")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    for yi, c in zip(y, currents):
        ax.text(c * 1.08, yi, f"{c} A", va="center", fontsize=8)
    ax.set_xlim(5, 250)
    ax.set_xlabel("额定电流 (A，对数坐标)")
    ax.set_title("保护配合：AC 输入 / 48V 主母线 / 驱动器支路")
    ax.grid(True, axis="x", which="both", ls=":", alpha=0.4)
    fig.savefig(FIG / "02_protection_coordination.png", dpi=300)
    plt.close(fig)

    # 3. Startup sequence
    t = np.linspace(0, 8, 800)
    ac = (t >= 0).astype(float)
    pre = ((t >= 0.5) & (t < 4.0)).astype(float)
    cont = (t >= 4.0).astype(float)
    sto = (t >= 4.2).astype(float)
    enable = (t >= 4.4).astype(float)
    fig, ax = plt.subplots(figsize=(10, 4.8), constrained_layout=True)
    for sig, lab, off in [(ac, "AC 输入", 0.0), (pre, "预充继电器", 1.0),
                          (cont, "主接触器", 2.0), (sto, "STO 释放", 3.0),
                          (enable, "驱动器使能", 4.0)]:
        ax.step(t, sig + off, where="post", lw=1.8, label=lab)
    ax.set_yticks([0.5, 1.5, 2.5, 3.5, 4.5])
    ax.set_yticklabels(["AC", "预充", "接触器", "STO", "使能"])
    ax.set_xlabel("时间 t (s)")
    ax.set_title("上电时序：预充 4 s → 主接触器 → STO 释放 → 驱动器使能")
    ax.set_xlim(0, 8)
    ax.set_ylim(-0.3, 5.2)
    ax.grid(True, ls=":", alpha=0.4)
    ax.legend(loc="lower right", ncol=5, fontsize=8)
    fig.savefig(FIG / "03_startup_sequence.png", dpi=300)
    plt.close(fig)


def main() -> None:
    _configure_chinese_font()
    ensure_dirs()
    d = calc()
    n = write_bom()
    write_tables(d)
    make_charts(d)
    print(json.dumps(d["checks"], ensure_ascii=False, indent=2))
    print("BOM rows:", n)


if __name__ == "__main__":
    main()
