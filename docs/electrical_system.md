# 双框架 CMG 电控系统说明

本文件对应研究方案第 20—21 周“电控系统开发”交付：主控板、三路伺服驱动、编码器、IMU、电源与保护。主控板已在 **KiCad 10.0.8** 中完成**单页 A0 元器件级电路原理图**：`hardware/electrical/kicad/CMG_Controller.kicad_sch`，130 个网络，ERC **0 errors / 0 warnings**。所有元件值、接插件和型号为台架样机初选；正式采购和 PCB 前还需按实际供应商手册复核并补齐封装/布局/DRC。

## 0. 图纸状态（2026-12-17）

- **最终原理图（PCB 输入）**：`hardware/electrical/kicad/CMG_Controller.kicad_sch`（KiCad 10.0.8，A0 单页），配套 `CMG_Controller.pdf`、`svg/CMG_Controller.svg`、`CMG_Controller.net`、`erc.rpt`；ERC 0 errors / 0 warnings。说明见 `hardware/electrical/kicad/README.md`。
- **本轮已补齐**：8 MHz 主晶振与 32.768 kHz RTC 及各自负载电容（22 pF / 12 pF）；TPS54360 与 TPS62130 的反馈分压（R6/R7、R10/R11）、COMP 补偿（R29+C30）、EN 分压与 PG 上拉；CAN1/CAN2 的 120Ω 终端与 TVS ESD；J1–J15 的逐针网络和网络标号；J10 改为 6 针（含 STO_MON）；三路驱动器共用 CAN1、独立 EN/STO；VCAP1/VCAP2 各自 2.2uF 去耦；MCU 的 48V 监测通道按 24V 系统改为 24V 监测（ADC0_24V）。
- **早期初稿/框图（归档）**：`hardware/electrical/schematics/` 下 5 张 schemdraw 电路初稿和 `block_diagrams/` 6 张 A2 方案框图仅作历史与汇报参考，**不能作为 PCB 输入**。
- **PCB 阶段仍需做**：9 个器件的封装留空（J1 XT60、F1、U2、L1、L2、Y1、Y2、D3、D4），须按采购型号绑定封装；然后完成布局、布线、DRC、载流/热/EMC/安规复核。

## 1. 系统架构

```text
AC 230V → S4 隔离开关 → F9 C32 → F10 RCD → FL1 EMI → PSU1 48V/100A/4.8kW
                                                   │
                                      F4 125A 总熔断
                                                   │
                         ┌─────────────────────────┼─────────────────────┐
                         │                         │                     │
                    K1 150A 主接触器          K2 + R1 47Ω 预充      制动电阻 R9/R10/R11
                         │                         │
                    48V DC 母线（25 mm²）
              ┌──────────┼──────────┐
          F5 63A     F6 32A     F7 20A
              │          │          │
          DRV1 50A   DRV2 25A   DRV3 15A
          飞轮 2.0kW  外框 750W  内框 400W
              │          │          │
           M1 飞轮    M2 外框    M3 内框
              └──────────┴──────────┘
                         │
                 STM32H743 主控板
                  ├─ FDCAN1：3 台驱动器（CANopen，1 Mbit/s）
                  ├─ SPI1：4× AS5047P（α 外框 / β 内框 / f 飞轮 / φ 平台）
                  ├─ SPI2：ICM-42688-P（6 轴 IMU，1 kHz）
                  ├─ 4 路光耦输入 / 3 路光耦输出
                  └─ K3 安全链：急停 → STO → 驱动器使能
                         │
              48V→24V/300W 隔离电源（PSU2）
              24V 辅助：主控、风扇、继电器、K3 线圈
```

- **48V 主回路**：5.4 kW 台架按 4.8 kW 电源选型，负载稳态 3517 W（73.3 A），电源利用率为 73%；AC 侧按 4.8 kW 计算约 23.4 A，前端选 32 A 开关与 30/32 A 保护并配 RCD。
- **预充**：47 Ω/100 W 铝壳电阻，时间常数 τ = R·C ≈ 0.75 s；建议预充 4 s（约 5.3τ）后再闭合 K1。预充峰值约 1.02 A、49 W，电阻瞬时能量约 18.4 J；按 100 W 连续功率留有明显裕量。
- **24V 辅助**：PSU2 48→24V/300W 隔离模块，供主控板、风扇、继电器线圈和 K3 安全链；与 48V 功率地单点汇接。
- **制动**：飞轮 2 Ω/1500 W、外框 10 Ω/300 W、内框 20 Ω/150 W（按 48V 估算），接驱动器 P+/PB；最终阻值以驱动器母线允许的最低阻值和制动占空比复核。

功率与保护明细见 `hardware/electrical/electrical_summary.json`、`power_budget.csv`、`protection_schedule.csv`。

## 2. 主控板

