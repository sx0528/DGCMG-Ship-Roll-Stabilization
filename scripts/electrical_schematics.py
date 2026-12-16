# -*- coding: utf-8 -*-
"""Scheme-level electrical schematics for the CMG bench.

The sheets are drawn as vector SVG/PDF/PNG (no PCB layout).
Run: python -m scripts.electrical_schematics
"""
from __future__ import annotations

import html
import math
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
ELEC = ROOT / "hardware" / "electrical" / "schematics" / "block_diagrams"
ELEC.mkdir(parents=True, exist_ok=True)

W, H = 594.0, 420.0  # A2 landscape, mm
FONT = "Microsoft YaHei, SimSun, sans-serif"

COL = {
    "ink": "#111111",
    "frame": "#111111",
    "grid": "#b8b8b8",
    "power": "#c00000",
    "power_neg": "#1f4e79",
    "ac": "#b45f06",
    "safety": "#e07b00",
    "signal": "#1f6f3f",
    "control": "#2f5597",
    "fill": "#f6f8fb",
    "fill2": "#eef4fb",
    "fill3": "#fff7e6",
    "fill4": "#f3fbf4",
}


class Sheet:
    def __init__(self, drawing_no: str, title: str, sheet_no: int, total: int, subtitle: str = ""):
        self.drawing_no = drawing_no
        self.title = title
        self.sheet_no = sheet_no
        self.total = total
        self.subtitle = subtitle
        self.parts: list[str] = []

    # ---------- primitives ----------
    def line(self, x1, y1, x2, y2, color=None, width=0.35, dash=None):
        color = color or COL["ink"]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<line x1="{x1:.2f}" y1="{H-y1:.2f}" x2="{x2:.2f}" y2="{H-y2:.2f}" '
            f'stroke="{color}" stroke-width="{width}"{da} stroke-linecap="round"/>'
        )

    def poly(self, pts, color=None, width=0.45, fill="none", dash=None, close=False):
        color = color or COL["ink"]
        p = " ".join(f"{x:.2f},{H-y:.2f}" for x, y in pts)
        tag = "polygon" if close else "polyline"
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<{tag} points="{p}" fill="{fill}" stroke="{color}" stroke-width="{width}"'
            f'{da} stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def rect(self, x1, y1, x2, y2, fill="none", stroke=None, width=0.35, rx=0.0):
        stroke = stroke or COL["ink"]
        self.parts.append(
            f'<rect x="{min(x1,x2):.2f}" y="{H-max(y1,y2):.2f}" width="{abs(x2-x1):.2f}" '
            f'height="{abs(y2-y1):.2f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
        )

    def circle(self, cx, cy, r, fill="none", stroke=None, width=0.35):
        stroke = stroke or COL["ink"]
        self.parts.append(
            f'<circle cx="{cx:.2f}" cy="{H-cy:.2f}" r="{r:.2f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"/>'
        )

    def text(self, x, y, s, size=3.2, color=None, anchor="start", weight="normal", rotate=0):
        color = color or COL["ink"]
        s = html.escape(str(s))
        tr = f' transform="rotate({-rotate} {x:.2f} {H-y:.2f})"' if rotate else ""
        self.parts.append(
            f'<text x="{x:.2f}" y="{H-y:.2f}" font-family="{FONT}" font-size="{size}" '
            f'fill="{color}" text-anchor="{anchor}" font-weight="{weight}" '
            f'dominant-baseline="middle"{tr}>{s}</text>'
        )

    def dot(self, x, y, color=None, r=1.0):
        self.circle(x, y, r, fill=color or COL["ink"], stroke=color or COL["ink"], width=0.15)

    def wire(self, pts, color=None, width=0.55, dash=None, joints=True):
        self.poly(pts, color=color or COL["ink"], width=width, dash=dash)
        if joints:
            for x, y in pts[1:-1]:
                self.dot(x, y, color or COL["ink"], 0.75)

    def arrow(self, x1, y1, x2, y2, color=None, width=0.45, head=2.2):
        color = color or COL["ink"]
        self.line(x1, y1, x2, y2, color, width)
        ang = math.atan2(y2 - y1, x2 - x1)
        for d in (2.6, -2.6):
            xa = x2 - head * math.cos(ang + math.radians(d))
            ya = y2 - head * math.sin(ang + math.radians(d))
            self.line(x2, y2, xa, ya, color, width)

    # ---------- symbols ----------
    def ground(self, x, y, color=None):
        color = color or COL["ink"]
        self.line(x, y, x, y - 3, color, 0.5)
        for i, w in enumerate((6, 4, 2)):
            yy = y - 3 - i * 1.2
            self.line(x - w / 2, yy, x + w / 2, yy, color, 0.45)

    def resistor(self, x, y, horizontal=True, label="", color=None):
        color = color or COL["ink"]
        if horizontal:
            self.rect(x, y - 1.6, x + 11, y + 1.6, fill="#fff", stroke=color, width=0.45)
            if label:
                self.text(x + 5.5, y + 4.2, label, 2.5, color, "middle")
        else:
            self.rect(x - 1.6, y, x + 1.6, y + 11, fill="#fff", stroke=color, width=0.45)
            if label:
                self.text(x + 3.2, y + 5.5, label, 2.5, color)

    def fuse(self, x, y, vertical=False, label="", color=None):
        color = color or COL["ink"]
        if vertical:
            self.rect(x - 2.0, y, x + 2.0, y + 11, fill="#fff", stroke=color, width=0.45)
            self.line(x, y, x, y + 11, color, 0.35)
            if label:
                self.text(x - 3.2, y + 5.5, label, 2.4, color, "end")
        else:
            self.rect(x, y - 2.0, x + 11, y + 2.0, fill="#fff", stroke=color, width=0.45)
            self.line(x, y, x + 11, y, color, 0.35)
            if label:
                self.text(x + 5.5, y + 4.5, label, 2.4, color, "middle")

    def switch(self, x, y, label="", color=None, closed=False):
        """SPST contact, terminals at (x,y) and (x+10,y)."""
        color = color or COL["ink"]
        self.line(x, y, x + 1.5, y, color, 0.45)
        self.line(x + 8.5, y, x + 10, y, color, 0.45)
        if closed:
            self.line(x + 1.5, y, x + 8.5, y, color, 0.45)
        else:
            self.line(x + 1.5, y, x + 8.0, y + 4.2, color, 0.45)
        self.dot(x + 1.5, y, color, 0.6)
        self.dot(x + 8.5, y, color, 0.6)
        if label:
            self.text(x + 5, y + 6.0, label, 2.4, color, "middle")

    def capacitor(self, x, y, vertical=True, label="", color=None):
        color = color or COL["ink"]
        if vertical:
            self.line(x - 4, y, x + 4, y, color, 0.5)
            self.line(x - 4, y - 1.4, x + 4, y - 1.4, color, 0.5)
            if label:
                self.text(x + 5.5, y - 0.7, label, 2.4, color)
        else:
            self.line(x, y - 4, x, y + 4, color, 0.5)
            self.line(x + 1.4, y - 4, x + 1.4, y + 4, color, 0.5)
            if label:
                self.text(x + 3, y - 5, label, 2.4, color)

    def connector(self, x, y, w, h, label="", pins=None, color=None):
        self.rect(x, y, x + w, y + h, fill="#fff", stroke=color or COL["ink"], width=0.45, rx=1.2)
        if label:
            self.text(x + w / 2, y + h - 4, label, 2.6, color or COL["ink"], "middle", "bold")
        if pins:
            n = len(pins)
            for i, p in enumerate(pins):
                px = x + w / 2 + (i - (n - 1) / 2) * 5.5
                self.circle(px, y + 4, 1.1, fill="#fff", stroke=color or COL["ink"], width=0.3)
                self.text(px, y - 2.2, p, 2.1, color or COL["ink"], "middle")

    # ---------- blocks ----------
    def box(self, x1, y1, x2, y2, title, lines=None, fill=None, stroke=None,
            title_color=None, title_h=9.5, size=2.6, title_size=3.4):
        fill = fill or COL["fill"]
        stroke = stroke or COL["ink"]
        self.rect(x1, y1, x2, y2, fill=fill, stroke=stroke, width=0.55, rx=2.0)
        self.rect(x1, y2 - title_h, x2, y2, fill=stroke, stroke=stroke, width=0.2, rx=1.4)
        self.text((x1 + x2) / 2, y2 - title_h / 2, title, title_size,
                  title_color or "#ffffff", "middle", "bold")
        if lines:
            yy = y2 - title_h - 4.2
            for ln in lines:
                self.text(x1 + 3.2, yy, ln, size, size and COL["ink"], "start")
                yy -= size * 1.55

    def pin(self, x, y, label, side="right", color=None, size=2.3):
        color = color or COL["ink"]
        if side == "right":
            self.text(x + 1.5, y, label, size, color, "start")
        elif side == "left":
            self.text(x - 1.5, y, label, size, color, "end")
        elif side == "top":
            self.text(x, y + 1.2, label, size, color, "middle")
        else:
            self.text(x, y - 1.2, label, size, color, "middle")

    def label(self, x, y, s, color=None, size=2.6, anchor="start"):
        self.text(x, y, s, size, color or COL["ink"], anchor)

    # ---------- frame ----------
    def frame(self):
        # Outer and inner border
        self.rect(8, 8, W - 8, H - 8, stroke="#111", width=0.7)
        self.rect(11, 11, W - 11, H - 11, stroke="#111", width=0.35)
        # grid labels
        for i in range(1, 6):
            xx = 11 + i * (W - 22) / 6
            self.line(xx, 8, xx, 11, "#111", 0.25)
            self.text(xx - 5, 9.5, str(i), 2.2, "#666", "middle")
        for ch in "ABCD":
            self.text(9.8, 11 + (ord(ch) - 64) * (H - 22) / 5 if False else 0, "", 2.2)
        self.line(8, H - 8, W - 8, H - 8, "#111", 0.5)
        # title block
        x0, y0, x1, y1 = W - 238, 11, W - 11, 61
        self.rect(x0, y0, x1, y1, fill="#fff", stroke="#111", width=0.5)
        self.line(x0, y1 - 12, x1, y1 - 12, "#111", 0.35)
        self.line(x0, y0 + 14, x1, y0 + 14, "#111", 0.35)
        self.line(x0 + 128, y0, x0 + 128, y1 - 12, "#111", 0.25)
        self.line(x0 + 180, y0, x0 + 180, y1, "#111", 0.25)
        self.text(x0 + 3, y1 - 6, "双框架 CMG 船舶减摇装置 · 电控系统", 3.5, "#111", "start", "bold")
        self.text(x0 + 3, y1 - 17.5, f"图名  {self.title}", 3.0, "#111", "start", "bold")
        self.text(x0 + 3, y0 + 7, f"图号  {self.drawing_no}", 2.8)
        self.text(x0 + 3, y0 + 18, "版本  A", 2.6)
        self.text(x0 + 3, y0 + 26, "图幅  A2", 2.6)
        self.text(x0 + 131, y0 + 18, "设计  ________", 2.5)
        self.text(x0 + 131, y0 + 26, "校核  ________", 2.5)
        self.text(x0 + 183, y0 + 18, "日期  2026-12-17", 2.5)
        self.text(x0 + 183, y0 + 26, f"第 {self.sheet_no} 张 / 共 {self.total} 张", 2.5)
        self.text(14, H - 17, "注：本图为方案级电气原理图，不包含 PCB 布局布线；器件引脚/封装以选型手册和 EDA 复核为准。",
                  2.5, "#444")
        # sheet header
        self.text(18, H - 24, "双框架 CMG 船舶减摇装置 电控系统", 4.8, "#111", "start", "bold")
        if self.subtitle:
            self.text(18, H - 31, self.subtitle, 3.0, "#444")
        self.text(W - 18, H - 24, "电气原理图 · 方案级", 3.2, "#444", "end")

    def save(self, name: str, scale: float = 2.6):
        ELEC.mkdir(parents=True, exist_ok=True)
        svg = ELEC / f"{name}.svg"
        body = "\n".join(self.parts)
        svg.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" '
            f'viewBox="0 0 {W} {H}">\n'
            f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>\n{body}\n</svg>',
            encoding="utf-8",
        )
        doc = fitz.open(svg)
        page = doc[0]
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        pix.save(ELEC / f"{name}.png")
        pdf_doc = fitz.open("pdf", doc.convert_to_pdf())
        pdf_doc.save(ELEC / f"{name}.pdf")
        pdf_doc.close()
        doc.close()
        return svg


