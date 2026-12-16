# -*- coding: utf-8 -*-
"""Generate mechanical drawings for the bench DGCMG (assembly + 4 part sheets).

Outputs DXF/SVG/PNG/PDF into hardware/cad/.
"""
from __future__ import annotations

import math
from pathlib import Path

import fitz

from scripts import cad_drawing as cd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "hardware" / "cad"
OUT.mkdir(parents=True, exist_ok=True)


def sheet(w: float, h: float):
    cd.W, cd.H = w, h
    return cd.Drawing()


def border(d, w, h, title: str, drawing_no: str, scale: str, mass: str, sheet_no: str):
    d.rect(8, 8, w - 8, h - 8, "图框")
    d.rect(18, 18, w - 18, h - 18, "图框")
    # zone marks
    for i in range(1, 8):
        x = 18 + (w - 36) * i / 8
        d.line(x, 8, x, 18, "图框")
        d.line(x, h - 18, x, h - 8, "图框")
    for i in range(1, 5):
        y = 18 + (h - 36) * i / 5
        d.line(8, y, 18, y, "图框")
        d.line(w - 18, y, w - 8, y, "图框")
    # title block
    x0, y0, bw, bh = w - 208, 20, 188, 42
    d.rect(x0, y0, x0 + bw, y0 + bh, "表格")
    for yy in (y0 + 22, y0 + 32):
        d.line(x0, yy, x0 + bw, yy, "表格")
    d.line(x0 + 32, y0, x0 + 32, y0 + 22, "表格")
    d.line(x0 + 118, y0, x0 + 118, y0 + 22, "表格")
    d.line(x0 + 150, y0, x0 + 150, y0 + 22, "表格")
    d.text(x0 + 8, y0 + 36, drawing_no, h=4.0, align="left", valign="middle", bold=True)
    d.text(x0 + 36, y0 + 27, title, h=3.6, align="left", valign="middle", bold=True)
    d.text(x0 + 36, y0 + 17, f"比例 {scale}", h=2.6, align="left", valign="middle")
    d.text(x0 + 121, y0 + 17, f"质量 {mass}", h=2.6, align="left", valign="middle")
    d.text(x0 + 154, y0 + 17, "版本 A", h=2.6, align="left", valign="middle")
    d.text(x0 + 6, y0 + 7, "设计：________", h=2.6, align="left", valign="middle")
    d.text(x0 + 70, y0 + 7, "审核：________", h=2.6, align="left", valign="middle")
    d.text(x0 + 136, y0 + 7, "2026-12-17", h=2.6, align="left", valign="middle")
    d.text(x0 + 6, y0 + 33, "双框架 CMG 船舶减摇装置", h=2.8, align="left", valign="middle")
    d.text(x0 + 6, y0 + 2, f"共 5 张 第 {sheet_no} 张", h=2.4, align="left", valign="bottom")
    d.text(24, h - 12, "单位：mm；未注公差按 GB/T 1804-m；未注圆角 R2", h=2.4, align="left", valign="middle")


def bom_table(d, x0, y0, rows):
    widths = [10, 20, 38, 62, 26, 10, 12, 12]
    headers = ["序号", "图号", "名称", "规格/型号", "材料", "数量", "单件", "总重"]
    row_h = 8.0
    head_h = 11.0
    total_w = sum(widths)
    d.rect(x0, y0 - head_h, x0 + total_w, y0, "表格")
    d.text(x0 + total_w / 2, y0 - head_h / 2, "机械 BOM（台架配置）", h=3.0, align="center", valign="middle", bold=True)
    y = y0 - head_h
    x = x0
    for w, htext in zip(widths, headers):
        d.rect(x, y - row_h, x + w, y, "表格")
        d.text(x + w / 2, y - row_h / 2, htext, h=2.4, align="center", valign="middle")
        x += w
    yy = y - row_h
    for r in rows:
        x = x0
        vals = [r[0], r[1], r[2], r[3], r[4], str(r[5]), f"{r[6]:.2f}", f"{r[5] * r[6]:.1f}"]
        for w, val in zip(widths, vals):
            d.rect(x, yy - row_h, x + w, yy, "表格")
            d.text(x + 1.2, yy - row_h / 2, val, h=2.15, align="left",
                   valign="middle") if w > 12 else d.text(x + w / 2, yy - row_h / 2, val, h=2.15,
                                                         align="center", valign="middle")
            x += w
        yy -= row_h
    return yy


