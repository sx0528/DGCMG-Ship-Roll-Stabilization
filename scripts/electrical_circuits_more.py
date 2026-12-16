# -*- coding: utf-8 -*-
"""Component-level circuit sheets 02B/02C/03/04 for the DGCMG electrical system."""
from __future__ import annotations
import os
import schemdraw
from schemdraw import elements as elm
from .electrical_circuits import compose, new, render


def pin(name, num, side, anchor):
    return elm.IcPin(name, num, side, anchorname=anchor)


def can_node():
    d = new()
    U = d.add(elm.Ic(pins=[
        pin("TXD", "1", "left", "tx"), pin("RXD", "4", "left", "rx"),
        pin("VCC", "3", "left", "vcc"), pin("GND", "2", "left", "gnd"),
        pin("CANH", "7", "right", "ch"), pin("CANL", "6", "right", "cl"),
        pin("SHDN", "5", "right", "sh")],
        size=(3.6, 4.0)).at((0, 0)).label("U4/U5\nTCAN334 3.3V CAN-FD", loc="top"))
    d.add(elm.Line().at(U.tx).left().length(0.9).label("FDCAN1_TX", loc="bottom"))
    d.add(elm.Line().at(U.rx).left().length(0.9).label("FDCAN1_RX", loc="bottom"))
    d.add(elm.Line().at(U.vcc).left().length(0.9).label("+3V3", loc="bottom"))
    d.add(elm.Line().at(U.gnd).left().length(0.9).label("GND", loc="bottom"))
    d.add(elm.Line().at(U.sh).right().length(0.7).label("SHDN→GND"))
    d.add(elm.Line().at(U.ch).right().length(0.8))
    H = d.here
    d.add(elm.Line().at(U.cl).right().length(0.8))
    L = d.here
    d.add(elm.Resistor().at(H).down().length(1.4).label("R12 120Ω"))
    d.add(elm.Line().at(L).down().length(0.4))
    d.add(elm.Line().at((H[0] + 2.0, H[1])).to((H[0] + 2.0, H[1])))
    # connector pinout is documented in the page notes; keep the node readable
    d.add(elm.Capacitor().at(U.vcc).left().length(0.3).down().length(0.8).label("100nF"))
    d.add(elm.Ground())
    return render(d, "p_can")


def encoder_node():
    d = new()
    U = d.add(elm.Ic(pins=[
        pin("CS", "1", "left", "cs"), pin("CLK", "2", "left", "clk"),
        pin("MOSI", "3", "left", "mosi"), pin("MISO", "4", "left", "miso"),
        pin("5V", "5", "left", "vcc"), pin("GND", "6", "left", "gnd"),
        pin("A", "7", "right", "a"), pin("B", "8", "right", "b"),
        pin("UVW", "9", "right", "uvw")], size=(3.6, 5.0)).at((0, 0)).label("U7–U10\nAS5047P 14-bit", loc="top"))
    for p, net in [(U.cs, "ENC_CS"), (U.clk, "SPI1_SCK"), (U.mosi, "SPI1_MOSI"), (U.miso, "SPI1_MISO"), (U.vcc, "+3V3")]:
        d.add(elm.Line().at(p).left().length(0.9).label(net, loc="bottom"))
    d.add(elm.Line().at(U.gnd).left().length(0.8))
    d.add(elm.Ground())
    for p, net in [(U.a, "A"), (U.b, "B"), (U.uvw, "UVW")]:
        d.add(elm.Line().at(p).right().length(0.8).label(net))
    d.add(elm.Capacitor().at((U.vcc[0] - 0.9, U.vcc[1])).down().length(0.8).label("100nF"))
    d.add(elm.Ground())
    return render(d, "p_enc")