def sheet_system() -> Sheet:
    s = Sheet("CMG-EL-01", "系统电气架构图", 1, 6, "AC 输入 / 48V 主母线 / 24V 辅助 / 主控与安全回路")
    s.frame()

    # AC input chain
    s.box(20, 340, 52, 366, "AC 230V", fill="#fff7e6", stroke="#b45f06", title_size=2.8)
    s.switch(55, 353, "S4 32A 隔离开关", color="#b45f06")
    s.fuse(78, 353, label="F9 C32", color="#b45f06")
    s.box(102, 343, 136, 363, "F10 RCD", fill="#fff7e6", stroke="#b45f06", title_size=2.6)
    s.box(142, 340, 196, 366, "FL1 EMI 30A", fill="#fff7e6", stroke="#b45f06", title_size=2.6)
    s.wire([(52, 353), (55, 353)], "#b45f06")
    s.wire([(65, 353), (78, 353)], "#b45f06")
    s.wire([(89, 353), (102, 353)], "#b45f06")
    s.wire([(136, 353), (142, 353)], "#b45f06")
    s.text(70, 369, "230VAC 单相", 2.9, "#b45f06", "middle")

    # 48V PSU and main bus
    s.box(205, 334, 300, 372, "PSU1  48V / 100A / 4.8kW",
          ["230VAC 输入 · PFC", "输出 48V DC，最大 100A"], fill="#fdeeee", stroke=COL["power"], title_size=2.9)
    s.wire([(196, 353), (205, 353)], "#b45f06")
    s.text(250, 378, "AC→DC 主电源", 2.8, COL["power"], "middle")
    s.wire([(250, 334), (250, 326)], COL["power"])
    s.fuse(250, 315, vertical=True, label="F4 125A", color=COL["power"])
    s.wire([(250, 315), (250, 305)], COL["power"])
    s.box(220, 286, 280, 305, "K1 150A 主接触器", fill="#fff", stroke=COL["power"], title_size=2.6)
    s.wire([(250, 286), (250, 278)], COL["power"])
    s.wire([(160, 278), (500, 278)], COL["power"], width=1.4)
    s.text(170, 282, "48V DC 主母线（25 mm²）", 2.8, COL["power"])
    s.box(292, 286, 350, 305, "R1 47Ω/100W + K2", fill="#fff", stroke=COL["safety"], title_size=2.4)
    s.wire([(280, 296), (292, 296)], COL["safety"])
    s.wire([(350, 296), (365, 296), (365, 278)], COL["safety"])
    s.text(321, 310, "预充支路（4 s）", 2.4, COL["safety"], "middle")
    s.ground(170, 270, COL["power_neg"])
    s.text(180, 264, "PE / 机箱地", 2.3, "#555")

    # Three drive branches
    drives = [
        ("DRV1 飞轮伺服 50A", "M1 飞轮 2.0 kW", "F5 63A", 185),
        ("DRV2 外框伺服 25A", "M2 外框 0.75 kW + 50:1", "F6 32A", 255),
        ("DRV3 内框伺服 15A", "M3 内框 0.40 kW + 50:1", "F7 20A", 325),
    ]
    for i, (drv, motor, fuse, x) in enumerate(drives):
        s.wire([(x, 278), (x, 267)], COL["power"])
        s.fuse(x, 256, vertical=True, label=fuse, color=COL["power"])
        s.wire([(x, 256), (x, 250)], COL["power"])
        s.box(x - 34, 220, x + 34, 250, drv, ["48V · CAN · STO"], fill=COL["fill2"],
              stroke=COL["control"], title_size=2.5)
        s.arrow(x, 220, x, 200, COL["control"], 0.45)
        s.box(x - 34, 170, x + 34, 200, motor, ["3×U/V/W + PE", "驱动器内置编码器"], fill=COL["fill4"],
              stroke="#2f6f3f", title_size=2.4)
        s.text(x, 214, f"制动电阻 R{9 + i}", 2.2, "#555", "middle")
    s.box(20, 205, 110, 245, "制动电阻",
          ["R9 飞轮 2Ω/1500W", "R10 外框 10Ω/300W", "R11 内框 20Ω/150W"], fill="#fff",
          stroke="#777", title_size=2.6)
    s.text(65, 198, "接驱动器 P+/PB", 2.2, "#555", "middle")

    # 24V auxiliary PSU
    s.wire([(380, 278), (380, 130)], COL["power_neg"], width=0.65)
    s.box(340, 96, 430, 128, "PSU2  48V→24V / 300W", ["输出 24V 12.5A，隔离"], fill="#eef7ff",
          stroke=COL["power_neg"], title_size=2.6)
    s.wire([(380, 128), (380, 132)], COL["power_neg"])
    s.wire([(340, 132), (565, 132)], COL["power_neg"], width=0.7)
    s.text(440, 136, "24V DC 辅助母线（TB1）", 2.6, COL["power_neg"])

    # Main controller
    s.box(405, 150, 505, 250, "主控板  STM32H743",
          ["FDCAN1 → DRV1/2/3", "FDCAN2 → 上位机/扩展", "SPI1 → ENC1–4", "SPI2 → IMU1",
           "DI/DO → 安全/预充/风扇", "SWD/UART → 调试"], fill=COL["fill"], stroke=COL["control"],
          title_size=2.8)
    s.wire([(450, 132), (450, 150)], COL["power_neg"])
    s.text(456, 142, "24V", 2.2, COL["power_neg"])

    # Encoders / IMU
    s.box(520, 250, 578, 280, "ENC1–4", ["α 外框 / β 内框", "f 飞轮 / φ 平台"], fill=COL["fill4"],
          stroke=COL["signal"], title_size=2.5)
    s.box(520, 205, 578, 235, "IMU1", ["ICM-42688-P", "6 轴，SPI"], fill=COL["fill4"],
          stroke=COL["signal"], title_size=2.5)
    s.wire([(505, 235), (520, 235)], COL["signal"], width=0.45)
    s.wire([(505, 265), (520, 265)], COL["signal"], width=0.45)
    s.wire([(520, 235), (520, 250)], COL["signal"], width=0.45)
    s.text(512, 241, "SPI2", 2.1, COL["signal"])
    s.text(512, 271, "SPI1", 2.1, COL["signal"])
    s.text(550, 292, "3.3V 供电", 2.1, COL["signal"], "middle")

    # Safety chain
    s.box(25, 108, 120, 135, "急停/门开关", ["S1 急停 2NC", "S2/S3 门开关 2NC"], fill="#fff7e6",
          stroke=COL["safety"], title_size=2.6)
    s.wire([(120, 121), (138, 121)], COL["safety"], width=0.6)
    s.box(138, 96, 250, 140, "K3 安全继电器", ["Pilz PNOZ s4 或同级", "双通道，手动复位", "输出 → STO / K1 线圈"],
          fill="#fff3df", stroke=COL["safety"], title_size=2.6)
    s.wire([(250, 118), (275, 118), (275, 132)], COL["safety"], width=0.45, dash="3 2")
    s.text(280, 112, "STO1/2 → 三台驱动器", 2.2, COL["safety"])
    s.text(280, 122, "K1 线圈 → 主接触器", 2.2, COL["safety"])
    s.wire([(190, 140), (190, 148), (405, 148)], "#888", width=0.35, dash="2 2")
    s.text(300, 151, "状态反馈 → 主控 DI（仅监测，不替代安全链）", 2.1, "#666")
    s.wire([(390, 112), (390, 132)], COL["power_neg"], width=0.45)
    s.text(394, 116, "24V", 2.0, COL["power_neg"])

    # Bus / control relationship notes (kept as labels to avoid crossing the drive boxes)
    s.text(430, 260, "CANopen 1 Mbit/s  →  DRV1/2/3", 2.1, COL["signal"])
    s.text(430, 268, "编码器/IMU 反馈 → 主控", 2.1, COL["signal"])

    s.box(20, 70, 320, 90, "说明",
          ["主回路：AC 230V → PSU1 48V/100A → 主接触器 K1 → 三路伺服驱动器；24V 由 PSU2 提供。",
           "安全回路：急停/门开关双通道硬线→K3→STO 与 K1 线圈；主控只监测状态；预充 4 s。"],
          fill="#fff", stroke="#999", title_size=2.6, size=2.2)
    return s