def assembly():
    w, h = 841.0, 594.0
    d = sheet(w, h)
    border(d, w, h, "双框架 CMG 船舶减摇装置 机械装配图", "CMG-ME-001", "1:2", "134.8 kg", "1")
    s = 0.48
    fx, fy = 150.0, 350.0  # front: x center, base bottom (y up)
    tx, ty = 150.0, 150.0  # top: x center, y center
    lx, ly = 430.0, 350.0  # left: y center, base bottom

    def X(x):
        return fx + x * s

    def Y(z):
        return fy + z * s

    # ---------------- front view ----------------
    d.text(fx, 567, "主视图", h=4.5, align="center", valign="middle", bold=True)
    d.text(fx + 38, 567, "（外形）", h=2.5, align="center", valign="middle")
    d.rect(X(-240), Y(0), X(240), Y(20), "轮廓")  # base
    d.rect(X(-90), Y(20), X(90), Y(40), "轮廓")  # bearing
    d.rect(X(-80), Y(40), X(80), Y(52), "轮廓")  # flange
    d.line(X(-240), Y(20), X(240), Y(20), "轮廓")
    for sx in (-1, 1):
        d.rect(X(sx * 220), Y(52), X(sx * 200), Y(400), "轮廓")
        d.rect(X(sx * 175), Y(110), X(sx * 155), Y(340), "轮廓")
    d.rect(X(-200), Y(380), X(200), Y(400), "轮廓")
    d.rect(X(-200), Y(52), X(200), Y(72), "轮廓")
    # crossbars front/back
    d.rect(X(-155), Y(185), X(155), Y(265), "轮廓")
    # flywheel
    d.circle(X(0), Y(225), 150 * s, "轮廓")
    d.circle(X(0), Y(225), 80 * s, "轮廓")
    d.circle(X(0), Y(225), 40 * s, "轮廓")
    d.circle(X(0), Y(225), 20 * s, "轮廓")
    d.cross(X(0), Y(225), 160 * s)
    # shaft / ear shafts schematic
    for sx in (-1, 1):
        d.line(X(sx * 170), Y(205), X(sx * 200), Y(205), "虚线")
        d.line(X(sx * 170), Y(245), X(sx * 200), Y(245), "虚线")
    # base mounting holes (front hidden)
    for sx in (-1, 1):
        d.line(X(sx * 200), Y(0), X(sx * 200), Y(20), "虚线")
    # dimensions
    d.dim_h(X(-240), Y(0), X(240), Y(0), Y(-22), "480", h=3.0)
    d.dim_h(X(-220), Y(400), X(220), Y(400), Y(436), "440", h=3.0)
    d.dim_v(X(-240), Y(0), X(-240), Y(400), X(-282), "400", side="left", h=3.0)
    d.dim_v(X(240), Y(20), X(240), Y(400), X(276), "380", side="right", h=3.0)
    d.dim_h(X(-175), Y(110), X(175), Y(110), Y(92), "350", h=2.8)
    d.dim_v(X(170), Y(110), X(170), Y(340), X(196), "230", side="right", h=2.6)
    d.callout("飞轮 φ300×40", X(110), Y(250), X(98), Y(220), h=2.7)
    d.text(fx, 553, "内框 350×190×230；外框 440×320×348", h=2.4, align="center", valign="middle")

    # balloons (subset)
    for num, bx, by, px, py in [
        (1, X(-300), Y(30), X(-225), Y(10)),
        (4, X(300), Y(390), X(215), Y(350)),
        (5, X(-300), Y(300), X(-160), Y(300)),
        (6, X(300), Y(260), X(110), Y(280)),
        (9, X(300), Y(170), X(200), Y(180)),
        (16, X(-300), Y(80), X(-80), Y(30)),
    ]:
        d.balloon(num, bx, by, px, py, r=4.6)

    # ---------------- top view ----------------
    d.text(tx, 330, "俯视图", h=4.2, align="center", valign="middle", bold=True)
    d.rect(tx - 240 * s, ty - 240 * s, tx + 240 * s, ty + 240 * s, "轮廓")  # base square
    d.rect(tx - 220 * s, ty - 160 * s, tx + 220 * s, ty + 160 * s, "轮廓")  # outer
    for sx in (-1, 1):
        d.rect(tx + sx * 220 * s, ty - 160 * s, tx + sx * 200 * s, ty + 160 * s, "轮廓")
        d.rect(tx + sx * 175 * s, ty - 95 * s, tx + sx * 155 * s, ty + 95 * s, "轮廓")
    d.rect(tx - 200 * s, ty - 160 * s, tx + 200 * s, ty - 140 * s, "轮廓")
    d.rect(tx - 200 * s, ty + 140 * s, tx + 200 * s, ty + 160 * s, "轮廓")
    # inner crossbars
    for sy in (-1, 1):
        d.rect(tx - 155 * s, ty + sy * 75 * s, tx + 155 * s, ty + sy * 65 * s, "轮廓")
    d.rect(tx - 150 * s, ty - 20 * s, tx + 150 * s, ty + 20 * s, "轮廓")  # flywheel edge
    d.rect(tx - 40 * s, ty - 40 * s, tx + 40 * s, ty + 40 * s, "轮廓")  # hub
    d.rect(tx - 20 * s, ty - 60 * s, tx + 20 * s, ty + 60 * s, "虚线")  # shaft
    # bolt holes
    for sx in (-1, 1):
        for sy in (-1, 1):
            d.circle(tx + sx * 200 * s, ty + sy * 200 * s, 9 * s, "轮廓")
            d.cross(tx + sx * 200 * s, ty + sy * 200 * s, 14 * s)
    d.cross(tx, ty, 250 * s)
    d.dim_h(tx - 240 * s, ty - 240 * s, tx + 240 * s, ty - 240 * s, ty - 265 * s, "480", h=2.8)
    d.dim_h(tx - 220 * s, ty + 160 * s, tx + 220 * s, ty + 160 * s, ty + 190 * s, "440", h=2.8)
    d.dim_v(tx + 220 * s, ty - 160 * s, tx + 220 * s, ty + 160 * s, tx + 250 * s, "320", side="right", h=2.8)
    d.text(tx, ty - 215 * s, "4×φ18 安装孔，孔距 400×400", h=2.4, align="center", valign="middle")
    d.text(tx, 328, "飞轮宽 40；内框深 190；外框深 320", h=2.4, align="center", valign="middle")

    # ---------------- left view ----------------
    d.text(lx, 567, "左视图（拆去左立板）", h=3.8, align="center", valign="middle", bold=True)
    d.rect(lx - 240 * s, ly, lx + 240 * s, ly + 20 * s, "轮廓")
    d.rect(lx - 160 * s, ly + 52 * s, lx + 160 * s, ly + 400 * s, "轮廓")
    d.rect(lx - 95 * s, ly + 110 * s, lx + 95 * s, ly + 340 * s, "轮廓")
    d.circle(lx, ly + 225 * s, 150 * s, "轮廓")
    d.circle(lx, ly + 225 * s, 80 * s, "轮廓")
    d.circle(lx, ly + 225 * s, 40 * s, "轮廓")
    d.rect(lx - 40 * s, ly + 20 * s, lx + 40 * s, ly + 52 * s, "虚线")
    d.cross(lx, ly + 225 * s, 160 * s)
    d.dim_h(lx - 160 * s, ly + 400 * s, lx + 160 * s, ly + 400 * s, ly + 438 * s, "320", h=2.8)
    d.dim_v(lx + 160 * s, ly + 52 * s, lx + 160 * s, ly + 400 * s, lx + 195 * s, "348", side="right", h=2.8)
    d.dim_h(lx - 240 * s, ly, lx + 240 * s, ly, ly - 24 * s, "480", h=2.8)
    d.callout("飞轮 φ300", lx + 110 * s, ly + 350 * s, lx + 95 * s, ly + 280 * s, h=2.5)
    d.callout("内框 190×230", lx - 120 * s, ly + 160 * s, lx - 70 * s, ly + 170 * s, h=2.4)

    # ---------------- BOM ----------------
    bom_rows = [
        ("01", "CMG-01", "底板", "480×480×20", "Q235A", 1, 36.17),
        ("02", "CMG-02", "转台轴承", "φ180/φ100×20", "GCr15", 1, 3.00),
        ("03", "CMG-03", "转台法兰", "φ160×12", "45钢", 1, 1.89),
        ("04", "CMG-04", "外框架", "440×320×348", "6061-T6", 1, 25.85),
        ("05", "CMG-05", "内框架", "350×190×230", "6061-T6", 1, 7.40),
        ("06", "CMG-06", "飞轮", "φ300×40", "40Cr", 1, 22.20),
        ("07", "CMG-07", "飞轮轮毂", "φ80/φ40×80", "40Cr", 1, 2.37),
        ("08", "CMG-08", "飞轮主轴", "φ40×260", "40Cr", 1, 2.56),
        ("09", "CMG-09", "深沟球轴承", "6008-2RS", "GCr15", 4, 0.14),
        ("10", "CMG-10", "轴承端盖", "φ90×12", "6061-T6", 4, 0.22),
        ("11", "CMG-11", "飞轮伺服", "2.0 kW/3000 r/min", "成品", 1, 5.50),
        ("12", "CMG-12", "编码器", "φ50×20", "成品", 1, 0.30),
        ("13", "CMG-13", "内框驱动", "400 W+50:1", "成品", 1, 6.00),
        ("14", "CMG-14", "内框耳轴", "φ40×60", "40Cr", 2, 0.59),
        ("15", "CMG-15", "平键", "12×8×80", "45钢", 1, 0.06),
        ("16", "CMG-16", "外框驱动", "750 W+50:1", "成品", 1, 8.00),
        ("17", "CMG-17", "调整垫片", "0.1/0.2/0.3", "304", 1, 0.05),
        ("18", "CMG-18", "防护罩", "2 mm 304+PC窗", "304/PC", 1, 8.00),
        ("19", "CMG-19", "限位/缓冲", "±60°/±90°", "304/PU", 4, 0.12),
        ("20", "CMG-20", "紧固件", "M6~M12 10.9", "合金钢", 1, 1.50),
        ("21", "CMG-21", "线缆/拖链", "屏蔽线+拖链", "成品", 1, 0.80),
    ]
    end_y = bom_table(d, 588, 542, bom_rows)
    d.text(590, end_y - 10, "总质量约 134.8 kg（不含控制柜）", h=2.6, align="left", valign="middle")

    # technical requirements
    tech = [
        "1. 外框、内框架 6061-T6 焊后去应力并精加工；轴承孔同轴度 φ0.02。",
        "2. 飞轮 40Cr 调质；动平衡 G2.5，残余不平衡量 ≤1.5 g·mm。",
        "3. 飞轮与主轴 12×8×80 平键；轮毂端面跳动 ≤0.02；主轴轴颈 Ra0.8。",
        "4. 6008-2RS 采用 H7/k6；端盖与轴承间配 0.1~0.3 mm 调整垫片。",
        "5. 外框绕 Z 轴 ±60°，内框绕 X 轴 ±90°；限位块与聚氨酯缓冲可调。",
        "6. 飞轮额定 3000 r/min；h=79 N·m·s；仅作台架演示，不得超速。",
        "7. 防护罩覆盖前后开口；未装防护罩、未做动平衡不得升速。",
        "8. 外框 750 W+50:1、内框 400 W+50:1、飞轮 2.0 kW 伺服；接线见电气图。",
        "9. 装配后手动盘车灵活无卡滞；所有紧固件按扭矩表并涂螺纹胶。",
    ]
    y = end_y - 26
    d.text(590, y, "技术要求", h=3.2, align="left", valign="middle", bold=True)
    y -= 10
    for line in tech:
        d.text(590, y, line, h=2.3, align="left", valign="middle")
        y -= 8.2
    d.text(590, y - 4, "注：本图为台架演示配置；全尺寸 h=750 目标见设计说明第 4 节。", h=2.3, align="left", valign="middle")

    save(d, "CMG机械装配图_A1")


