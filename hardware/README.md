# 机械结构设计交付包（台架配置）

本目录对应研究方案第 17—19 周，完整设计说明见
[`../docs/mechanical_design.md`](../docs/mechanical_design.md)。

```text
cad/   机械装配图 + 飞轮/外框/内框/主轴零件图（DWG/DXF/SVG/PDF/PNG）
bom/   CMG_BOM_v1.xlsx / CMG_BOM_v1.csv
mech/  计算汇总 JSON、选型表、BOM 速查表
3d/    Blender .blend、.glb 与三张渲染图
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