def imu_node():
    d = new()
    U = d.add(elm.Ic(pins=[
        pin("VDD", "1", "left", "vdd"), pin("VDDIO", "2", "left", "vio"),
        pin("GND", "3", "left", "gnd"), pin("SCL", "4", "left", "scl"),
        pin("SDA", "5", "left", "sda"), pin("CS", "6", "left", "cs"),
        pin("INT1", "7", "right", "int"), pin("INT2", "8", "right", "int2")],
        size=(3.4, 4.0)).at((0, 0)).label("U6\nICM-42688-P", loc="top"))
    for p, net in [(U.vdd, "+3V3"), (U.vio, "+3V3"), (U.gnd, "GND"), (U.scl, "IMU_SCL"), (U.sda, "IMU_SDA"), (U.cs, "IMU_CS")]:
        d.add(elm.Line().at(p).left().length(0.9).label(net, loc="bottom"))
    d.add(elm.Line().at(U.int).right().length(0.8).label("IMU_INT1"))
    d.add(elm.Line().at(U.int2).right().length(0.8).label("IMU_INT2"))
    d.add(elm.Capacitor().at((U.vdd[0] - 1.0, U.vdd[1])).down().length(0.8).label("C 100nF"))
    d.add(elm.Ground())
    return render(d, "p_imu")


def opto_input():
    d = new()
    U = d.add(elm.Optocoupler().at((0, 0)).label("U11 TLP291-4\n1 of 4 channels", loc="top"))
    d.add(elm.Resistor().at(U.anode).left().length(1.2).label("R 2.2k"))
    d.add(elm.Line().left().length(0.8).label("IN 24V"))
    d.add(elm.Line().at(U.cathode).left().length(0.8).label("J9-2"))
    d.add(elm.Resistor().at(U.collector).up().length(1.0).label("10k → +3V3"))
    d.add(elm.Line().right().length(0.8).label("OUT→MCU"))
    d.add(elm.Ground().at(U.emitter).down())
    return render(d, "p_opto")


def relay_driver():
    d = new()
    U = d.add(elm.Ic(pins=[
        pin("IN1", "1", "left", "in1"), pin("IN2", "2", "left", "in2"),
        pin("IN3", "3", "left", "in3"), pin("GND", "8", "left", "gnd"),
        pin("OUT1", "16", "right", "out1"), pin("OUT2", "15", "right", "out2"),
        pin("COM", "9", "right", "com")], size=(3.4, 3.0)).at((0, 0)).label("U12\nULN2003A", loc="top"))
    for p, net in [(U.in1, "K2_PRE"), (U.in2, "K1_AUX"), (U.in3, "DO1"), (U.gnd, "GND")]:
        d.add(elm.Line().at(p).left().length(0.9).label(net))
    d.add(elm.Line().at(U.com).right().length(0.7).label("+24V"))
    d.add(elm.Line().at(U.out1).right().length(0.8))
    d.add(elm.Resistor().down().length(1.1).label("K2 coil 24V"))
    d.add(elm.Line().down().length(0.4))
    d.add(elm.Ground())
    d.add(elm.Diode().at((U.out1[0] + 0.8, U.out1[1] - 0.3)).down().length(1.0).label("D 1N4148").reverse())
    return render(d, "p_uln")


def adc_divider():
    d = new()
    d.add(elm.Line().at((0, 1.5)).to((0, 0)).label("+48V"))
    d.add(elm.Resistor().down().length(1.0).label("R 100k"))
    N = d.here
    d.add(elm.Dot())
    d.add(elm.Line().right().length(1.2).label("ADC0_48V"))
    d.add(elm.Resistor().at(N).down().length(1.0).label("R 10k"))
    d.add(elm.Ground())
    d.add(elm.Capacitor().at((N[0] + 1.2, N[1])).down().length(0.8).label("100nF"))
    d.add(elm.Ground())
    # NTC divider
    X = 3.0
    d.add(elm.Line().at((X, 1.5)).to((X, 0)).label("+3V3"))
    d.add(elm.Resistor().down().length(1.0).label("R 10k"))
    N2 = d.here
    d.add(elm.Dot())
    d.add(elm.Line().right().length(1.2).label("ADC2_NTC"))
    d.add(elm.Thermistor().at(N2).down().length(1.0).label("NTC 10k"))
    d.add(elm.Ground())
    return render(d, "p_adc")