def sheet_main_power_mcu() -> Sheet:
    s = Sheet("CMG-EL-02A", "主控板原理图（一）：电源与 MCU 核心", 2, 6,
              "24V 输入 → 5V → 3.3V；STM32H743VIT6、晶振、复位、SWD/UART")
    s.frame()

    # Power input and regulators
    s.connector(18, 348, 28, 28, "J1 24V IN", pins=["+", "G"])
    s.wire([(46, 364), (56, 364)], COL["power"])
    s.fuse(56, 364, label="F1 3A", color=COL["power"])
    s.wire([(67, 364), (76, 364)], COL["power"])
    s.box(76, 350, 106, 378, "D1 TVS", ["SMBJ33A"], fill="#fff", stroke=COL["power"], title_size=2.4)
    s.wire([(106, 364), (116, 364)], COL["power"])
    s.box(116, 348, 150, 380, "Q1 防反接", ["PMOS + 栅极钳位"], fill="#fff", stroke=COL["power"],
          title_size=2.4, size=2.2)
    s.wire([(150, 364), (168, 364)], COL["power"])
    s.text(158, 372, "+24V", 2.5, COL["power"], "middle", "bold")

    s.box(168, 338, 262, 380, "U2  TPS54360", ["24V→5V / 3.5A", "L1 22µH，D2 B560C"], fill="#fdeeee",
          stroke=COL["power"], title_size=2.7, size=2.2)
    s.wire([(168, 364), (168, 364)], COL["power"])
    s.wire([(262, 352), (280, 352)], COL["power"])
    s.text(271, 358, "5V", 2.5, COL["power"], "middle")
    s.box(280, 338, 372, 380, "U3  TPS62133", ["5V→3.3V / 3A", "L2 2.2µH"], fill="#eef7ff",
          stroke=COL["control"], title_size=2.7, size=2.2)
    s.wire([(318, 338), (318, 300)], COL["power_neg"], width=0.8)
    s.text(324, 314, "3.3V", 2.6, COL["power_neg"], "start", "bold")
    s.wire([(30, 300), (390, 300)], COL["power_neg"], width=0.55)
    s.text(35, 304, "3.3V 数字/模拟电源（磁珠分 VDDA）", 2.3, COL["power_neg"])
    s.circle(408, 300, 2.2, fill="#fff", stroke=COL["power_neg"])
    s.text(408, 306, "TP3V3", 2.2, COL["power_neg"], "middle")

    # MCU
    s.box(150, 132, 360, 312, "U1  STM32H743VIT6  (LQFP100)", [], fill="#f8fbff", stroke=COL["control"],
          title_size=3.3)
    s.text(255, 130, "配置：HSE 8 MHz / LSE 32.768 kHz；SWD 调试；独立看门狗", 2.2, "#555", "middle")
    left = [
        ("VDD / VDDA / VREF+", "3.3V"),
        ("NRST", "复位"),
        ("BOOT0", "10k↓"),
        ("PA13 SWDIO", "J11"),
        ("PA14 SWCLK", "J11"),
        ("OSC_IN / OSC_OUT", "Y1"),
        ("PC14 / PC15", "Y2"),
        ("USART1_TX / RX", "J12"),
        ("ADC1_IN0..2", "电压/NTC"),
        ("GPIO CS1..CS4", "ENC1–4"),
    ]
    for i, (pin, net) in enumerate(left):
        y = 286 - i * 11
        s.text(156, y, f"{pin}  →  {net}", 2.1, COL["ink"], "start")
    right = [
        ("FDCAN1_TX / RX", "U4"),
        ("FDCAN2_TX / RX", "U5"),
        ("SPI1_SCK/MISO/MOSI", "J4–J7"),
        ("SPI2_SCK/MISO/MOSI", "U6"),
        ("IMU_CS / IMU_INT", "J8"),
        ("ENC_CS1..CS4", "J4–J7"),
        ("DI1..DI4", "U11"),
        ("DO1..DO3", "U12"),
        ("SAFETY_FB", "K3"),
        ("PA9/PA10", "USART1"),
    ]
    for i, (pin, net) in enumerate(right):
        y = 286 - i * 11
        s.text(354, y, f"{pin}  →  {net}", 2.1, COL["ink"], "end")
    s.text(255, 176, "Cortex-M7 480 MHz · 2 MB Flash · 1 MB RAM", 2.3, "#555", "middle")
    s.text(255, 166, "2×FDCAN · 6×SPI · 4×UART · 3×ADC · 16 位定时器", 2.2, "#555", "middle")

    # Crystal / reset / boot
    s.box(18, 225, 102, 285, "时钟与复位", ["Y1 8 MHz + 2×22pF", "Y2 32.768 kHz + 2×12pF", "SW1 NRST → GND", "R 10k 上拉 + 100nF"],
          fill="#fff", stroke=COL["control"], title_size=2.5, size=2.2)
    s.wire([(102, 270), (137, 270)], COL["control"], width=0.35)
    s.text(112, 276, "OSC", 2.0, COL["control"])
    s.box(18, 150, 102, 212, "启动配置", ["BOOT0：10k 下拉", "SWD：J11", "UART：J12"], fill="#fff",
          stroke=COL["control"], title_size=2.5, size=2.2)

    # Decoupling
    s.box(150, 78, 360, 118, "去耦与模拟滤波",
          ["VDD ×8：100 nF 靠近引脚；4.7 µF ×4", "VDDA：10 Ω/磁珠 + 1 µF + 100 nF；VREF+ 单独滤波",
           "所有 3.3V 支路 2 A 自恢复保险；3.3V 测试点 TP3V3"], fill="#fff", stroke="#777",
          title_size=2.5, size=2.2)
    s.wire([(318, 300), (318, 312)], COL["power_neg"])
    s.wire([(230, 300), (230, 312)], COL["power_neg"])
    s.dot(230, 300, COL["power_neg"])
    s.dot(318, 300, COL["power_neg"])

    # SWD / UART
    s.box(392, 270, 470, 326, "J11  SWD 10-pin", ["1 VTref  2 SWDIO", "3 GND    4 SWCLK", "5 GND    6 SWO", "7 NC     8 NC", "9 GND   10 NRST"],
          fill="#fff", stroke=COL["control"], title_size=2.5, size=2.2)
    s.wire([(373, 264), (392, 264), (392, 290)], COL["control"], width=0.3)
    s.box(392, 190, 470, 246, "J12  UART 4-pin", ["1 3.3V  2 TX", "3 RX    4 GND"], fill="#fff",
          stroke=COL["control"], title_size=2.5, size=2.2)
    s.wire([(373, 198), (392, 198), (392, 210)], COL["control"], width=0.3)

    # Notes
    s.text(20, 112, "电源预算：24V 输入 < 1 A；5V 轨 < 1.2 A；3.3V 轨 < 0.8 A。", 2.3, "#555")
    s.text(20, 103, "U2 输入/输出电容、续流二极管与补偿元件按 TPS54360 数据手册布置；U3 按 TPS62133 手册布置。", 2.2, "#555")
    s.text(20, 94, "模拟输入范围 0–3.3V；48V 分压 100k/4.7k，24V 分压 100k/10k。", 2.2, "#555")
    return s


