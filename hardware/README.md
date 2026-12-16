# 机械与电控硬件交付包（台架配置）

本目录对应研究方案第 17—19 周，完整设计说明见
[`../docs/mechanical_design.md`](../docs/mechanical_design.md)。

```text
cad/   机械装配图 + 飞轮/外框/内框/主轴零件图（DWG/DXF/SVG/PDF/PNG）
bom/   CMG_BOM_v1.xlsx / CMG_BOM_v1.csv
mech/  计算汇总 JSON、选型表、BOM 速查表
3d/    Blender .blend、.glb、三张渲染图与 8 s 动画；早期 180 mm 深外框演示移至 archive/early_blender_demo/
electrical/  电控方案：功率预算、BOM、IO 表、6 张 A2 原理图（SVG/PNG/PDF）
```

关键口径：台架飞轮 φ300×40 实心盘 + 轮毂，3000 r/min，`J=0.2521 kg·m²`，
`h=79.2 N·m·s`；外框 440×320×348、内框 350×190×230；总质量约 134.8 kg。
台架 `h` 与全尺寸控制仿真 `h=750` 不同，硬件闭环前必须按 `h=79.2` 重算控制量，
不能直接套用 ±1500 N·m 的仿真限幅。

重新生成：

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python -m scripts.mechanical_design      # BOM、计算汇总、3 张图
python -m scripts.build_mech_cad         # 5 张图纸（DXF/SVG/PDF/PNG）
"D:\Blender\blender.exe" --background --factory-startup --python hardware\3d\build_cmg_demo.py -- --glb
```

安全提醒：飞轮储能约 12.4 kJ；升速前必须完成动平衡、防护罩、超速/急停联锁
和低速盘车。本设计未做飞散包容性试验，不构成“可承受飞轮破裂”的结论。

## 电控系统（阶段 5）

按研究方案第 20—21 周交付，说明见
[`../docs/electrical_system.md`](../docs/electrical_system.md) 与
[`electrical/README.md`](electrical/README.md)。按用户要求只交方案级原理图，
不做 PCB 布局布线。

- 48V/4.8kW 主电源、3 路 48V 伺服驱动（飞轮 50A / 外框 25A / 内框 15A）、
  STM32H743 主控板、4×AS5047P 编码器、ICM-42688-P IMU、24V 辅助电源与
  K3/STO 安全链。
- 6 张 A2 原理图：`CMG-EL-01` 系统架构、`CMG-EL-02A/02B/02C` 主控板三图、
  `CMG-EL-03` 电源与保护、`CMG-EL-04` 驱动/反馈接线。
- 关键指标：48V 负载 3517W/73.3A，电源利用率 73%；预充 47Ω/100W、τ=0.75s、
  4s 预充；编码器 14 位（0.000383 rad）。

重新生成：

```powershell
python -m scripts.electrical_design
python -m scripts.electrical_schematics
python -m pytest tests/test_electrical.py -q
```