def ac_bus():
    d = new()
    J = d.add(elm.Ic(pins=[pin("L", "1", "left", "l"), pin("N", "2", "left", "n")],
                     size=(1.8, 1.6)).at((-6.2, 0)).label("J_AC\nAC 220V", loc="top"))
    d.add(elm.Line().at(J.l).right().length(0.6))
    d.add(elm.Fuse().right().length(1.0).label("F1 10A"))
    d.add(elm.Line().right().length(0.6).label("EMI/RCD", loc="bottom"))
    P = d.add(elm.Ic(pins=[
        pin("L", "1", "left", "l"), pin("N", "2", "left", "n"),
        pin("PE", "3", "left", "pe"), pin("+48", "4", "right", "p"),
        pin("0V", "5", "right", "m")],
        size=(4.0, 2.6)).at((0, 0)).label("PSU1\n48V/100A 4.8kW", loc="top"))
    d.add(elm.Line().at(J.n).right().length(0.8).label("N", loc="bottom"))
    d.add(elm.Line().at(P.pe).left().length(0.7).label("PE", loc="bottom"))
    d.add(elm.Line().at(P.p).right().length(0.6))
    d.add(elm.Fuse().right().length(1.0).label("F4 125A"))
    K1 = d.add(elm.Switch().right().length(1.1).label("K1 150A"))
    O = d.here
    d.add(elm.Line().right().length(0.9).label("+48V_BUS", loc="bottom"))
    # precharge branch
    Axy = (P.p[0] + 1.4, P.p[1])
    d.add(elm.Dot().at(Axy))
    d.add(elm.Line().at(Axy).up().length(0.9))
    d.add(elm.Resistor().right().length(1.2).label("R1 47Ω/100W"))
    d.add(elm.Switch().right().length(1.1).label("K2 PRE"))
    d.add(elm.Line().down().length(0.9))
    d.add(elm.Line().to(O))
    d.add(elm.Line().at(P.m).right().length(0.8).label("0V", loc="bottom"))
    return render(d, "p_ac_bus")


def motor_node(name, kw):
    d = new()
    M = d.add(elm.Ic(pins=[
        pin("U", "1", "left", "u"), pin("V", "2", "left", "v"),
        pin("W", "3", "left", "w"), pin("PE", "4", "left", "pe")],
        size=(3.0, 2.4)).at((0, 0)).label(f"{name}\n3~ {kw}", loc="top"))
    for p, net in [(M.u, "U"), (M.v, "V"), (M.w, "W"), (M.pe, "PE")]:
        d.add(elm.Line().at(p).left().length(0.9).label(net))
    return render(d, f"p_{name.lower()}")


def dc_dist():
    d = new()
    d.add(elm.Line().at((-6, 1.6)).to((6, 1.6)).label("+48V_BUS (25mm²)", loc="top"))
    for i, (fuse, load) in enumerate([("F5 63A", "DRV1"), ("F6 32A", "DRV2"), ("F7 20A", "DRV3")]):
        x = -4.0 + i * 4.0
        d.add(elm.Line().at((x, 1.6)).down().length(0.8))
        d.add(elm.Fuse().down().length(1.0).label(fuse))
        d.add(elm.Line().down().length(0.6).label(load, loc="bottom"))
    return render(d, "p_dc_dist")


