# 船体横摇—双框架 CMG 耦合模型 MWORKS 互校结果

## 模型与运行

模型：`modelica/CoupledShipCMG.mo`（依赖 `modelica/ShipRoll.mo`、`modelica/CMG.mo`）。

在 Sysplorer 2026b 中同时加载三个包后，运行：

- `CoupledShipCMG.FullScaleRegularWave`（1200 t，H=2 m，T=8 s，120 s）
- `CoupledShipCMG.ScaledRegularWave`（1.2 t 等效缩比，H=2 m，T=8 s，120 s）
- `CoupledShipCMG.FullScaleFreeDecay`（1200 t，初始横摇 5°，60 s）
- `CoupledShipCMG.ScaledFreeDecay`（1.2 t 等效缩比，初始横摇 5°，60 s）

模型检查结果：**0 个错误、0 个警告**，181 个变量/181 个方程（见 `evidence_coupled_model_check.png`）。

注意：Sysplorer 本次会话只保留最近两个结果目录；建议每跑完一个测试台立即把 `C:\Users\lzxn\Documents\MWORKS\Simulation\<模型名>\Result.msr` 复制到 `raw/`。当前 `raw/` 已保存四个结果。

## 目录

```text
raw/        四个 Sysplorer 原始 Result.msr
data/       从 .msr 导出的 CSV（时间 + 9/10 个变量）
figures/    MWORKS vs Python 对比图（300 dpi）
summary.csv / summary.json  误差汇总
evidence_coupled_model_check.png  模型检查 0 错误截图
```

## 复现命令

```powershell
python -m scripts.compare_coupled_mwoks
```

脚本会从 `raw/*.msr` 重新导出 CSV、计算误差并重画对比图。依赖 Python 的 `h5py`、`numpy`、`matplotlib`。

## 误差汇总

Python 基准为 `results/coupled_ship_cmg/data/*.csv`；对比时把 Python 数据线性插值到 MWORKS 输出时刻。角度统一换算为 rad，力矩为 N·m。

| 算例 | max \|Δφ\| (rad) | RMS \|Δφ\| (rad) | max \|Δα\| (rad) | RMS \|Δτ\| (N·m) | max \|Δτ\| (N·m) |
|---|---:|---:|---:|---:|---:|
| 全尺寸规则波 | 1.00×10⁻⁵ | 4.18×10⁻⁶ | 4.87×10⁻³ | 4.66 | 75.5 |
| 缩比规则波 | 3.37×10⁻⁶ | 1.40×10⁻⁶ | 1.42×10⁻³ | 0.34 | 20.7 |
| 全尺寸自由衰减 | 7.62×10⁻⁶ | 2.09×10⁻⁶ | 3.83×10⁻³ | 2.74 | 85.4 |
| 缩比自由衰减 | 1.87×10⁻⁵ | 1.26×10⁻⁶ | 9.76×10⁻³ | 2.78 | 97.6 |

解释：

- 横摇角 φ 在四个算例中均吻合到 `10⁻⁵ rad`（约 0.001°）量级，MWORKS 与 Python 的减摇效果、全尺寸权限不足结论一致。
- α/τ 的最大瞬时差出现在外框速率限幅（±2 rad/s）切换附近：Python 为固定步长扫描 + 线性插值，Sysplorer 为 DASSL 变步长并带事件定位，导致饱和折点附近的控制量时序有细微错位；RMS 力矩差仅为 `0.34~4.66 N·m`（相对 1500 N·m 满量程 < 0.4%）。
- 缩比算例在 20 s 后的吻合更好：缩比规则波 20 s 后 max \|Δτ\| < 0.1 N·m；缩比自由衰减 20 s 后 max \|Δτ\| ≈ 0.001 N·m。

## 图注

| 文件 | 内容 |
|---|---|
| `figures/01_full_regular_phi_tau.png` | 全尺寸规则波：横摇角与 CMG 力矩对比 |
| `figures/02_scaled_regular_phi_tau.png` | 缩比规则波：横摇角与 CMG 力矩对比 |
| `figures/03_scaled_regular_states.png` | 缩比规则波：φ、α、外框角速度、CMG 力矩对比 |
| `figures/04_scaled_free_decay_states.png` | 缩比自由衰减：φ、α、外框角速度、CMG 力矩对比 |
| `figures/05_validation_error_summary.png` | 四个算例的 φ/α/τ 最大绝对误差（对数坐标） |

## 备注

- MWORKS 测试台采用与 Python 相同的四状态模型：`omega_b={omega,0,0}`，CMG 使用 `tau_red[1]`，因此基线是同一模型假设下的互校；不是用完整框架惯量/3D 船体模型替代。
- `tau_red[1]` 未包含 `ω_b×H` 的 x 分量（该分量为零）；完整 `tau_full` 在 CMG 阶段已单独验证。
- 所有结果来自 `DASSL`，模型容差 `1e-7`，输出间隔 `0.02 s`；Python 基准来自 `solve_ivp RK45`。
