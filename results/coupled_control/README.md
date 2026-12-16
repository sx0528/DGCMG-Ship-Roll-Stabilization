# 基础减摇控制器结果（PID / LQR）

本目录是研究方案第 10—12 周基础控制算法的 Python 验证结果。所有数据由
`python -m simulation.control_runner` 重新生成，规则波为 H=2 m、T=8 s，
自由衰减初始横摇 5°，仿真 120 s，输出步长 0.02 s。

## 文件

```text
summary.csv / summary.json          12 个工况的指标汇总
data/<工况>.csv                     时域状态、控制量、能量与约束标志
figures/01_regular_full_roll_compare.png
figures/02_regular_scaled_roll_compare.png
figures/03_regular_scaled_pid_constraints.png
figures/04_regular_scaled_lqr_constraints.png
figures/05_free_decay_scaled_compare.png
figures/06_summary_bars.png
figures/07_regular_scaled_energy_balance.png
```

## 结果摘要（后 40% 时间最大 φ）

| 工况 | 关闭 | PID | LQR |
|---|---:|---:|---:|
| 规则波，全尺寸 1200 t | 2.605° | 2.602° | 2.605° |
| 规则波，缩比 1.2 t 等效 | 2.605° | 0.127° | 0.896° |
| 自由衰减，全尺寸 1200 t | 0.647° | 0.631° | 0.647° |
| 自由衰减，缩比 1.2 t 等效 | 0.647° | 0.001° | <0.001° |

全尺寸单台 `h=750 N·m·s` 权限不足：PID 在 ±1500 N·m 附近饱和（规则波
98% 时间力矩受限），稳态只从 2.605° 降到 2.602°；LQR 因代价函数中控制
权重偏大、增益较低，几乎不动作。缩比等效船（惯性/复原刚度 ×1e-3）上
PID 与 LQR 都能把规则波横摇压到 0.13° / 0.90°，但外框约 29% 时间到达
±60° 或速率限幅。

能量相对残差在 `2.6e-13`～`1.2e-9`，来自积分状态 `work_integral`，不是
后处理梯形积分。

## 图表说明

- `01`：全尺寸规则波 PID/LQR 与关闭状态对比，说明“权限不足”的物理限制；
- `02`：缩比规则波 PID/LQR 与关闭状态对比；
- `03`：缩比规则波 PID 的 φ、α、α_dot/β_dot 与 τ_des/τ_cmg，显示 ±60° 限位、
  速率限幅、期望/实际力矩差与抗积分饱和效果；
- `04`：缩比规则波 LQR 的同样四联图；
- `05`：缩比自由衰减 PID/LQR 与关闭状态对比；
- `06`：12 工况稳态横摇幅值柱状图（PPT 可直接用）；
- `07`：缩比规则波 PID/LQR 机械能变化 ΔE 与累计功 ∫P dt 对比，验证能量一致。

## 复现

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python -m simulation.control_runner
python -m pytest -q
```

MWORKS 同工况互校见
[`../modelica_validation_control/README.md`](../modelica_validation_control/README.md)。
模型、公式与参数详见
[`../../docs/basic_control.md`](../../docs/basic_control.md)。