- MCU：**STM32H743VIT6（LQFP100）**；24V 输入经 F1 3A、SMBJ33A TVS、PMOS 防反接后进入 TPS54360（5V/3.5A）和 TPS62133（3.3V/3A）。
- 时钟/复位：8 MHz 主晶振 + 32.768 kHz RTC，复位上拉 10 kΩ + 100 nF，BOOT0 10 kΩ 下拉，SWD 10-pin。
- 通信：2 路 FDCAN → 2 片 TCAN334 → J2/J3（120 Ω 终端，CANopen 1 Mbit/s）；SPI1 挂 4 片 AS5047P（U7–U10，J4–J7）；SPI2 挂 ICM-42688-P（U6，J8）；UART1 调试/上位机。
- 安全 IO：TLP291-4 四路光耦输入（急停/STO/预充/接触器/过温等状态），ULN2003A 三路光耦/达林顿输出（预充、主接触器、STO/辅助）；48V、24V 分压到 3.3V SAR ADC 监测；NTC 10 kΩ/B3950 温度监测。
- 电流预算：24V 输入约 1A、5V 轨约 1.2A、3.3V 轨约 0.6A；详细去耦见原理图注释。

## 3. 三路电机驱动

| 驱动 | 电机 | 驱动持续电流 | 制动电阻 | 编码器 |
|---|---|---|---|---|
| DRV1 | 飞轮 48V 2.0 kW 伺服 | 50A | 2 Ω/1500 W | ENC3=f 飞轮 |
| DRV2 | 外框 48V 750 W + 50:1 | 25A | 10 Ω/300 W | ENC1=α 外框 |
| DRV3 | 内框 48V 400 W + 50:1 | 15A | 20 Ω/150 W | ENC2=β 内框 |

- 驱动器统一要求：48V 供电、CANopen（1 Mbit/s，节点 1/2/3）、STO 双通道、支持位置/速度/扭矩模式和制动电阻接口；DRV1 建议带驱动器内部电机编码器作换向/高速速度环，AS5047P 作独立监测与冗余。
- 编码器：AS5047P 14 位（16384 count/rev）；角度分辨率 0.02197°（3.83×10⁻⁴ rad）；3000 r/min 时计数率 819200 count/s；1/10/20 ms 差分速度量化分别约 0.383/0.038/0.019 rad/s。飞轮 3000 r/min 只适合用驱动器内部编码器做高速速度环，AS5047P 用于飞轮慢速位置/独立监测。
- IMU：ICM-42688-P，6 轴，SPI，±2000 °/s/±16 g 可配，1 kHz 中断采样；用于船体横摇角速度/加速度冗余与滤波。

## 4. 安全链与上电时序

1. AC 上电，PSU1 输出 48V（K1 断开，K2 断开）。
2. 主控自检 48V/24V/驱动状态/编码器/IMU；无欠压、过流、过温、急停复位。
3. 若急停未释放或 STO 反馈异常，禁止预充；否则闭合 K2，经 47 Ω 预充，4 s 后检测母线 > 40V。
4. 闭合 K1，断开 K2，检查母线电压；24V 辅助正常。
5. 急停链闭合 → 安全继电器 K3 释放 STO（**STO 为高电平时允许输出**）；主控再发驱动器使能。
6. 故障：急停/过流/过温/驱动报警 → 驱动器 STO 或关断 → 打开 K1 → 预充/母线泄放；故障复位后方可重新预充。
7. 48V 母线、电池或大电容残压 > 60V 视为危险；断电后至少等待 5 min，并用万用表确认。

> 注：急停链直接用**常闭双通道**硬件切断 K3 线圈/驱动器 STO，软件只读状态，不得用软件代替急停链；AC 与 48V 主回路由有资质人员按当地电气规范施工，调试时使用限流电源与绝缘工具。

## 5. 端子与线束

- 48V 主母线 25 mm²（100A 级），分支 6/4/2.5 mm² 按 63/32/20A；24V 辅助 1.5 mm²。
- 编码器/IMU/光耦用屏蔽双绞线，屏蔽层在控制柜侧单端接 PE；电机动力线与信号线分槽、保持 ≥100 mm 间距，编码器线与动力线交叉时垂直。
- J2/J3：CANopen 5-pin M8；J4–J7：编码器 6-pin M8；J8：IMU 8-pin M8；急停/安全链用双通道 NC 接点。
- 完整引脚见 `hardware/electrical/io_map.csv` 与 `cable_schedule.csv`（按 J1…J12、X1… 编号）。

## 6. 图纸清单