def aux24():
    d = new()
    P = d.add(elm.Ic(pins=[
        pin("+48", "1", "left", "p"), pin("0V", "2", "left", "m"),
        pin("+24", "3", "right", "q"), pin("0V", "4", "right", "n")],
        size=(3.4, 2.4)).at((0, 0)).label("PSU2\n48V→24V 300W", loc="top"))
    d.add(elm.Line().at(P.p).left().length(0.8).label("+48V"))
    d.add(elm.Line().at(P.m).left().length(0.8).label("0V"))
    d.add(elm.Line().at(P.q).right().length(0.5))
    d.add(elm.Fuse().right().length(0.9).label("F8 10A"))
    d.add(elm.Switch().right().length(1.0).label("K3 SAFE"))
    d.add(elm.Line().right().length(0.8).label("+24V_AUX", loc="bottom"))
    d.add(elm.Line().at(P.n).right().length(0.7).label("0V", loc="bottom"))
    return render(d, "p_aux24")


def drive_node():
    d = new()
    U = d.add(elm.Ic(pins=[
        pin("+48V", "1", "left", "p48"), pin("GND", "2", "left", "gnd"),
        pin("STO1", "3", "left", "sto1"), pin("STO2", "4", "left", "sto2"),
        pin("CANH", "5", "left", "ch"), pin("CANL", "6", "left", "cl"),
        pin("U", "7", "right", "u"), pin("V", "8", "right", "v"),
        pin("W", "9", "right", "w"), pin("BRK+", "10", "right", "bp"),
        pin("BRK-", "11", "right", "bm")], size=(4.0, 4.2)).at((0, 0)).label("DRV1–DRV3\nServo Drive", loc="top"))
    for p, net in [(U.p48, "F5/F6/F7"), (U.gnd, "0V"), (U.sto1, "STO1"), (U.sto2, "STO2"), (U.ch, "CANH"), (U.cl, "CANL")]:
        d.add(elm.Line().at(p).left().length(0.9).label(net))
    for p, net in [(U.u, "U"), (U.v, "V"), (U.w, "W")]:
        d.add(elm.Line().at(p).right().length(0.8).label(net))
    d.add(elm.Line().at(U.bp).right().length(0.8))
    rx = U.bp[0] + 1.8
    d.add(elm.Resistor().at((rx, U.bp[1])).down().length(U.bp[1] - U.bm[1]).label("R_BRK"))
    d.add(elm.Line().to((rx, U.bm[1])))
    d.add(elm.Line().to(U.bm))
    return render(d, "p_drive")


