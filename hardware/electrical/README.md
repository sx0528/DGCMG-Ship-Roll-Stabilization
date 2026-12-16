# 电控系统交付包（硬件电气）

本目录为双框架 CMG 电控系统的**方案级**硬件交付；按用户要求只交原理图，不做 PCB 布局布线。

## 文件

| 文件 | 说明 |
|---|---|
| `electrical_summary.json` | 功率预算、预充、保护、接口摘要 |
| `power_budget.csv` | 48V/24V/驱动功率与电流预算 |
| `protection_schedule.csv` | ACL/48V 总保护与各支路保护配合 |
| `io_map.csv` | 主控引脚/外设/连接器/方向 |
| `cable_schedule.csv` | 主回路/信号/编码器线缆规格 |
| `electrical_BOM_v1.xlsx` / `.csv` | 67 行电气 BOM（主控、电源、驱动、传感器、连接器、线缆、保护） |
| `schematics/CMG-EL-01…04` | 6 张 A2 方案级原理图，各含 SVG/PNG/PDF |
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

1. `schematics/CMG-EL-01_系统电气架构图.png`：整体架构与三路驱动；
2. `schematics/CMG-EL-02A/02B/02C_*.png`：主控板三张分图；
3. `schematics/CMG-EL-03_电源分配与安全保护原理图.png`：AC/48V/24V/预充/STO；
4. `schematics/CMG-EL-04_电机驱动与反馈接线图.png`：驱动—电机—编码器—制动电阻接线。

## 复现

```powershell
python -m scripts.electrical_design
python -m scripts.electrical_schematics
python -m pytest tests/test_electrical.py -q
```

## 限制

- 方案级框图/接口级原理图，不是可直接投板的元器件级网表；进入 PCB 前需补去耦、晶振匹配、保护器件、EMC/热设计和 DFM 复核。
- 230V AC 与 48V/100A 属危险电压/大电流，装配、接地、漏保、急停和 STO 验证必须由专业人员按当地规范完成。
- 采购前按实际驱动器/电机/编码器手册复核熔断曲线、线径、接插件、制动电阻功率和母线电容预充。