| 图号 | 文件 |
|---|---|
| CMG-EL-01 | 系统电气架构图（方案框图，`block_diagrams/`） |
| CMG-EL-KICAD | **KiCad 最终主控板原理图**：`hardware/electrical/kicad/CMG_Controller.kicad_sch`（A0，ERC 0） |
| CMG-EL-02A | 主控板电路原理图（一）：电源与 MCU 核心（早期 schemdraw 初稿） |
| CMG-EL-02B | 主控板电路原理图（二）：通信与传感器接口（元器件级初稿） |
| CMG-EL-02C | 主控板电路原理图（三）：安全 IO 与模拟量（元器件级初稿） |
| CMG-EL-03 | 电源分配与安全保护电路原理图（元器件级初稿） |
| CMG-EL-04 | 电机驱动与反馈电路原理图（元器件级初稿） |

**PCB 输入以 `hardware/electrical/kicad/CMG_Controller.kicad_sch` 为准**；方案框图位于 `hardware/electrical/schematics/block_diagrams/`，早期电路初稿位于 `hardware/electrical/schematics/`（仅归档）。主控板进入 PCB 设计前，还需补齐上述 9 个空封装并做布局布线、DRC、载流/热/EMC/安规复核。

## 7. 验证与限制

- 已校核：48V 功率预算、PSU 利用率、AC 电流、预充 τ/峰值/能量、保护分级、编码器分辨率/速度量化、图上端子与 BOM 数量。
- 未做：真实驱动器/电机/编码器供应商曲线核对，短路/过流/热/EMC/浪涌/绝缘耐压试验，PCB 布局布线，软件固件实现。实际采购前须按具体型号手册复核 F4/F5/F6/F7 与驱动器内部保护配合，并按 48V 100A 等级重新确认连接器、端子、线径和温升。
- 安全声明：本设计为教学/竞赛台架方案，不是船舶认证产品或可并网的电气装置；涉及 230V AC 和 48V 大电流的装配、接地、漏保与急停验证必须由专业人员完成。

### 7.1 图纸覆盖范围（对批注“这些原理图上都有吗？”的说明）

六张图上**明确画出的内容**：

- AC 进线：S4 隔离开关、F9 C32、F10 RCD（30mA）、FL1 EMI 滤波器；
- PE 保护接地符号与 48V/24V 参考地（系统图与电源保护图）；
- 急停 S1、门开关 S2、K3 安全继电器、驱动器 STO 接口和安全链（E-01/E-03/E-04）；
- 48V 总熔断 F4、K1 主接触器、K2+47Ω 预充、三路支路熔断器和 24V 支路保护。

**原理图不表达、必须由施工与调试验收文件覆盖的内容**：

- 装配工艺：线径/端子压接、螺栓扭矩、爬电距离/电气间隙、线号与线色、防护罩与机械固定；
- 接地施工与测试：PE 连续性、等电位连接、接地电阻、绝缘电阻和耐压试验；
- 漏电保护动作试验：RCD 试验按钮/测试仪按 30mA 动作时间验证；
- STO 验证：双通道响应时间、急停后驱动器输出关断、残余能量泄放和复位逻辑；
- EMC、温升、短路分断能力与电池/大电容残压验证。

也就是说，**RCD、PE、急停/STO 的电气符号和回路在图上；装配、接地测试、漏保动作测试和 STO 验证流程不在原理图中**，本文件第 4 节和后续整机调试清单给出这些要求。需要的话可另补一张《安全与接地施工说明图》。

## 8. 早期 schemdraw 初稿复现（归档）

```powershell
python -m scripts.electrical_design       # 计算、BOM、CSV/JSON、功率/保护/上电时序图
python -m scripts.electrical_circuits         # 生成 02A 早期 schemdraw 初稿（归档）
python -m scripts.electrical_circuits_more    # 生成 02B/02C/03/04 早期 schemdraw 初稿（归档）
python -m scripts.electrical_schematics       # 生成 6 张方案框图（block_diagrams/）
python -m pytest tests/test_electrical.py -q
```

输入参数集中在 `scripts/electrical_design.py` 的 `SPEC`/`BOM_ROWS` 与 `scripts/electrical_schematics.py` 的坐标/图纸函数中。


## 9. KiCad 最终原理图（2026-12-17）

- 源文件：`hardware/electrical/kicad/CMG_Controller.kicad_sch`；打开后可在 KiCad 中直接编辑、导出网表/PDF、进入 PCB。
- 验证：`erc.rpt` 为 0 errors / 0 warnings；网表已核对 `+24V_IN`/`+24V_F`/`GND`/`VCAP1`/`VCAP2`/`CAN1_H/L`/`CAN2_H/L`/`COMP`/`STO_MON`/`ADC0_24V`/`DRVx_EN` 等关键网络。
- 生成与导出命令见 `hardware/electrical/kicad/README.md`。
- 该版本已包含晶振负载电容、反馈分压、COMP 补偿、PG 上拉、CAN 终端/ESD、连接器针位；**尚未绑定 9 个器件封装，也未做 PCB 布局布线**。
