# CMG 主控板 KiCad 电路原理图

## 状态

- 工具：KiCad 10.0.8（`D:\KiCad\bin\kicad-cli.exe`），单页 A0 原理图。
- 源文件：`CMG_Controller.kicad_sch`
- 网表：`CMG_Controller.net`（kicadsexpr 格式，130 个网络）
- 检查：`erc.rpt`，**0 errors / 0 warnings**（ERC 退出时可忽略的 4 类检查见报告末尾）
- 输出：`CMG_Controller.pdf`、`svg/CMG_Controller.svg`、`CMG_Controller_preview.png`
- 生成脚本：`scripts/build_kicad_schematic.py`

> 这是可继续做 PCB 设计的原理图源文件；还不是已布线的 PCB。部分器件封装尚未绑定（见“封装”节），进入 PCB 阶段时须在 KiCad 中补全封装并跑 DRC。

## 器件与电路

### 1. 24V 输入与电源
- J1：XT60 24V 输入；F1：3A 保险；D1：SMBJ33A TVS；C1 100uF/50V、C2 100nF。
- U2：TPS54360DDA，24V→5V/3.5A；R3 100k/R4 19.1k EN 分压；R5 100k RT；R6 100k/R7 19.1k 反馈分压；C3 4.7uF、C4 100nF BOOT、C5 100uF、C6 100nF；R29 10k + C30 1nF COMP 补偿；D2 SS54、L1 22uH。
- U3：TPS62130（不是 TPS62133），5V→3.3V/3A；L2 2.2uH；C7 4.7uF、C8 22uF、C9 100nF；R10 100k/R11 31.6k 反馈分压；R28 100k PG 上拉；C35 10nF SS；C6/C7 去耦。

### 2. MCU 核心
- U1：STM32H743VIT6 LQFP100；Y1 8MHz + C18/C19 22pF；Y2 32.768kHz + C20/C21 12pF。
- R8 10k/C22 100nF 复位，SW1 复位按键；R9 10k/JP1 BOOT0；C10/C11 2.2uF 分别接 VCAP1/VCAP2；C23–C27 100nF 去耦。
- J11：SWD 10pin（1 +3V3，2 SWDIO，3/5/9 GND，4 SWCLK，10 NRST，6–8 NC）；J12：UART 4pin（1 +3V3，2 TX，3 RX，4 GND）。

### 3. CAN / 编码器 / IMU 接口
- U4/U5：TCAN334；R12/R13 120Ω 终端；D3/D4 CAN 总线 ESD；J2/J3 3pin（1 CANH，2 CANL，3 GND）。
- J4–J7：4 路 AS5047P 编码器接口 6pin（1 +3V3，2 GND，3 SCK，4 MISO，5 MOSI，6 CS1–CS4），SPI1 共用，CS 独立。
- J8：ICM-42688-P IMU 接口 8pin（1 +3V3，2 GND，3 SCK，4 MISO，5 MOSI，6 CS，7 INT，8 GND），SPI2。

### 4. 安全 IO / 继电器 / 模拟量 / 外接驱动器
- J9：现场输入 6pin（1 +24V，2–5 四路光耦输入，6 GND）；四路 TLP291 + R14–R17 2.2k 限流 + R18–R21 10k 上拉。
- U10：ULN2003A；J10 6pin（1 +24V，2 OUT_K1，3 OUT_K2，4 OUT_EN，5 STO_MON，6 GND）。
- 48V 监测改为 24V 母线电压监测：R22 100k/R23 10k 分压得 ADC0_24V，C34 100nF；R24/R25 100k/10k 分压得 ADC1_24V，C35 100nF；R26 10k + R27 10k NTC 接 ADC2_NTC。
- J13–J15：三路外部驱动器 6pin，三台驱动器共用 CAN1 总线（节点地址区分），每台独立 EN/STO：1 CAN1_H，2 CAN1_L，3 STO1，4 STO2，5 DRVn_EN，6 GND。

## 封装

以下器件在本机 KiCad 10.0.8 库中未找到可直接绑定且无需采购复核的封装，故意留空；PCB 阶段须按下单型号补齐：

- J1 XT60、F1 3A 保险、U2 HSOP-8（带散热焊盘）、L1 22uH、L2 2.2uH、Y1 8MHz、Y2 32.768kHz、D3/D4 TVS。

其余器件已带封装字符串；但仍以实际供货型号/采购尺寸为准。

## 复现

```powershell
python scripts/build_kicad_schematic.py
D:\KiCad\bin\kicad-cli.exe sch export netlist --format kicadsexpr `
  -o hardware\electrical\kicad\CMG_Controller.net hardware\electrical\kicad\CMG_Controller.kicad_sch
D:\KiCad\bin\kicad-cli.exe sch erc -o hardware\electrical\kicad\erc.rpt `
  hardware\electrical\kicad\CMG_Controller.kicad_sch
D:\KiCad\bin\kicad-cli.exe sch export pdf -o hardware\electrical\kicad\CMG_Controller.pdf `
  hardware\electrical\kicad\CMG_Controller.kicad_sch
D:\KiCad\bin\kicad-cli.exe sch export svg -o hardware\electrical\kicad\svg `
  hardware\electrical\kicad\CMG_Controller.kicad_sch
```

打开 KiCad → 打开 `CMG_Controller.kicad_sch` → 检查 `Inspect > Electrical Rules Checker`（应为 0）。 