def sheet_main_comms() -> Sheet:
    s = Sheet("CMG-EL-02B", "主控板原理图（二）：通信与传感器接口", 3, 6,
              "2×CAN-FD、4×AS5047P 编码器、ICM-42688-P IMU、连接器与终端")
    s.frame()
    s.box(18, 120, 116, 356, "U1  接口侧（简化）",
          ["FDCAN1 / FDCAN2", "SPI1：ENC1–4", "SPI2：IMU1", "GPIO：CS1–4 / IMU_CS", "EXTI：IMU_INT", "3.3V / GND"],
          fill="#f8fbff", stroke=COL["control"], title_size=2.8)
    s.wire([(42, 356), (42, 370), (560, 370)], COL["power_neg"], width=0.6)
    s.text(48, 374, "3.3V（U3 输出，2 A 自恢复保险）", 2.3, COL["power_neg"])
    s.dot(42, 356, COL["power_neg"])

    # CAN-FD
    s.box(138, 292, 222, 350, "U4  TCAN334", ["FDCAN1_TX/RX", "VCC 3.3V · 120Ω 跳线", "CANH/CANL → J2"], fill="#eef7ff",
          stroke=COL["control"], title_size=2.6, size=2.2)
    s.box(138, 224, 222, 282, "U5  TCAN334", ["FDCAN2_TX/RX", "VCC 3.3V · 120Ω 跳线", "CANH/CANL → J3"], fill="#eef7ff",
          stroke=COL["control"], title_size=2.6, size=2.2)
    s.wire([(116, 330), (138, 330)], COL["control"], width=0.4)
    s.wire([(116, 253), (138, 253)], COL["control"], width=0.4)
    s.wire([(222, 330), (250, 330)], COL["signal"], width=0.45)
    s.wire([(222, 253), (250, 253)], COL["signal"], width=0.45)
    s.box(250, 310, 310, 350, "J2  CAN1/DRV", ["1 CANH  2 CANL", "3 GND   4 SHIELD", "5 120Ω"], fill="#fff",
          stroke=COL["signal"], title_size=2.4, size=2.2)
    s.box(250, 233, 310, 273, "J3  CAN2/上位机", ["1 CANH  2 CANL", "3 GND   4 SHIELD", "5 120Ω"], fill="#fff",
          stroke=COL["signal"], title_size=2.4, size=2.2)
    s.resistor(318, 330, label="R 120Ω", color=COL["signal"])
    s.resistor(318, 253, label="R 120Ω", color=COL["signal"])
    s.text(250, 300, "CAN1: DRV1/2/3 菊花链，1 Mbit/s；末端 120Ω", 2.1, "#555")
    s.text(250, 223, "CAN2: 上位机/记录；末端 120Ω", 2.1, "#555")

    # Encoders on SPI1
    s.box(138, 150, 222, 210, "SPI1 总线", ["SCK / MISO / MOSI", "CS1–CS4 独立片选", "3.3V，10 MHz"], fill="#f3fbf4",
          stroke=COL["signal"], title_size=2.6, size=2.2)
    s.wire([(116, 180), (138, 180)], COL["signal"], width=0.4)
    enc_y = [318, 278, 238, 198]
    s.wire([(222, 180), (335, 180), (335, 334)], COL["signal"], width=0.4)
    for i, y in enumerate(enc_y):
        s.box(350, y, 432, y + 32, f"U{7 + i}  AS5047P",
              ["14-bit SPI", "3.3V + 100nF", "磁铁径向充磁"], fill="#f3fbf4", stroke=COL["signal"], title_size=2.4, size=2.0)
        s.wire([(335, y + 16), (350, y + 16)], COL["signal"], width=0.35)
        s.box(452, y, 540, y + 32, f"J{4 + i}  M8 6-pin",
              ["1 3.3V  2 GND", "3 SCK   4 MISO", "5 MOSI  6 CS"], fill="#fff", stroke=COL["signal"], title_size=2.4, size=2.0)
        s.wire([(432, y + 16), (452, y + 16)], COL["signal"], width=0.35)
    s.text(350, 360, "ENC1 外框 α ／ ENC2 内框 β ／ ENC3 飞轮 f ／ ENC4 平台 φ", 2.3, COL["signal"])
    s.text(350, 185, "屏蔽层单端接 PE；编码器电源与电机动力线分槽走线。", 2.1, "#555")

    # IMU on SPI2
    s.box(138, 78, 222, 136, "SPI2 总线", ["SCK / MISO / MOSI", "CS / INT", "3.3V，10 MHz"], fill="#f3fbf4",
          stroke=COL["signal"], title_size=2.6, size=2.2)
    s.wire([(116, 105), (138, 105)], COL["signal"], width=0.4)
    s.box(350, 78, 432, 136, "U6  ICM-42688-P",
          ["6 轴 IMU", "SPI，1 kHz 中断", "3.3V + 100nF", "远离动力线"],
          fill="#f3fbf4", stroke=COL["signal"], title_size=2.4, size=2.0)
    s.wire([(222, 105), (350, 105)], COL["signal"], width=0.45)
    s.box(452, 88, 540, 126, "J8  M8 8-pin",
          ["1 3.3V  2 GND", "3 SCK   4 MISO", "5 MOSI  6 CS", "7 INT   8 NC"],
          fill="#fff", stroke=COL["signal"], title_size=2.4, size=2.0)
    s.wire([(432, 105), (452, 105)], COL["signal"], width=0.45)

    s.box(18, 72, 116, 112, "说明",
          ["CAN 终端 120Ω 可跳线", "编码器 14 位：0.02197°", "IMU 与平台编码器 φ 互补滤波"], fill="#fff",
          stroke="#777", title_size=2.4, size=2.0)
    return s


