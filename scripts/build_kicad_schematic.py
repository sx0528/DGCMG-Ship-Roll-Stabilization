#!/usr/bin/env python3
"""Build a real KiCad schematic for the DGCMG main controller board.

Symbols are taken from the installed KiCad symbol libraries, so this is not a
picture generator: the output is a .kicad_sch that eeschema/kicad-cli can open,
annotate, netlist and ERC.
"""
from __future__ import annotations
import copy, os, uuid
from pathlib import Path
from sexpdata import Symbol, dumps

BASE = Path(r"D:\KiCad\share\kicad\symbols")
OUT = Path(__file__).resolve().parents[1] / "hardware" / "electrical" / "kicad"
PROJECT = "CMG_Controller"

def U(): return str(uuid.uuid4())

def find_symbol(lib: str, name: str):
    data = __import__("sexpdata").loads((BASE / f"{lib}.kicad_sym").read_text(encoding="utf-8"))
    for x in data:
        if isinstance(x, list) and x and x[0] == Symbol("symbol") and x[1] == name:
            return x
    raise KeyError(f"{lib}:{name}")

def prop_value(sym, key):
    for x in sym:
        if isinstance(x, list) and len(x) > 2 and x[0] == Symbol("property") and x[1] == key:
            return x[2]
    return ""

def extends_of(sym):
    for x in sym:
        if isinstance(x, list) and x and x[0] == Symbol("extends"):
            return x[1]
    return None

def flatten(lib: str, name: str):
    """Return a standalone symbol (resolve KiCad `extends` aliases)."""
    s = copy.deepcopy(find_symbol(lib, name))
    base = extends_of(s)
    if base:
        b = copy.deepcopy(find_symbol(lib, base))
        # derived symbol's metadata overrides base metadata
        vals = {k: prop_value(s, k) for k in ("Value", "Footprint", "Datasheet", "Description")}
        b[1] = name
        for i, x in enumerate(b):
            if isinstance(x, list) and x and x[0] == Symbol("symbol") and str(x[1]).startswith(base + "_"):
                x[1] = name + str(x[1])[len(base):]
        for x in b:
            if isinstance(x, list) and len(x) > 2 and x[0] == Symbol("property") and x[1] in vals and vals[x[1]]:
                x[2] = vals[x[1]]
        s = b
    # top-level name in schematic cache is Lib:Name
    s[1] = f"{lib}:{name}"
    # update value/footprint from original for non-derived
    return s

def pins_of(sym):
    out = []
    def rec(n):
        if isinstance(n, list):
            if n and n[0] == Symbol("pin"):
                d = {}
                for y in n:
                    if isinstance(y, list) and y:
                        if y[0] == Symbol("name"): d["name"] = y[1]
                        elif y[0] == Symbol("number"): d["number"] = y[1]
                        elif y[0] == Symbol("at"): d["at"] = y[1:]
                if "at" in d: out.append(d)
            else:
                for y in n: rec(y)
    rec(sym)
    return out

