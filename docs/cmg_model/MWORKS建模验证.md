# 双框架 CMG MWORKS/Sysplorer 建模与互校（阶段 1）

本文记录 CMG 本体模型从 Python 基线到 MWORKS/Sysplorer 的复现、检查和互校结果。按项目固定流程：**先在 Python 验证，通过后再在 MWORKS 建模并用同一工况互校；原始数据、汇总表和 300 dpi 图统一归档到 `results/`**。

## 1. 目标与范围

本阶段只做 CMG 本体：

- 外框角 α 绕机体系 z 轴；
- 内框角 β 绕外框 x 轴；
- 飞轮自转轴沿内框 y 轴；
- 输出简化反作用力矩 `τ_red`、完整反作用力矩 `τ_full`、角动量 `H/H_red`、力矩映射 `A`、奇异值与横摇控制能力。

尚未接入船体横摇、海况和控制闭环，因此本阶段不计算减摇率。

## 2. Modelica 模型

模型文件：`modelica/CMG.mo`（单文件包，不依赖 MSL）。

```text
CMG
├── Components
│   ├── Parameters      飞轮、框架惯量、限位参数
│   └── CMGBody         运动学、角动量、反作用力矩、奇异值、rank
└── Tests
    ├── ManeuverTest        α: 0→45°→0，β: 0→30°→0，8 s
    ├── ZeroPoseTest        α=β=0、零角速度静态检查，1 s
    └── SingularitySweep    α=0，β: 0→90°，10 s
```

关键口径：

| 量 | 取值 | 说明 |
|---|---:|---|
| `m_fw` | 22.8 kg | CAD φ300×40 mm |
| `R_fw` | 0.15 m | |
| `h_target` | 750 N·m·s | 方案 A |
| `J_s` | 0.2565 kg·m² | 按实心圆盘估算 |
| 等效转速 | 27,922 r/min | `h_target / J_s` |
| `I_o` | diag(0.060, 0.120, 0.100) kg·m² | CAD 外形粗估 |
| `I_i` | diag(0.040, 0.050, 0.050) kg·m² | CAD 外形粗估 |
| α 限位 | ±60° | |
| β 机械限位 | ±90° | 奇异位形 |
| β 分析软限位 | ±85° | 仅本阶段数值检查 |

`τ_full` 采用完整角动量解析导数：

```text
H = M_o ω_o + M_i ω_i + M_r ω_s
τ_full = -(dH/dt + ω_b × H)
```

`τ_red` 采用转子主导简化模型：

```text
A = -h [e_z × s_B, x_O × s_B]
τ_red = A [α̇, β̇]^T - ω_b × (h s_B)
```

奇异值解析式：

```text
σ1 = h,   σ2 = h |cos β|
```

## 3. Sysplorer 检查与运行

在 Sysplorer 2026b 中打开 `modelica/CMG.mo`，执行“检查”：

- **0 个错误、0 个警告**；
- 175 个变量、175 个方程。

依次双击测试台并点击“仿真”：

| 测试台 | 停止时间 | 输出步长 | 结果 |
|---|---:|---:|---|
| `ManeuverTest` | 8 s | 0.005 s | 1601 行 |
| `ZeroPoseTest` | 1 s | 0.01 s | 静态，无连续表 |
| `SingularitySweep` | 10 s | 0.01 s | 1001 行 |

Sysplorer 原始结果位于 `C:\Users\lzxn\Documents\MWORKS\Simulation\<模型名>\Result.msr`。每运行完一个测试台后立即复制到 `results/modelica_validation_cmg/raw/<模型名>_Result.msr`，因为下一次仿真会覆盖同名结果目录。模型检查截图见 `results/modelica_validation_cmg/evidence_01_model_check.png`。

## 4. 结果导出

`scripts/export_mwoks_cmg.py` 读取 `.msr`（HDF5）中的变量名/索引表并导出 CSV。`.msr` 中：

