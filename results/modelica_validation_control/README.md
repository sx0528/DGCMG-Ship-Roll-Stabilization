# 基础控制器 MWORKS / Sysplorer 互校

本目录是 PID、LQR、力矩分配和控制约束的 Modelica 端互校结果。模型为
`modelica/CoupledShipCMGControl.mo`，8 个测试台覆盖规则波/自由衰减 ×
全尺寸/缩比 × PID/LQR；全部在 Sysplorer 2026b 中完成模型检查与仿真。

## 文件

```text
raw/<TestName>_Result.msr             Sysplorer 原始结果（8 个）
data/<TestName>.csv                   导出的 10 个变量
summary.csv / summary.json            与 Python 的最大/均方根误差
figures/01_scaled_regular_pid_mwoks_vs_python.png
figures/02_scaled_regular_lqr_mwoks_vs_python.png
figures/03_free_decay_scaled_mwoks_vs_python.png
figures/04_full_regular_control_mwoks_vs_python.png
figures/05_error_summary.png
evidence_control_model_check.png       模型检查 0 错误/0 警告截图
```

## 测试台与工况

| 测试台 | 船体 | 工况 | 控制器 |
|---|---|---|---|
| `FullRegPID` / `FullRegLQR` | 1200 t | 规则波 H=2 m, T=8 s, 120 s | PID / LQR |
| `ScaledRegPID` / `ScaledRegLQR` | 1.2 t 等效 | 规则波, 120 s | PID / LQR |
| `FullFreePID` / `FullFreeLQR` | 1200 t | 自由衰减 5°, 120 s | PID / LQR |
| `ScaledFreePID` / `ScaledFreeLQR` | 1.2 t 等效 | 自由衰减 5°, 120 s | PID / LQR |

模型检查：0 错误、0 警告，188 个变量/方程。相比 Python，Modelica 端直接使用
`CMG.Components.CMGBody.tau_red[1]`，控制律、分配器、限位和抗积分饱和逻辑
按 Python 同式写入，适合作为控制链路与耦合状态方程的独立复核。

## 误差摘要

| 测试台 | max Δφ (rad) | max Δα (rad) | max Δτ_cmg (N·m) |
|---|---:|---:|---:|
| FullRegPID | 1.05e-6 | 4.62e-5 | 0.296 |
| FullRegLQR | 2.95e-6 | 3.10e-6 | 1.30e-3 |
| ScaledRegPID | 1.69e-8 | 3.13e-6 | 1.32e-2 |
| ScaledRegLQR | 7.66e-8 | 4.62e-6 | 3.15e-3 |
| FullFreePID | 1.76e-6 | 4.50e-4 | 0.575 |
| FullFreeLQR | 7.33e-6 | 7.93e-6 | 3.07e-3 |
| ScaledFreePID | 4.62e-7 | 2.77e-5 | 4.99e-2 |
| ScaledFreeLQR | 2.05e-7 | 1.39e-5 | 1.69e-3 |

最大差异出现在 PID 力矩饱和/角度限位切换时刻，来自 Modelica 事件检测与
Python 固定输出网格判定的差异；相对 1500 N·m 量级小于 0.04%。LQR 没有
积分和 PID 饱和事件，误差更小。

## 复现

1. Sysplorer 打开 `modelica/ShipRoll.mo`、`modelica/CMG.mo`、
   `modelica/CoupledShipCMGControl.mo`，检查 `CoupledShipCMGControl`。
2. 逐个运行 8 个测试台，立即复制
   `C:\Users\lzxn\Documents\MWORKS\Simulation\<TestName>\Result.msr` 到
   `results/modelica_validation_control/raw/<TestName>_Result.msr`。
3. 在项目根目录运行：

```powershell
python -m scripts.compare_control_mwoks
```

Python 端结果见 [`../coupled_control/README.md`](../coupled_control/README.md)，
公式与参数见 [`../../docs/basic_control.md`](../../docs/basic_control.md)。