def part_flywheel():
    w, h = 420.0, 297.0
    d = sheet(w, h)
    border(d, w, h, "飞轮零件图", "CMG-06", "1:2", "22.2 kg", "2")
    cx, cy, s = 120.0, 175.0, 0.50
    d.text(cx, 268, "主视图", h=3.8, align="center", valign="middle", bold=True)
    d.circle(cx, cy, 150 * s, "轮廓")
    d.circle(cx, cy, 40 * s, "轮廓")
    d.circle(cx, cy, 20 * s, "轮廓")
    d.cross(cx, cy, 170 * s)
    # keyway at 12 o'clock on hub
    d.rect(cx - 12 * s / 2, cy + 20 * s, cx + 12 * s / 2, cy + 25 * s, "轮廓")
    d.callout("外圆 φ300", 28, 238, cx - 55, cy + 50, h=2.8)
    d.dim_h(cx - 40 * s, cy + 40 * s, cx + 40 * s, cy + 40 * s, cy + 108 * s, "φ80", h=2.6)
    d.dim_h(cx - 20 * s, cy + 20 * s, cx + 20 * s, cy + 20 * s, cy + 128 * s, "φ40 H7", h=2.6)
    d.callout("键槽 12×4.0", cx + 35 * s, cy + 60 * s, cx + 6 * s, cy + 23 * s, h=2.4)
    # section side view
    sx, sy = 300.0, 175.0
    d.text(sx, 268, "A-A 剖视", h=3.8, align="center", valign="middle", bold=True)
    d.rect(sx - 20 * s, sy - 150 * s, sx + 20 * s, sy + 150 * s, "轮廓")
    d.rect(sx - 40 * s, sy - 40 * s, sx + 40 * s, sy + 40 * s, "轮廓")
    d.rect(sx - 20 * s, sy - 20 * s, sx + 20 * s, sy + 20 * s, "轮廓")
    d.hatch_rect(sx - 20 * s, sy + 40 * s, sx + 20 * s, sy + 150 * s, spacing=2.2, angle=45)
    d.hatch_rect(sx - 20 * s, sy - 150 * s, sx + 20 * s, sy - 40 * s, spacing=2.2, angle=45)
    d.hatch_rect(sx - 40 * s, sy + 20 * s, sx - 20 * s, sy + 40 * s, spacing=2.2, angle=45)
    d.hatch_rect(sx + 20 * s, sy + 20 * s, sx + 40 * s, sy + 40 * s, spacing=2.2, angle=45)
    d.hatch_rect(sx - 40 * s, sy - 40 * s, sx - 20 * s, sy - 20 * s, spacing=2.2, angle=45)
    d.hatch_rect(sx + 20 * s, sy - 40 * s, sx + 40 * s, sy - 20 * s, spacing=2.2, angle=45)
    d.center_h(sx - 55 * s, sx + 55 * s, sy)
    d.center_v(sx, sy - 165 * s, sy + 165 * s)
    d.dim_h(sx - 20 * s, sy - 150 * s, sx + 20 * s, sy - 150 * s, sy - 165 * s, "40", h=2.8)
    d.dim_h(sx - 40 * s, sy + 40 * s, sx + 40 * s, sy + 40 * s, sy + 170 * s, "80", h=2.8)
    d.dim_v(sx + 40 * s, sy - 150 * s, sx + 40 * s, sy + 150 * s, sx + 60 * s, "φ300", side="right", h=2.8)
    # notes
    notes = (
        "技术要求：\n"
        "1. 材料 40Cr，调质 HB 241~286。\n"
        "2. 外圆 φ300 对基准 A 跳动≤0.03；两端面平行度≤0.02。\n"
        "3. 孔 φ40 H7，键槽 12×4.0，对称度 0.02。\n"
        "4. 动平衡 G2.5，残余不平衡量≤1.5 g·mm。\n"
        "5. 未注倒角 C1，去毛刺；表面发黑。"
    )
    d.text(28, 92, notes, h=2.6, align="left", valign="top")
    save(d, "CMG-06_飞轮零件图_A3")