- `Variable Index Table` 第 2 行是类型：1=fixed、3=continuous、4=discrete；
- 第 3 行列号带符号，负数表示变量值取负（`tau_full` 的三个分量属于这一类）；
- `ZeroPoseTest` 为纯静态结果，只有 `Fixed Data Table`，没有 `Continuous Data Table`。

导出的 `data/*.csv` 行数分别为 1601、1、1001；列数分别为 23、21、12。

## 5. MWORKS vs Python 对比

对比脚本：`scripts/compare_cmg_mwoks.py`。结果见 `results/modelica_validation_cmg/tables/comparison_metrics.csv`。

| 工况 | 对比量 | 最大绝对误差 | 最大相对误差 |
|---|---|---:|---:|
| Maneuver | `α`、`β`、`α̇`、`β̇`、`α̈`、`β̈` | `5.0e-13` | `≤ 3.1e-12` |
| Maneuver | `τ_red` | `5.0e-10 N·m` | `2.5e-12` |
| Maneuver | `τ_full` | `5.0e-10 N·m` | `2.5e-12` |
| Maneuver | `H`、`H_red` | `5.0e-10 N·m·s` | `6.7e-13` |
| Maneuver | 奇异值、`roll_authority` | `5.0e-10 N·m·s` | `6.7e-13` |
| SingularitySweep | `tau_map`、奇异值、`roll_authority` | `3.9e-9 N·m·s` | `5.3e-12` |
| SingularitySweep | `rank_value` | `0` | `0` |
| ZeroPose | `tau_map`、奇异值、`H/H_red`、零力矩 | `0` | `0` |

误差量级与 CSV 12 位有效数字输出一致。至少说明：

1. MWORKS 与 Python 采用同一坐标约定、同一参数；
2. 完整模型角动量导数与反作用力矩公式正确；
3. 奇异值、rank、横摇控制能力的解析关系在 MWORKS 中复现；
4. 零姿态静态结果与解析值逐项一致。

`SingularitySweep` 末端 β=90° 的 MWORKS 结果为 `σ=[750, 0]`、`rank=1`；对应 Python 结果相同。

## 6. 图表清单

见 `results/modelica_validation_cmg/figures/`：

1. `01_maneuver_tau_red_mwoks_vs_python.png`：简化反作用力矩三轴对比；
2. `02_maneuver_tau_full_mwoks_vs_python.png`：完整反作用力矩三轴对比；
3. `03_maneuver_angular_momentum_mwoks_vs_python.png`：`H` 与 `H_red` 六分量对比；
4. `04_maneuver_torque_error.png`：力矩时域误差；
5. `05_singularity_sweep_mwoks_vs_python.png`：奇异值/横摇控制能力扫描；
6. `06_zero_pose_static_check.png`：零姿态力矩映射热力图。

## 7. 结论与限制

- 阶段结论：CMG 本体的 Python 模型与 MWORKS 模型在给定工况下数值一致，可用于下一阶段与船体横摇耦合。
- 飞轮 `h=750 N·m·s` 与 CAD 3000 r/min 的矛盾仍未消除，需在飞轮选型/闭环前确定最终参数。
- 框架惯量为粗估值，后续应使用 CAD 质量属性替换。
- β=±90° 为奇异位形；分析软限位 ±85° 仅用于本阶段数值检查，不是最终机械限位。
- 本阶段未接入船体横摇和控制器，不能给出减摇率。

## 8. 下一步

按既定流程进入 CMG-船体横摇耦合阶段：

1. 在 Python 中接入 CMG 反作用力矩，建立横摇-CMG 四自由度/耦合模型；
2. 设计并验证控制律（如 PD/LQR），检查执行器限幅与奇异规避；
3. Python 验证通过后，在 MWORKS 中复现同一工况并互校；
4. 每个阶段保存原始 CSV、汇总表和 300 dpi 图到 `results/<阶段名>/`，供报告和 PPT 使用。
