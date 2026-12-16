# 电控系统交付包（硬件电气）

本目录包含双框架 CMG 电控系统的方案级架构图，以及**元器件级电路原理图初稿**（schematic capture）。尚未完成 PCB 布局布线，也没有 EDA 工具的 ERC/DRC 签核。

## 文件

| 文件 | 说明 |
|---|---|
| `electrical_summary.json` | 功率预算、预充、保护、接口摘要 |
| `power_budget.csv` | 48V/24V/驱动功率与电流预算 |
| `protection_schedule.csv` | ACL/48V 总保护与各支路保护配合 |
| `io_map.csv` | 主控引脚/外设/连接器/方向 |
| `cable_schedule.csv` | 主回路/信号/编码器线缆规格 |
| `electrical_BOM_v1.xlsx` / `.csv` | 67 行电气 BOM（主控、电源、驱动、传感器、连接器、线缆、保护） |
| `schematics/block_diagrams/` | 早期 6 张 A2 方案级方框/接口图，仅供架构说明，**不能用于画 PCB** |
| `schematics/CMG-EL-02A…04_*电路原理图*.png/.pdf` | 5 张 A2 元器件级电路原理图初稿（02A/02B/02C/03/04），含真实元件符号、refdes、参数和网络标号 |
| `schematics/_drawing_spec.md` | 图纸编号、图幅与图层约定 |

## 关键指标

- 48V 主电源：4.8 kW（100A）；总负载 3517 W / 73.3 A，PSU 利用率 73%，裕度 1.36×。
- 三路驱动：飞轮 50A（2.0 kW）、外框 25A（750 W+50:1）、内框 15A（400 W+50:1）。
- 预充：47 Ω/100 W；τ=0.75 s，4 s 预充；峰值 1.02 A/49 W；电阻瞬时能量 18.4 J。
- 保护：F4 125A 总熔断；F5/F6/F7 63/32/20A；24V 支路 10A；AC C32 + RCD + EMI。
- 编码器：AS5047P 14 位（0.02197°/count，0.000383 rad）；飞轮 3000 r/min 时 819200 count/s。
- IMU：ICM-42688-P，6 轴，SPI，1 kHz。
- 主控：STM32H743VIT6，2×FDCAN（TCAN334）、SPI1×4 编码器、SPI2 IMU、SWD/UART、安全 IO。

## 快速查看

1. `schematics/CMG-EL-02A_主控板电路原理图（一）：电源与 MCU 核心.png`：J1/F1/D1、U2 TPS54360、U3 TPS62133、U1A/U1B STM32H743；
2. `schematics/CMG-EL-02B_主控板电路原理图（二）：通信与传感器接口.png`：TCAN334、AS5047P、ICM-42688-P；
3. `schematics/CMG-EL-02C_主控板电路原理图（三）：安全 IO 与模拟量.png`：TLP291-4、ULN2003A、ADC 分压/NTC；
4. `schematics/CMG-EL-03_电源分配与安全保护电路原理图.png`：PSU1/PSU2、F4/F5–F8、K1/K2/K3；
5. `schematics/CMG-EL-04_电机驱动与反馈电路原理图.png`：DRV1–DRV3、M1–M3、制动电阻、STO/CAN；
6. `schematics/block_diagrams/`：旧版方案框图，仅用于汇报，不要当作 PCB 原理图。

## 复现

```powershell
python -m scripts.electrical_design
python -m scripts.electrical_circuits
python -m scripts.electrical_circuits_more
python -m pytest tests/test_electrical.py -q
```

## 限制

- 当前电路图是**元器件级原理图初稿**，由 schemdraw 生成，仍未在 KiCad/Altium 等 EDA 中建立元件封装、网络表并完成 ERC；不能直接投板。进入 PCB 前必须：补齐所有去耦/晶振负载电容/终端匹配/ESD/EMC 器件，核对每个 IC 的引脚号和封装，建立 netlist、检查电源域/地分割/爬电距离，再完成布局布线。
- 早期 `block_diagrams/` 只是架构/接口框图，不能用于 PCB。两者不要混用。
- 230V AC 与 48V/100A 属危险电压/大电流，装配、接地、漏保、急停和 STO 验证必须由专业人员按当地规范完成。
- 采购前按实际驱动器/电机/编码器手册复核熔断曲线、线径、接插件、制动电阻功率和母线电容预充。