class Sch:
    def __init__(self, paper="A0"):
        self.paper = paper
        self.libs = {}
        self.items = []
        self.uid = U()

    def symdef(self, lib, name):
        key = f"{lib}:{name}"
        if key not in self.libs:
            self.libs[key] = flatten(lib, name)
        return self.libs[key]

    def add(self, lib, name, ref, value, x, y, nets=None, footprint="", hdir=1, fields=None):
        nets = nets or {}
        # keep pins on the 1.27 mm connection grid
        x = round(x / 1.27) * 1.27
        y = round(y / 1.27) * 1.27
        sym = self.symdef(lib, name)
        plist = pins_of(sym)
        out = []
        out.append(f'  (symbol (lib_id "{lib}:{name}") (at {x:.2f} {y:.2f} 0) (unit 1)')
        out.append("    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)")
        out.append(f'    (uuid "{U()}")')
        def pblock(key, val, px, py, hide=False):
            h = " (hide yes)" if hide else ""
            return [f'    (property "{key}" "{val}" (at {px:.2f} {py:.2f} 0){h}',
                    "      (effects (font (size 1.27 1.27)))", "    )"]
        out += pblock("Reference", ref, x, y + 7.62)
        out += pblock("Value", value, x, y + 10.16)
        out += pblock("Footprint", footprint, x, y, hide=True)
        out += pblock("Datasheet", "", x, y, hide=True)
        out += pblock("Description", prop_value(sym, "Description"), x, y, hide=True)
        for p in plist:
            out.append(f'    (pin "{p["number"]}" (uuid "{U()}"))')
        out.append(f'    (instances (project "{PROJECT}" (path "/" (reference "{ref}") (unit 1))))')
        out.append("  )")
        self.items.append("\n".join(out))
        # connect pins
        for p in plist:
            name_p, num = p["name"], p["number"]
            net = nets.get(num, nets.get(name_p))
            px, py, ang = float(p["at"][0]), float(p["at"][1]), float(p["at"][2])
            ax, ay = x + px, y - py
            if net in (None, "", "NC", "NC_"):
                self.items.append(f'  (no_connect (at {ax:.2f} {ay:.2f}) (uuid "{U()}"))')
                continue
            # outward direction in schematic coords
            import math
            # KiCad pin angle points from the connection point into the body,
            # so the outward stub direction is the opposite direction.
            dx, dy = math.cos(math.radians(ang + 180.0)), -math.sin(math.radians(ang + 180.0))
            if abs(dx) > 0.5:
                ex, ey = ax + dx * 6.35, ay
                self.wire(ax, ay, ex, ey)
                self.label(net, ex, ey, 0 if dx > 0 else 180)
            else:
                ex, ey = ax + dx * 6.35, ay + dy * 6.35
                self.wire(ax, ay, ex, ey)
                self.label(net, ex, ey, 90 if dy < 0 else 270)

    def wire(self, x1, y1, x2, y2):
        self.items.append(f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default)) (uuid "{U()}"))')

    def label(self, name, x, y, angle=0):
        just = "left" if angle in (0, 90) else "right"
        self.items.append(f'  (label "{name}" (at {x:.2f} {y:.2f} {angle}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{U()}"))')

    def text(self, txt, x, y, size=2.5, bold=False):
        b = " (bold yes)" if bold else ""
        self.items.append(f'  (text "{txt}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size}){b}) (justify left)) (uuid "{U()}"))')

    def rect(self, x1, y1, x2, y2):
        self.items.append(f'  (rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f}) (stroke (width 0.25) (type default)) (fill (type none)) (uuid "{U()}"))')

    def save(self):
        OUT.mkdir(parents=True, exist_ok=True)
        libs = "\n".join("    " + dumps(s).replace("\n", "\n    ") for s in self.libs.values())
        body = "\n".join(self.items)
        sch = f'''(kicad_sch (version 20250610) (generator "eeschema") (generator_version "10.0")
  (uuid "{self.uid}") (paper "{self.paper}")
  (title_block (title "DGCMG main controller board") (date "2026-12-17") (rev "A") (company "DGCMG"))
  (lib_symbols
{libs}
  )
{body}
  (sheet_instances (path "/" (page "1")))
)
'''
        (OUT / f"{PROJECT}.kicad_sch").write_text(sch, encoding="utf-8")

def flag(s, net, x, y):
    s.add("power", "PWR_FLAG", f"#FLG{len(s.items)}", "PWR_FLAG", x, y, {"1": net})