def sheet_main_io() -> Sheet:
    s = Sheet("CMG-EL-02C", "主控板原理图（三）：安全 IO 与模拟量", 4, 6,
              "24V 光耦输入、继电器驱动、48V/24V 监测、NTC、STO 接口")
    s.frame()
    s.box(18, 240, 112, 360, "U1  I/O 侧（简化）",
          ["DI1–DI4：光耦输入", "DO1–DO3：达林顿输出", "ADC1_IN0：48V 母线", "ADC1_IN1：24V 辅助",
           "ADC1_IN2–3：NTC", "GPIO：接触器/STO 反馈"],
          fill="#f8fbff", stroke=COL["control"], title_size=2.8)
    s.wire([(30, 360), (30, 372), (560, 372)], COL["power_neg"], width=0.55)
    s.text(38, 375, "24V 输入电源 / 3.3V 逻辑电源隔离", 2.2, COL["power_neg"])

    # Digital inputs
    s.box(142, 296, 226, 360, "U11  TLP291-4", ["4 通道光耦", "输入 24V / 4.7k", "输出 3.3V 上拉"],
          fill="#fff7e6", stroke=COL["safety"], title_size=2.5, size=2.2)
    s.wire([(112, 330), (142, 330)], COL["control"], width=0.4)
    s.box(250, 296, 342, 360, "J9 安全输入",
          ["1 +24V  2 E_STOP_MON", "3 DOOR_MON  4 K1_AUX", "5 STO_FB  6 0V"],
          fill="#fff", stroke=COL["safety"], title_size=2.4, size=2.1)
    s.wire([(226, 330), (250, 330)], COL["safety"], width=0.45)
    s.text(250, 288, "急停/门开关：双通道硬线进 K3；此处只取监测触点。", 2.1, "#555")

    # Digital outputs
    s.box(142, 210, 226, 270, "U12  ULN2003A", ["3 路达林顿", "24V 线圈", "续流二极管"],
          fill="#fff7e6", stroke=COL["safety"], title_size=2.5, size=2.2)
    s.wire([(112, 240), (142, 240)], COL["control"], width=0.4)
    s.box(250, 210, 342, 270, "J10 预充/继电器",
          ["1 +24V  2 K2_PRE", "3 K1_AUX  4 FAN", "5 STO_MON  6 0V"],
          fill="#fff", stroke=COL["safety"], title_size=2.4, size=2.1)
    s.wire([(226, 240), (250, 240)], COL["safety"], width=0.45)
    s.text(250, 202, "K1 主接触器线圈由 K3 安全继电器直接控制；DO 只驱动预充/风扇。", 2.1, "#555")

    # ADC voltage dividers
    s.box(368, 300, 508, 368, "电压监测",
          ["48V_BUS → 100k/4.7k → 2.2V（最大 60V→2.68V）", "24V_AUX → 100k/10k → 2.18V（最大 30V→2.73V）",
           "每路：100nF + 3.3V 钳位；ADC1_IN0/IN1"], fill="#f3fbf4", stroke=COL["signal"],
          title_size=2.5, size=2.1)
    s.wire([(342, 330), (368, 330)], COL["signal"], width=0.35)
    s.box(368, 232, 508, 288, "温度监测",
          ["NTC1–NTC4：10k B3950", "10k 上拉至 3.3V，ADC1_IN2–IN5", "驱动器/PSU/电机表面；75°C 降额、85°C 停机"],
          fill="#f3fbf4", stroke=COL["signal"], title_size=2.5, size=2.1)
    s.wire([(342, 250), (368, 250)], COL["signal"], width=0.35)

    # Debug connectors
    s.box(368, 150, 470, 218, "J11 SWD / J12 UART",
          ["J11: 1 VTref 2 SWDIO 3 GND 4 SWCLK", "       5 GND 6 SWO 9 GND 10 NRST",
           "J12: 1 3.3V 2 TX 3 RX 4 GND"], fill="#fff", stroke=COL["control"], title_size=2.4, size=2.0)

    # Safety relay interface / STO
    s.box(340, 72, 560, 136, "K3 安全继电器 → STO / 接触器",
          ["S1 急停 2NC + S2/S3 门开关 2NC → K3 双通道输入；手动复位",
           "K3 输出 1：STO1/STO2 → DRV1/DRV2/DRV3（双通道，硬线串联）",
           "K3 输出 2：K1 主接触器线圈（24V）；辅助触点回主控 DI4",
           "主控 DO 不串联在安全回路内；仅做状态监测与预充控制"],
          fill="#fff3df", stroke=COL["safety"], title_size=2.5, size=2.1)
    s.arrow(330, 120, 340, 120, COL["safety"], 0.45)

    s.box(18, 72, 112, 128, "说明",
          ["ADC 输入 0–3.3V", "光耦隔离 24V/3.3V", "STO 为硬线安全功能"], fill="#fff",
          stroke="#777", title_size=2.4, size=2.1)
    return s


