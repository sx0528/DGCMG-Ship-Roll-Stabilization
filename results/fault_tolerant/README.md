# 故障诊断与容错运行结果

## 文件

```text
summary.csv                 汇总指标（8 个场景）
data/                       每个场景的时域 CSV
figures/                    7 张图表（PNG + SVG）
figures/06_mode_timeline.png
```

## 复现命令

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python -m simulation.fault_tolerant_runner
```

## 结论摘要

- 健康工况：误报 0，检测标志均为 False。
- 外框卡滞：检测 8.355 s（故障 6.0 s，确认延迟 2.355 s）；切入内框后稳态 RMS 1.771° → 1.728°，收益约 2.4%。
- 横摇角传感器冻结：检测 6.35 s；陀螺积分重构后稳态 RMS 1.601° → 1.572°，收益约 1.8%。
- 飞轮 h 下降 45%：检测 8.355 s；稳态 RMS 1.693° 不变，仅保持可控，不能宣称性能恢复。
- 内框卡滞（启动自检）：0.56 s 确认；外框继续工作。

## 重要说明

本实验使用单台 CMG、台架等效船，h=79.2 N·m·s；不能与 1200 t 实船的多 CMG 冗余混为一谈。FTT 的收益受单台执行器能力限制，且本阶段未做离散控制器、PWM/驱动器、丢包与 EMC 验证。