def part_frames():
    w, h = 420.0, 297.0
    # outer frame
    d = sheet(w, h)
    border(d, w, h, "外框架焊接件", "CMG-04", "1:2.5", "25.9 kg", "3")
    s = 0.38
    cx, cy = 125.0, 110.0
    d.text(cx, 270, "主视图", h=3.6, align="center", valign="middle", bold=True)
    # outer frame 440 x 348, origin bottom
    d.rect(cx - 220 * s, cy, cx + 220 * s, cy + 348 * s, "轮廓")
    for sx in (-1, 1):
        d.rect(cx + sx * 220 * s, cy, cx + sx * 200 * s, cy + 348 * s, "轮廓")
        # bearing hole center at z=225-52=173 from bottom
        d.circle(cx + sx * 210 * s, cy + 173 * s, 34 * s, "轮廓")
        d.cross(cx + sx * 210 * s, cy + 173 * s, 42 * s)
    d.rect(cx - 200 * s, cy, cx + 200 * s, cy + 20 * s, "轮廓")
    d.rect(cx - 200 * s, cy + 328 * s, cx + 200 * s, cy + 348 * s, "轮廓")
    d.dim_h(cx - 220 * s, cy, cx + 220 * s, cy, cy - 20 * s, "440", h=2.8)
    d.dim_v(cx - 220 * s, cy, cx - 220 * s, cy + 348 * s, cx - 270 * s, "348", side="left", h=2.8)
    d.dim_h(cx - 200 * s, cy + 348 * s, cx + 200 * s, cy + 348 * s, cy + 380 * s, "400", h=2.8)
    d.callout("2×φ68H7 轴承孔，同轴φ0.02", cx + 210 * s, cy + 210 * s, cx + 210 * s, cy + 173 * s, h=2.4)
    # top view
    tx, ty, ss = 315.0, 170.0, 0.38
    d.text(tx, 250, "俯视图", h=3.4, align="center", valign="middle", bold=True)
    d.rect(tx - 220 * ss, ty - 160 * ss, tx + 220 * ss, ty + 160 * ss, "轮廓")
    for sx in (-1, 1):
        d.rect(tx + sx * 220 * ss, ty - 160 * ss, tx + sx * 200 * ss, ty + 160 * ss, "轮廓")
    d.dim_h(tx - 220 * ss, ty - 160 * ss, tx + 220 * ss, ty - 160 * ss, ty - 190 * ss, "440", h=2.5)
    d.dim_v(tx - 220 * ss, ty - 160 * ss, tx - 220 * ss, ty + 160 * ss, tx - 250 * ss, "320", side="left", h=2.5)
    notes = (
        "1. 6061-T6 板材，焊接后去应力；\n"
        "2. 两侧板轴承孔同轴度 φ0.02，\n"
        "   轴线对底面垂直度 0.05/100；\n"
        "3. 焊缝按 GB/T 12467 二级，\n"
        "   焊后表面阳极氧化；\n"
        "4. 未注尺寸公差 GB/T 1804-m；\n"
        "5. 与转台法兰 8×M8 连接。"
    )
    d.text(228, 96, notes, h=2.5, align="left", valign="top")
    save(d, "CMG-04_外框架零件图_A3")

    # inner frame
    d = sheet(w, h)
    border(d, w, h, "内框架加工件", "CMG-05", "1:2.5", "7.4 kg", "4")
    s = 0.48
    cx, cy = 130.0, 120.0
    d.text(cx, 270, "主视图", h=3.6, align="center", valign="middle", bold=True)
    d.rect(cx - 175 * s, cy, cx - 155 * s, cy + 230 * s, "轮廓")
    d.rect(cx + 155 * s, cy, cx + 175 * s, cy + 230 * s, "轮廓")
    d.rect(cx - 155 * s, cy + 75 * s, cx + 155 * s, cy + 155 * s, "轮廓")
    d.circle(cx, cy + 115 * s, 34 * s, "轮廓")
    d.cross(cx, cy + 115 * s, 42 * s)
    d.dim_h(cx - 175 * s, cy, cx + 175 * s, cy, cy - 20 * s, "350", h=2.8)
    d.dim_v(cx - 175 * s, cy, cx - 175 * s, cy + 230 * s, cx - 210 * s, "230", side="left", h=2.8)
    d.dim_h(cx - 155 * s, cy + 155 * s, cx + 155 * s, cy + 155 * s, cy + 195 * s, "310", h=2.6)
    d.callout("飞轮轴承孔 2×φ68H7", cx + 60 * s, cy + 210 * s, cx, cy + 115 * s, h=2.4)
    # top view
    tx, ty, ss = 305.0, 165.0, 0.44
    d.text(tx, 250, "俯视图", h=3.3, align="center", valign="middle", bold=True)
    d.rect(tx - 175 * ss, ty - 95 * ss, tx + 175 * ss, ty + 95 * ss, "轮廓")
    for sx in (-1, 1):
        d.rect(tx + sx * 175 * ss, ty - 95 * ss, tx + sx * 155 * ss, ty + 95 * ss, "轮廓")
    for sy in (-1, 1):
        d.rect(tx - 155 * ss, ty + sy * 75 * ss, tx + 155 * ss, ty + sy * 65 * ss, "轮廓")
        d.rect(tx - 34 * ss, ty + sy * 85 * ss, tx + 34 * ss, ty + sy * 65 * ss, "轮廓")
    d.dim_h(tx - 175 * ss, ty - 95 * ss, tx + 175 * ss, ty - 95 * ss, ty - 120 * ss, "350", h=2.4)
    d.dim_v(tx - 175 * ss, ty - 95 * ss, tx - 175 * ss, ty + 95 * ss, tx - 205 * ss, "190", side="left", h=2.4)
    notes = (
        "1. 6061-T6 整体加工；\n"
        "2. 两侧 φ68H7 轴承孔同轴 φ0.02；\n"
        "3. 内框绕 X 轴 ±90°，与飞轮\n"
        "   最小间隙 ≥5 mm；\n"
        "4. 去毛刺、阳极氧化；\n"
        "5. 耳轴孔 φ40H7，与耳轴 k6 配合。"
    )
    d.text(228, 94, notes, h=2.5, align="left", valign="top")
    save(d, "CMG-05_内框架零件图_A3")


