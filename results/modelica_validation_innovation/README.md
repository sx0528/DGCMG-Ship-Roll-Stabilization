# 创新研究代表工况：MWORKS/Sysplorer 互校

本目录是创新专题的 **3 个代表工况** 的 MWORKS 互校，不是全部频率/参数/初始角扫描的逐点 MWORKS 复现；全量扫描在 `results/innovation_study/`。

## 工况与输入

| 测试台 | 目的 | 关键输入 |
|---|---|---|
| `ScaledT12PID` | 偏离共振的波浪周期 | 1:1000 缩比船，H=2 m，T=12 s，PID，h=750 N·m·s |
| `ScaledH500PID` | 降低飞轮角动量 | 1:1000 缩比船，H=2 m，T=8 s，h=500 N·m·s，PID |
| `ScaledBeta90FixedPID` | 固定内框奇异初值 | 1:1000 缩比船，β0=90°，T=8 s，固定内框基线 |

模型位于 `modelica/CMGInnovationStudy.mo`；Python 基准在 `python_data/`，Sysplorer 导出在 `data/`，原始 `.msr` 在 `raw/`。

## 互校结果

| 测试台 | max |Δφ| (rad) | max |Δτ| (N·m) |
|---|---:|---:|
| ScaledT12PID | 1.94e-09 | 7.64e-04 |
| ScaledH500PID | 4.13e-07 | 0.11 |
| ScaledBeta90FixedPID | 3.81e-06 | 0.00 |

三台均显示 **0 错误、0 警告**（191 变量/191 方程），Sysplorer 证据截图见 `evidence_model_check.png`。误差主要为固定步长/连续事件处理差异；工况本身的变化（T、h、β0）见 `results/innovation_study/` 的 Python 扫描。

## 用途边界

- 本目录只回答“创新代表工况在 MWORKS 中能否复现”；
- 不把 3 个代表点当作全参数扫描的 MWORKS 验证；
- 报告中 MWORKS 证据图表使用本目录 `figures/`，参数规律使用 `results/innovation_study/`。