def build():
    # 02B
    blocks = [
        (can_node(), 120, 280, 1400, 760, "1) CAN-FD: U4/U5 TCAN334, R12 120Ω, J2/J3 3P"),
        (encoder_node(), 1650, 280, 1400, 760, "2) Encoder: U7–U10 AS5047P, J4–J7 6P"),
        (imu_node(), 3180, 280, 1300, 760, "3) IMU: U6 ICM-42688-P, J8 8P"),
    ]
    notes = [
        "本页为元器件级通信/传感器原理图初稿；U4/U5 为两路独立 CAN-FD 收发器，各接 120Ω 终端与 ESD 保护。",
        "AS5047P 共 4 片：ENC1 α、ENC2 β、ENC3 f、ENC4 φ；SPI1 共用 SCK/MISO/MOSI，CS 独立；J4–J7 对应。",
        "ICM-42688-P 采用 SPI2 或 I2C（本图按 SPI2 网络命名）；INT1/INT2 接 MCU EXTI；VDD/VDDIO 就近 100nF。",
        "连接器引脚号与封装以最终选型手册为准；TVS/共模电感/终端电阻位置需按 EMC 与总线拓扑复核。",
    ]
    compose("主控板电路原理图（二）：通信与传感器接口", "CMG-EL-02B", "CMG-EL-02B_主控板电路原理图（二）：通信与传感器接口", blocks, notes)

    # 02C
    blocks = [
        (opto_input(), 120, 280, 1500, 900, "1) 24V 光耦输入: U11 TLP291-4 + R 2.2k + J9"),
        (relay_driver(), 1700, 280, 1500, 900, "2) 继电器驱动: U12 ULN2003A + K2 24V + 续流二极管"),
        (adc_divider(), 120, 1350, 1500, 1000, "3) ADC 分压: 48V 100k/10k, NTC 10k/10k"),
    ]
    notes = [
        "U11 TLP291-4 共 4 通道，本图给出单通道；输入端 24V 经 2.2k 限流，输出 3.3V 上拉至 MCU。",
        "U12 ULN2003A 驱动 K2 预充继电器/K1 辅助继电器；线圈并联 1N4148 续流；24V 线圈电源来自 TB1。",
        "48V 母线经 100k/10k 分压到 ADC0，并并联 100nF 滤波；NTC 10k 与 10k 组成分压到 ADC2。",
        "STO1/STO2 反馈由 K3 触点给出；主回路断开不依赖软件，具体触点容量与安全等级按安全继电器选型复核。",
    ]
    compose("主控板电路原理图（三）：安全 IO 与模拟量", "CMG-EL-02C", "CMG-EL-02C_主控板电路原理图（三）：安全 IO 与模拟量", blocks, notes)

    # 03
    blocks = [
        (ac_bus(), 120, 280, 2200, 950, "1) AC 输入 + PSU1 48V/100A + F4 125A + K1 主接触器 + K2/R1 预充"),
        (dc_dist(), 2400, 280, 2200, 800, "2) 48V 支路分配: F5/F6/F7 → DRV1/2/3"),
        (aux24(), 120, 1350, 2000, 900, "3) 24V 辅助电源: PSU2 + F8 + K3 安全触点 → TB1"),
    ]
    notes = [
        "主回路：AC220V → EMI/熔断器/RCD → PSU1 48V/100A → F4 125A → K1 主接触器 → 48V 母线（25mm²）。",
        "预充：K2 预充继电器 + R1 47Ω/100W，预充 4s 后闭合 K1；48V 支路 F5 63A、F6 32A、F7 20A。",
        "24V 辅助：PSU2 48V→24V/300W；TB1 分路至主控/风扇/继电器；K3 安全继电器切断 K1 线圈。",
    ]
    compose("电源分配与安全保护电路原理图", "CMG-EL-03", "CMG-EL-03_电源分配与安全保护电路原理图", blocks, notes)

    # 04
    blocks = [
        (drive_node(), 120, 280, 1450, 1200, "1) DRV1 飞轮 50A: 48V/CAN/STO/U-V-W/制动电阻"),
        (drive_node(), 1650, 280, 1450, 1200, "2) DRV2 外框 25A: 48V/CAN/STO/U-V-W/制动电阻"),
        (drive_node(), 3180, 280, 1450, 1200, "3) DRV3 内框 15A: 48V/CAN/STO/U-V-W/制动电阻"),
        (motor_node("M1", "2.0kW"), 120, 1600, 1450, 700, "4) M1 飞轮电机 3~ 2.0kW (U/V/W + PE)"),
        (motor_node("M2", "0.75kW"), 1650, 1600, 1450, 700, "5) M2 外框电机 3~ 0.75kW (50:1)"),
        (motor_node("M3", "0.4kW"), 3180, 1600, 1450, 700, "6) M3 内框电机 3~ 0.4kW (50:1)"),
    ]
    notes = [
        "DRV1→M1 飞轮 2.0kW，DRV2→M2 外框 750W（50:1），DRV3→M3 内框 400W（50:1）；三台驱动器共 CAN-FD 与 STO。",
        "STO1/STO2 来自安全继电器 K3 的双通道触点；任一通道断开驱动器进入安全转矩关闭。",
        "制动电阻 R9/R10/R11 接驱动器 P+/PB；编码器 ENC1–ENC3 为电机内置/外置增量式，ENC4 为平台 IMU。",
        "48V 母线经 F5/F6/F7 分别至 DRV1/2/3；功率地与 PE 单点连接，CAN 屏蔽层按总线规范处理。",
    ]
    compose("电机驱动与反馈电路原理图", "CMG-EL-04", "CMG-EL-04_电机驱动与反馈电路原理图", blocks, notes)


if __name__ == "__main__":
    build()
    os._exit(0)