def build():
    s = Sch("A0")
    # ---------- power block ----------
    s.rect(20, 20, 360, 405); s.text("1. POWER INPUT / 24V -> 5V -> 3V3", 30, 35, 3.2, True)
    s.add("Connector_Generic", "Conn_01x02", "J1", "XT60 24V", 55, 75, {"1": "+24V_IN", "2": "GND"})
    s.add("Device", "Fuse", "F1", "F1 3A", 90, 75, {"1": "+24V_IN", "2": "+24V_F"})
    s.add("Device", "D_TVS", "D1", "SMBJ33A", 125, 75, {"1": "GND", "2": "+24V_F"}, "Diode_SMD:D_SMB")
    s.add("Device", "C", "C1", "100uF/50V", 155, 75, {"1": "+24V_F", "2": "GND"}, "Capacitor_SMD:C_1206_3216Metric")
    s.add("Device", "C", "C2", "100nF", 180, 75, {"1": "+24V_F", "2": "GND"}, "Capacitor_SMD:C_0603_1608Metric")
    s.add("Regulator_Switching", "TPS54360DDA", "U2", "TPS54360DDA", 120, 135, {
        "1": "BOOT", "2": "+24V_F", "3": "EN_5V", "4": "RT", "5": "FB_5V", "6": "COMP", "7": "GND", "8": "SW", "9": "GND"})
    # resistor divider/comp
    s.add("Device", "R", "R3", "100k", 35, 130, {"1": "+24V_F", "2": "EN_5V"})
    s.add("Device", "R", "R4", "19.1k", 55, 130, {"1": "EN_5V", "2": "GND"})
    s.add("Device", "R", "R5", "100k", 35, 155, {"1": "RT", "2": "GND"})
    s.add("Device", "C", "C3", "4.7uF", 35, 180, {"1": "+24V_F", "2": "GND"})
    s.add("Device", "C", "C4", "100nF", 75, 170, {"1": "BOOT", "2": "SW"})
    s.add("Device", "D", "D2", "SS54", 195, 150, {"1": "SW", "2": "GND"}, "Diode_SMD:D_SMA")
    s.add("Device", "L", "L1", "22uH", 225, 150, {"1": "SW", "2": "+5V"})
    s.add("Device", "C", "C5", "100uF/10V", 225, 190, {"1": "+5V", "2": "GND"}, "Capacitor_SMD:C_1206_3216Metric")
    s.add("Device", "C", "C6", "100nF", 250, 190, {"1": "+5V", "2": "GND"})
    s.add("Device", "R", "R6", "100k", 185, 185, {"1": "+5V", "2": "FB_5V"})
    s.add("Device", "R", "R7", "19.1k", 205, 185, {"1": "FB_5V", "2": "GND"})
    # COMP compensation: 10k + 1nF to GND
    s.add("Device", "R", "R29", "10k", 160, 200, {"1": "COMP", "2": "COMP_R"})
    s.add("Device", "C", "C30", "1nF", 160, 225, {"1": "COMP_R", "2": "GND"})
    # 3.3V regulator
    s.add("Regulator_Switching", "TPS62130", "U3", "TPS62130", 130, 255, {
        "1": "SW3", "2": "SW3", "3": "SW3", "4": "PG3", "5": "FB_3V3", "6": "GND", "7": "GND",
        "8": "GND", "9": "SS3", "10": "+5V", "11": "+5V", "12": "+5V", "13": "+5V", "14": "+3V3",
        "15": "GND", "16": "GND", "17": "GND"}, "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias")
    s.add("Device", "C", "C7", "4.7uF", 40, 255, {"1": "+5V", "2": "GND"})
    s.add("Device", "L", "L2", "2.2uH", 230, 255, {"1": "SW3", "2": "+3V3"})
    s.add("Device", "C", "C8", "22uF", 230, 285, {"1": "+3V3", "2": "GND"}, "Capacitor_SMD:C_0805_2012Metric")
    s.add("Device", "C", "C9", "100nF", 255, 285, {"1": "+3V3", "2": "GND"})
    s.add("Device", "R", "R10", "100k", 60, 290, {"1": "+3V3", "2": "FB_3V3"})
    s.add("Device", "R", "R11", "31.6k", 80, 290, {"1": "FB_3V3", "2": "GND"})
    s.add("Device", "C", "C35", "10nF", 40, 290, {"1": "SS3", "2": "GND"})
    s.add("Device", "R", "R28", "100k", 105, 265, {"1": "PG3", "2": "+3V3"})
    flag(s, "+24V_IN", 45, 110); flag(s, "+24V_F", 45, 122)
    flag(s, "+5V", 300, 70); flag(s, "+3V3", 300, 80); flag(s, "GND", 300, 90)
    # ---------- MCU block ----------
    s.rect(375, 20, 770, 405); s.text("2. MCU / CLOCK / RESET / SWD", 385, 35, 3.2, True)
    mcu_nets = {
        "VDD": "+3V3", "VSS": "GND", "VDDA": "+3V3", "VSSA": "GND", "VREF+": "+3V3", "VBAT": "+3V3",
        "VCAP": "VCAP", "NRST": "NRST", "BOOT0": "BOOT0", "OSC_IN": "OSC_IN", "OSC_OUT": "OSC_OUT",
        "OSC32_IN": "OSC32_IN", "OSC32_OUT": "OSC32_OUT",
        "PA0": "ADC0_24V",
        "PA5": "SPI1_SCK", "PA6": "SPI1_MISO", "PA7": "SPI1_MOSI",
        "PB0": "ENC_CS1", "PB1": "ENC_CS2", "PB2": "ENC_CS3", "PB3": "ENC_CS4",
        "PB10": "SPI2_SCK", "PB14": "SPI2_MISO", "PB15": "SPI2_MOSI", "PA15": "IMU_CS",
        "PC4": "IMU_INT", "PA9": "UART1_TX", "PA10": "UART1_RX", "PA13": "SWDIO", "PA14": "SWCLK",
        "PD0": "FDCAN1_RX", "PD1": "FDCAN1_TX", "PB12": "FDCAN2_RX", "PB13": "FDCAN2_TX",
        "48": "VCAP1", "73": "VCAP2",
        "PC8": "OPTO1", "PC9": "OPTO2", "PC10": "OPTO3", "PC11": "OPTO4",
        "PC6": "STO_MON", "PD8": "K1_AUX", "PD9": "K2_PRE",
        "PD10": "DRV1_EN", "PD11": "DRV2_EN", "PD12": "DRV3_EN",
        "PA1": "ADC1_24V", "PA2": "ADC2_NTC",
    }
    s.add("MCU_ST_STM32H7", "STM32H743VITx", "U1", "STM32H743VIT6", 565, 215, mcu_nets,
          "Package_QFP:LQFP-100_14x14mm_P0.5mm", hdir=1)
    # crystal + reset/boot
    s.add("Device", "Crystal", "Y1", "8MHz", 445, 70, {"1": "OSC_IN", "2": "OSC_OUT"})
    s.add("Device", "C", "C18", "22pF", 420, 70, {"1": "OSC_IN", "2": "GND"})
    s.add("Device", "C", "C19", "22pF", 470, 70, {"1": "OSC_OUT", "2": "GND"})
    s.add("Device", "Crystal", "Y2", "32.768kHz", 445, 105, {"1": "OSC32_IN", "2": "OSC32_OUT"})
    s.add("Device", "C", "C20", "12pF", 420, 105, {"1": "OSC32_IN", "2": "GND"})
    s.add("Device", "C", "C21", "12pF", 470, 105, {"1": "OSC32_OUT", "2": "GND"})
    s.add("Device", "R", "R8", "10k", 445, 135, {"1": "+3V3", "2": "NRST"})
    s.add("Device", "C", "C22", "100nF", 470, 135, {"1": "NRST", "2": "GND"})
    s.add("Switch", "SW_Push", "SW1", "RESET", 500, 135, {"1": "NRST", "2": "GND"})
    s.add("Device", "R", "R9", "10k", 445, 160, {"1": "BOOT0", "2": "GND"})
    s.add("Jumper", "Jumper_2_Open", "JP1", "BOOT", 470, 160, {"1": "+3V3", "2": "BOOT0"})
    # decoupling
    for i, x in enumerate((420, 440, 460, 480, 500)):
        s.add("Device", "C", f"C{23+i}", "100nF", x, 185, {"1": "+3V3", "2": "GND"})
    s.add("Device", "C", "C10", "2.2uF", 420, 215, {"1": "VCAP1", "2": "GND"}, "Capacitor_SMD:C_0805_2012Metric")
    s.add("Device", "C", "C11", "2.2uF", 440, 215, {"1": "VCAP2", "2": "GND"}, "Capacitor_SMD:C_0805_2012Metric")
    # SWD + UART
    s.add("Connector_Generic", "Conn_01x10", "J11", "SWD", 690, 70, {"1": "+3V3", "2": "SWDIO", "3": "GND", "4": "SWCLK", "5": "GND", "6": "NC", "7": "NC", "8": "NC", "9": "GND", "10": "NRST"}, "Connector_PinHeader_1.27mm:PinHeader_1x10_P1.27mm_Vertical")
    s.add("Connector_Generic", "Conn_01x04", "J12", "UART", 690, 130, {"1": "+3V3", "2": "UART1_TX", "3": "UART1_RX", "4": "GND"}, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
    # ---------- CAN + encoder + IMU ----------
    s.rect(785, 20, 1165, 405); s.text("3. CAN / ENCODERS / IMU", 795, 35, 3.2, True)
    s.add("Interface_CAN_LIN", "TCAN334", "U4", "TCAN334", 850, 80, {"1": "FDCAN1_TX", "2": "GND", "3": "+3V3", "4": "FDCAN1_RX", "5": "+3V3", "6": "CAN1_L", "7": "CAN1_H", "8": "GND"}, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
    s.add("Interface_CAN_LIN", "TCAN334", "U5", "TCAN334", 850, 160, {"1": "FDCAN2_TX", "2": "GND", "3": "+3V3", "4": "FDCAN2_RX", "5": "+3V3", "6": "CAN2_L", "7": "CAN2_H", "8": "GND"}, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
    s.add("Device", "R", "R12", "120R", 940, 80, {"1": "CAN1_H", "2": "CAN1_L"})
    s.add("Device", "R", "R13", "120R", 940, 160, {"1": "CAN2_H", "2": "CAN2_L"})
    s.add("Device", "D_TVS", "D3", "ESD CAN1", 910, 110, {"1": "GND", "2": "CAN1_H"})
    s.add("Device", "D_TVS", "D4", "ESD CAN1_L", 910, 135, {"1": "GND", "2": "CAN1_L"})
    s.add("Device", "C", "C28", "100nF", 790, 110, {"1": "+3V3", "2": "GND"})
    s.add("Connector_Generic", "Conn_01x03", "J2", "CAN1", 1020, 80, {"1": "CAN1_H", "2": "CAN1_L", "3": "GND"}, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical")
    s.add("Connector_Generic", "Conn_01x03", "J3", "CAN2", 1020, 160, {"1": "CAN2_H", "2": "CAN2_L", "3": "GND"}, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical")
    enc_nets = {"1": "+3V3", "2": "GND", "3": "SPI1_SCK", "4": "SPI1_MISO", "5": "SPI1_MOSI", "6": "ENC_CS{}"}
    for i, x in enumerate((810, 890, 970, 1050)):
        n = dict(enc_nets); n["6"] = f"ENC_CS{i+1}"
        s.add("Connector_Generic", "Conn_01x06", f"J{4+i}", f"ENC{i+1}", x, 250, n, "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
        s.add("Device", "C", f"C{25+i}", "100nF", x+30, 285, {"1": "+3V3", "2": "GND"})
    s.add("Connector_Generic", "Conn_01x08", "J8", "IMU", 1040, 250, {"1": "+3V3", "2": "GND", "3": "SPI2_SCK", "4": "SPI2_MISO", "5": "SPI2_MOSI", "6": "IMU_CS", "7": "IMU_INT", "8": "GND"}, "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical")
    s.add("Device", "C", "C29", "100nF", 1080, 290, {"1": "+3V3", "2": "GND"})
    # ---------- safety / IO / driver connectors ----------
    s.rect(20, 415, 1165, 825); s.text("4. SAFETY IO / RELAY / ADC / EXTERNAL DRIVERS", 30, 430, 3.2, True)
    s.add("Connector_Generic", "Conn_01x06", "J9", "FIELD IN 24V", 70, 480, {"1": "+24V_IN", "2": "IN1", "3": "IN2", "4": "IN3", "5": "IN4", "6": "GND"}, "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
    for i in range(4):
        y = 470 + i * 55
        s.add("Device", "R", f"R{14+i}", "2.2k", 150, y, {"1": f"IN{i+1}", "2": f"OPTO_LED{i+1}"})
        s.add("Isolator", "TLP291", f"U{6+i}", "TLP291", 200, y, {"1": f"OPTO_LED{i+1}", "2": "GND", "3": "GND", "4": f"OPTO{i+1}"}, "Package_SO:SOIC-4_4.55x2.6mm_P1.27mm")
        s.add("Device", "R", f"R{18+i}", "10k", 250, y, {"1": "+3V3", "2": f"OPTO{i+1}"})
    s.add("Transistor_Array", "ULN2003A", "U10", "ULN2003A", 360, 520, {"1": "K1_AUX", "2": "K2_PRE", "3": "DRV1_EN", "4": "GND", "5": "GND", "6": "GND", "7": "GND", "8": "GND", "9": "+24V_IN", "10": "NC", "11": "NC", "12": "NC", "13": "NC", "14": "OUT_EN", "15": "OUT_K2", "16": "OUT_K1"}, "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm")
    s.add("Connector_Generic", "Conn_01x06", "J10", "RELAY/STO", 450, 520, {"1": "+24V_IN", "2": "OUT_K1", "3": "OUT_K2", "4": "OUT_EN", "5": "STO_MON", "6": "GND"}, "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
    # ADC dividers
    s.add("Device", "R", "R22", "100k", 550, 470, {"1": "+24V_F", "2": "ADC0_24V"})
    s.add("Device", "R", "R23", "10k", 575, 470, {"1": "ADC0_24V", "2": "GND"})
    s.add("Device", "C", "C34", "100nF", 600, 470, {"1": "ADC0_24V", "2": "GND"})
    s.add("Device", "R", "R24", "100k", 550, 515, {"1": "+24V_F", "2": "ADC1_24V"})
    s.add("Device", "R", "R25", "10k", 575, 515, {"1": "ADC1_24V", "2": "GND"})
    s.add("Device", "C", "C35", "100nF", 600, 515, {"1": "ADC1_24V", "2": "GND"})
    s.add("Device", "R", "R26", "10k", 650, 515, {"1": "+3V3", "2": "ADC2_NTC"})
    s.add("Device", "Thermistor_NTC", "R27", "10k NTC", 675, 515, {"1": "ADC2_NTC", "2": "GND"})
    # external driver connectors
    for i, x in enumerate((800, 930, 1060)):
        s.add("Connector_Generic", "Conn_01x06", f"J{13+i}", f"DRV{i+1}", x, 500, {"1": "CAN1_H", "2": "CAN1_L", "3": "STO1", "4": "STO2", "5": f"DRV{i+1}_EN", "6": "GND"}, "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
    s.save()

if __name__ == "__main__":
    build()
    print("written", OUT / f"{PROJECT}.kicad_sch")