def sheet_power_protection() -> Sheet:
    s = Sheet("CMG-EL-03", "电源分配与安全保护原理图", 5, 6,
              "AC 输入、PFC 电源、预充/主接触器、48V 分支、24V 辅助、急停/STO")
    s.frame()
    # AC input chain
    s.box(18, 342, 48, 368, "AC 230V", fill="#fff7e6", stroke="#b45f06", title_size=2.7)
    s.switch(54, 355, "S4 32A", color="#b45f06")
    s.fuse(78, 355, label="F9 C32", color="#b45f06")
    s.box(102, 345, 140, 365, "F10 RCD", ["40A/30mA A"], fill="#fff7e6", stroke="#b45f06", title_size=2.3, size=2.0)
    s.box(148, 342, 204, 368, "FL1 EMI 30A", fill="#fff7e6", stroke="#b45f06", title_size=2.5)
    s.box(214, 334, 310, 374, "PSU1  48V/100A", ["4.8kW，PFC，230VAC 输入", "输出限流/过压保护"],
          fill="#fdeeee", stroke=COL["power"], title_size=2.7, size=2.2)
    for a, b in [((48, 355), (54, 355)), ((64, 355), (78, 355)), ((89, 355), (102, 355)),
                 ((140, 355), (148, 355)), ((204, 355), (214, 355))]:
        s.wire([a, b], "#b45f06", width=0.5)
    s.text(62, 371, "AC 230V / 50Hz", 2.4, "#b45f06")
    s.ground(35, 338, "#b45f06")
    s.text(42, 334, "PE", 2.2, "#b45f06")

    # 48V bus and precharge
    s.wire([(262, 334), (262, 324)], COL["power"])
    s.fuse(262, 312, vertical=True, label="F4 125A", color=COL["power"])
    s.wire([(262, 312), (262, 302)], COL["power"])
    s.box(232, 282, 292, 302, "K1 150A 主接触器", fill="#fff", stroke=COL["power"], title_size=2.4)
    s.wire([(262, 282), (262, 274)], COL["power"])
    s.wire([(150, 274), (565, 274)], COL["power"], width=1.4)
    s.text(160, 279, "48V DC 母线（25 mm²）", 2.5, COL["power"])
    s.box(305, 282, 365, 302, "R1 47Ω/100W", fill="#fff", stroke=COL["safety"], title_size=2.4)
    s.box(372, 282, 432, 302, "K2 预充继电器", fill="#fff", stroke=COL["safety"], title_size=2.4)
    s.wire([(292, 292), (305, 292)], COL["safety"])
    s.wire([(365, 292), (372, 292)], COL["safety"])
    s.wire([(432, 292), (448, 292), (448, 274)], COL["safety"])
    s.text(330, 306, "与 K1 并联；预充 4 s", 2.2, COL["safety"], "middle")
    s.text(110, 270, "K1 线圈由 K3 安全继电器控制", 2.1, "#555")

    # Branch fuses / drives
    drives = [("F5 63A", "DRV1 飞轮 50A", 190), ("F6 32A", "DRV2 外框 25A", 268), ("F7 20A", "DRV3 内框 15A", 346)]
    for fuse, drv, x in drives:
        s.wire([(x, 274), (x, 262)], COL["power"])
        s.fuse(x, 250, vertical=True, label=fuse, color=COL["power"])
        s.wire([(x, 250), (x, 240)], COL["power"])
        s.box(x - 32, 204, x + 32, 240, drv, ["48V 输入", "STO1/STO2 / CAN"], fill=COL["fill2"],
              stroke=COL["control"], title_size=2.3, size=2.0)
    s.box(410, 204, 520, 240, "制动电阻",
          ["R9 2Ω/1500W（飞轮）", "R10 10Ω/300W（外框）", "R11 20Ω/150W（内框）"],
          fill="#fff", stroke="#777", title_size=2.4, size=2.0)
    s.text(500, 198, "接驱动器 P+/PB，保持 ≥100 mm 散热净空", 2.0, "#555")

    # 24V aux
    s.wire([(380, 274), (380, 146)], COL["power_neg"], width=0.65)
    s.box(300, 112, 400, 146, "PSU2  48→24V / 300W", ["24V 12.5A，隔离输出"], fill="#eef7ff",
          stroke=COL["power_neg"], title_size=2.4)
    s.wire([(340, 146), (340, 152)], COL["power_neg"])
    s.wire([(290, 152), (555, 152)], COL["power_neg"], width=0.7)
    s.text(305, 157, "24V 辅助母线 TB1（10A）→ 主控 / 风扇 / 继电器 / K3", 2.3, COL["power_neg"])

    # Safety chain
    s.box(18, 96, 118, 150, "安全输入",
          ["S1 急停 2NC", "S2/S3 门开关 2NC", "双通道，交叉故障检测"], fill="#fff7e6",
          stroke=COL["safety"], title_size=2.5, size=2.0)
    s.box(140, 88, 258, 154, "K3 安全继电器",
          ["Pilz PNOZ s4 或同级", "24VDC；手动复位", "输出 13/14、23/24、33/34", "辅助触点 → 主控监测"],
          fill="#fff3df", stroke=COL["safety"], title_size=2.5, size=2.0)
    s.wire([(118, 123), (140, 123)], COL["safety"], width=0.55)
    s.wire([(258, 132), (278, 132), (278, 174)], COL["safety"], width=0.45, dash="3 2")
    s.text(283, 128, "STO1/2 → DRV1/2/3", 2.2, COL["safety"])
    s.text(283, 138, "K1 线圈 / 接触器反馈", 2.2, COL["safety"])

    s.box(18, 70, 258, 86, "保护配置",
          ["AC：C32 MCB + 30mA RCD + 30A EMI；48V：125A 总熔断；支路 63/32/20A；24V：10A。"],
          fill="#fff", stroke="#777", title_size=2.3, size=2.0)
    return s


