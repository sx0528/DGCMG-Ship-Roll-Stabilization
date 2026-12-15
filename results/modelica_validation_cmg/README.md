# CMG 阶段 MWORKS / Sysplorer 互校结果

本目录保存双框架 CMG 本体模型在 **MWORKS.Sysplorer 2026b** 中的检查、仿真、原始结果和与 Python 基线的对比。Python 先验结果在 `../cmg_model/`，Modelica 模型在 `../../modelica/CMG.mo`。

## 1. 结论

- `CMG.mo` 通过 Sysplorer 模型检查：**0 个错误、0 个警告**（175 个变量、175 个方程）。
- 三个测试台均成功仿真：`ManeuverTest`（8 s）、`ZeroPoseTest`（1 s，静态）、`SingularitySweep`（10 s）。
- MWORKS 与 Python 的时域曲线、角动量、力矩映射、奇异值和横摇控制能力在数值上一致：
  - 最大绝对误差约 `4.0e-9`（N·m 或 N·m·s 量级）；
  - 最大相对误差约 `5.3e-12`；
  - 上述误差处于 CSV 以 12 位有效数字输出时的舍入量级。
- `SingularitySweep` 在 β=90° 时两个奇异值为 `[750, 0]`，`rank=1`；与 Python 一致。

## 2. 测试台与输出

| 测试台 | 工况 | 停止时间 / 输出步长 | 主要输出 |
|---|---|---:|---|
| `CMG.Tests.ManeuverTest` | α: 0→45°→0，β: 0→30°→0，余弦包络，首尾角速度/角加速度为 0 | 8 s / 0.005 s | `tau_red`、`tau_full`、`H`、`H_red`、奇异值 |
| `CMG.Tests.ZeroPoseTest` | α=β=0，角速度/角加速度均为 0 的静态检查 | 1 s / 0.01 s | `tau_map`、奇异值、角动量 |
| `CMG.Tests.SingularitySweep` | α=0，β: 0→90°，β̇ 恒定 | 10 s / 0.01 s | `tau_map`、奇异值、`roll_authority`、`rank_value` |

### 关键对比指标

| 工况 | 对比量 | 最大绝对误差 | 最大相对误差 |
|---|---|---:|---:|
| Maneuver | 简化反作用力矩 `τ_red` | `5.0e-10 N·m` | `2.5e-12` |
| Maneuver | 完整反作用力矩 `τ_full` | `5.0e-10 N·m` | `2.5e-12` |
| Maneuver | 角动量 `H` / `H_red` | `5.0e-10 N·m·s` | `6.7e-13` |
| Maneuver | 奇异值 / 横摇控制能力 | `5.0e-10 N·m·s` | `6.7e-13` |
| SingularitySweep | 力矩映射 / 奇异值 / `roll_authority` | `3.9e-9 N·m·s` | `5.3e-12` |
| SingularitySweep | 秩 `rank_value` | `0` | `0` |
| ZeroPose | 力矩映射 / 奇异值 / 角动量 | `0` | `0` |

完整逐项数据见 [`tables/comparison_metrics.csv`](tables/comparison_metrics.csv)，机器可读版本见 [`tables/comparison_metrics.json`](tables/comparison_metrics.json)。

## 3. 文件与证据

```text
raw/
  ManeuverTest_Result.msr       Sysplorer 原始结果（HDF5）
  ZeroPoseTest_Result.msr       Sysplorer 原始结果（静态）
  SingularitySweep_Result.msr   Sysplorer 原始结果
data/
  ManeuverTest.csv              MWORKS 导出，1601 行 × 23 变量
  ZeroPoseTest.csv              MWORKS 导出，1 行 × 21 变量
  SingularitySweep.csv          MWORKS 导出，1001 行 × 12 变量
figures/
  01_maneuver_tau_red_mwoks_vs_python.png
  02_maneuver_tau_full_mwoks_vs_python.png
  03_maneuver_angular_momentum_mwoks_vs_python.png
  04_maneuver_torque_error.png
  05_singularity_sweep_mwoks_vs_python.png
  06_zero_pose_static_check.png
tables/
  comparison_metrics.csv/.json
evidence_01_model_check.png     Sysplorer 模型检查截图（0 错误、0 警告）
```

图 01–03 为 MWORKS 实线与 Python 虚线叠加；图 04 为力矩误差（对数纵轴，低于 `1e-12` 按 `1e-12` 显示）；图 05 为 β 扫描；图 06 为零姿态力矩映射热力图。

## 4. 复现命令

在项目根目录执行：

```powershell
# 1) Python 先验（已通过）
python scripts/run_cmg_validation.py

# 2) Sysplorer GUI 打开 modelica/CMG.mo，检查并运行三个测试台后，
#    把 C:\Users\lzxn\Documents\MWORKS\Simulation\<模型名>\Result.msr
#    复制为 raw/<模型名>_Result.msr

# 3) 导出 MWORKS CSV
python scripts/export_mwoks_cmg.py

# 4) MWORKS vs Python 对比、出图
python scripts/compare_cmg_mwoks.py
```

Sysplorer 中每个测试台的具体步骤和参数见 [`../../modelica/README.md`](../../modelica/README.md)。

## 5. 口径与限制

- 飞轮采用方案 A：`h_target = 750 N·m·s`；CAD 标注的 3000 r/min 仅对应约 80.6 N·m·s，仍为待修正项。
- 框架惯量 `I_o`、`I_i` 为按 CAD 外形粗估，拿到 CAD 质量属性后需替换。
- β=±90° 是力矩映射的奇异位形；分析软限位 β=±85° 仅用于本阶段数值检查，不等同于最终 CAD 机械限位。
- `ZeroPoseTest` 是静态零点检查（角速度为零），不是时域机动；时域一致性由 `ManeuverTest` 和 `SingularitySweep` 验证。
- 本阶段尚未把 CMG 力矩接入船体横摇闭环，不能据此给出减摇率。

## 6. 下一步

按“Python → MWORKS → 归档图表”的固定流程，下一阶段进入双框架 CMG 与船体横摇的耦合模型：先在 Python 中接入 CMG 力矩与控制律并验证，再在 MWORKS 中复现同工况、对比并归档。