def part_shaft():
    w, h = 420.0, 297.0
    d = sheet(w, h)
    border(d, w, h, "飞轮主轴零件图", "CMG-08", "1:1", "2.6 kg", "5")
    s = 0.95
    cx, cy = 150.0, 180.0
    # shaft horizontal, total 260 mm
    x0 = cx - 130 * s
    x1 = cx + 130 * s
    ytop = cy + 20 * s
    ybot = cy - 20 * s
    d.rect(x0, ybot, x1, ytop, "轮廓")
    # bearing seats 30 long at both ends
    for xx in (x0, x1 - 30 * s):
        d.rect(xx, ybot, xx + 30 * s, ytop, "轮廓")
    # keyway 80 long at center
    d.rect(cx - 40 * s, ytop - 8 * s, cx + 40 * s, ytop, "轮廓")
    d.center_h(x0 - 10, x1 + 10, cy)
    d.dim_h(x0, ybot, x1, ybot, cy - 55 * s, "260", h=3.0)
    d.dim_h(x0, ytop, x0 + 30 * s, ytop, cy + 55 * s, "30", h=2.6)
    d.dim_h(cx - 40 * s, ytop - 8 * s, cx + 40 * s, ytop - 8 * s, cy + 80 * s, "80", h=2.6)
    d.callout("键槽 12×8", cx + 42 * s, cy + 52 * s, cx + 36 * s, cy + 13 * s, h=2.6)
    d.callout("2×φ40k6 轴颈", x0 + 8 * s, cy - 50 * s, x0 + 15 * s, cy - 20 * s, h=2.4)
    d.callout("φ40h6", cx + 10 * s, cy - 50 * s, cx + 10 * s, cy - 20 * s, h=2.4)
    d.text(28, 112, "技术要求：", h=3.0, align="left", valign="middle", bold=True)
    notes = (
        "1. 材料 40Cr，调质 HB 241~286；\n"
        "2. 两轴颈 φ40k6，同轴度 φ0.01，Ra0.8；\n"
        "3. 键槽 12×8×80，对称度 0.02；\n"
        "4. 锐边倒钝，未注倒角 C1；\n"
        "5. 与飞轮轮毂 H7/h6 配合，端面紧固；\n"
        "6. 装配前磁粉探伤，不得有裂纹。"
    )
    d.text(28, 98, notes, h=2.5, align="left", valign="top")
    save(d, "CMG-08_主轴零件图_A3")


def save(d, name: str):
    dxf = OUT / f"{name}.dxf"
    svg = OUT / f"{name}.svg"
    d.save_dxf(dxf)
    d.save_svg(svg)
    doc = fitz.open(svg)
    page = doc[0]
    pix = page.get_pixmap(matrix=fitz.Matrix(2.4, 2.4))
    png = OUT / f"{name}.png"
    pix.save(png)
    pdf = OUT / f"{name}.pdf"
    pdf_doc = fitz.open("pdf", doc.convert_to_pdf())
    pdf_doc.save(pdf)
    pdf_doc.close()
    doc.close()
    print("saved", name, "entities", len(d.ents))


def main():
    assembly()
    part_flywheel()
    part_frames()
    part_shaft()


if __name__ == "__main__":
    main()