def sheet_drives() -> Sheet:
    s = Sheet("CMG-EL-04", "电机驱动与反馈接线图", 6, 6,
              "三台伺服驱动、制动电阻、STO、CAN 菊花链、编码器/IMU 反馈")
    s.frame()
    s.box(18, 334, 150, 374, "主控板 U1",
          ["FDCAN1 → DRV1/2/3（1 Mbit/s）", "FDCAN2 → 上位机/记录", "24V 安全状态反馈"],
          fill="#f8fbff", stroke=COL["control"], title_size=2.6, size=2.1)
    s.box(380, 330, 575, 374, "编码器/IMU",
          ["ENC1 α 外框 ／ ENC2 β 内框", "ENC3 f 飞轮 ／ ENC4 φ 平台", "IMU1 6 轴（1 kHz）"],
          fill="#f3fbf4", stroke=COL["signal"], title_size=2.5, size=2.1)
    rows = [
        ("DRV1 飞轮 50A", "M1 飞轮 2.0 kW", "R9 2Ω/1500W", "ENC3 f", 260),
        ("DRV2 外框 25A", "M2 外框 750W + 50:1", "R10 10Ω/300W", "ENC1 α", 196),
        ("DRV3 内框 15A", "M3 内框 400W + 50:1", "R11 20Ω/150W", "ENC2 β", 132),
    ]
    for i, (drv, motor, brake, enc, y) in enumerate(rows):
        s.box(120, y, 232, y + 44, drv, ["48V DC 输入", "CAN 口 / STO1-2", "电机编码器反馈"], fill=COL["fill2"],
              stroke=COL["control"], title_size=2.5, size=2.0)
        s.box(270, y, 386, y + 44, motor, ["3×U/V/W + PE", "抱闸（可选）"], fill=COL["fill4"],
              stroke="#2f6f3f", title_size=2.4, size=2.0)
        s.box(420, y, 500, y + 44, brake, ["跨接 P+/PB", "安装散热"], fill="#fff", stroke="#777",
              title_size=2.3, size=2.0)
        s.arrow(232, y + 28, 270, y + 28, COL["control"], 0.5)
        s.text(340, y + 48, enc, 2.2, COL["signal"], "middle")
        s.text(425, y + 12, "接驱动器 P+/PB", 2.0, "#555")
    # CAN chain along the left edge of the drive column
    s.wire([(105, 330), (105, 150)], COL["signal"], width=0.55)
    for y in (260, 196, 132):
        s.wire([(105, y + 36), (120, y + 36)], COL["signal"], width=0.4)
        s.dot(105, y + 36, COL["signal"])
    s.text(120, 322, "CANopen 1 Mbit/s 菊花链；首端/末端 120Ω", 2.2, COL["signal"])
    # STO and safety
    s.box(18, 70, 290, 108, "STO 安全回路",
          ["K3 双通道输出 → DRV1/2/3 的 STO1/STO2 端子（硬线，24V）",
           "STO 释放前禁止使能；急停/开门后立即断开 STO 并断开 K1"],
          fill="#fff3df", stroke=COL["safety"], title_size=2.4, size=2.0)
    s.box(320, 70, 575, 108, "接线与调试",
          ["先接 PE/屏蔽，再接 24V 逻辑，最后上 48V；用 CAN 扫描确认 3 个节点后使能。",
           "飞轮运行前装防护罩；制动电阻接线前断电并等待母线电容放电。"],
          fill="#fff", stroke="#777", title_size=2.4, size=2.0)
    return s


def main():
    ELEC.mkdir(parents=True, exist_ok=True)
    sheets = [sheet_system(), sheet_main_power_mcu(), sheet_main_comms(), sheet_main_io(),
              sheet_power_protection(), sheet_drives()]
    for sh in sheets:
        p = sh.save(sh.drawing_no + "_" + sh.title)
        print("saved", p)


if __name__ == "__main__":
    main()
