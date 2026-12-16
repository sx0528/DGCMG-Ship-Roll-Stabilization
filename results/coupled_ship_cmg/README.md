# 船体横摇—双框架 CMG 联合仿真结果（阶段 2）

## 运行

```powershell
python simulation/coupled_runner.py
```

默认 8 个算例，运行约 8 s。输出：

- `data/*.csv`：每个算例的完整时间序列；
- `summary.csv` / `summary.json`：指标汇总和参数；
- `figures/*.png`：300 dpi，可直接放报告/PPT；
- `README.md`：本文件。

模型和公式见 [`docs/coupled_system_model.md`](../../docs/coupled_system_model.md)。

## 核心结果（默认参数）

参数：单台 CMG `h = 750 N·m·s`；PD `kp = 2.0e5 N·m/rad`，`kd = 4.0e5 N·m·s/rad`；外框位置伺服 `τ_α = 0.1 s`，速率限幅 `±2 rad/s`；内框 `β_des = 0`；规则波 `H = 2 m, T = 8 s, r = 0.75`；仿真 120 s，后 40% 为 `t ≥ 72 s`。

| 算例 | 尺度 | CMG | 全时段最大 \|φ\| | 后段最大 \|φ\| | 最大 \|τ_CMG\| | 能量相对残差 |
|---|---|---:|---:|---:|---:|---:|
| 自由衰减 | 全尺寸 1200 t | 关 | 5.000° | 0.647° | 0 | 1.1e-8 |
| 自由衰减 | 全尺寸 1200 t | PD | 5.000° | 0.638° | 1500 N·m | 6.7e-7 |
| 自由衰减 | 缩比 1.2 t 等效 | 关 | 5.000° | 0.647° | 0 | 1.1e-8 |
| 自由衰减 | 缩比 1.2 t 等效 | PD | 5.000° | 0.000113° | 1500 N·m | 6.1e-4 |
| 规则波 | 全尺寸 1200 t | 关 | 4.106° | 2.605° | 0 | 2.8e-5 |
| 规则波 | 全尺寸 1200 t | PD | 4.101° | 2.602° | 1499.3 N·m | 2.8e-5 |
| 规则波 | 缩比 1.2 t 等效 | 关 | 4.106° | 2.605° | 0 | 2.8e-5 |
| 规则波 | 缩比 1.2 t 等效 | PD | 1.128° | 0.805° | 437.2 N·m | 4.2e-4 |

结论：

1. **全尺寸 1200 t 船**：单台 `h=750 N·m·s` 的 CMG 权限不足，规则波后段最大横摇只从 `2.605°` 降到 `2.602°`（约 0.1%），不是控制器符号问题。
2. **1000× 低惯量/复原刚度等效缩比船**：同一 CMG/PD 可将规则波后段最大横摇从 `2.605°` 降到 `0.805°`，削减约 69.1%；自由衰减在 20 s 内基本归零。
3. 外框角被限制在 ±60°；全尺寸算例中约 1.1% 时间处于速率限幅，缩比规则波算例未触发速率限幅（最大外框角速度约 33.5°/s）。
4. 能量关系 `ΔE = ∫(P_damping + P_CMG + P_wave)dt` 在全部算例中闭合；残差相对量级 `1e-8 ~ 7e-4`，主要来自限幅折点处的数值积分误差。

## 图注

| 文件 | 内容 |
|---|---|
| `figures/01_free_decay_full_scale.png` | 全尺寸船自由衰减，CMG 关/PD 开（两条曲线几乎重合） |
| `figures/02_free_decay_scaled.png` | 缩比船自由衰减，CMG 关/PD 开 |
| `figures/03_energy_balance_free_decay_scaled.png` | 缩比船自由衰减机械能，以及 `ΔE` 与 `∫P dt` 的能量平衡校核 |
| `figures/04_regular_full_scale.png` | 全尺寸船规则波，CMG 关/PD 开（权限受限） |
| `figures/05_regular_scaled.png` | 缩比船规则波，CMG 关/PD 开 |
| `figures/06_scaled_control_states.png` | 缩比船规则波闭环控制量：φ、α/α_des、外框/内框角速度、CMG 力矩 |
| `figures/07_summary_bars.png` | 四个规则波算例最大/后段横摇幅值对比 |

## 数据字典（`data/*.csv`）

| 列 | 含义 | 单位 |
|---|---|---|
| `time_s` | 时间 | s |
| `phi_deg` | 横摇角 | deg |
| `phi_dot_deg_s` | 横摇角速度 | deg/s |
| `alpha_deg` | 外框角 | deg |
| `beta_deg` | 内框角 | deg |
| `alpha_des_deg` | 外框期望角（控制器） | deg |
| `alpha_dot_deg_s` | 外框角速度指令/状态 | deg/s |
| `beta_dot_deg_s` | 内框角速度指令/状态 | deg/s |
| `torque_cmg_Nm` | CMG 对船体横摇反作用力矩 | N·m |
| `wave_moment_Nm` | 波浪横摇激励力矩 | N·m |
| `energy_J` | 船体横摇机械能 `0.5 I p² + 0.5 C φ²` | J |
| `power_damping_W` | 阻尼功率 `-B p²` | W |
| `power_cmg_W` | CMG 功率 `τ_x p` | W |
| `power_wave_W` | 波浪功率 `M_wave p` | W |
| `saturated_alpha` | 外框速率指令是否限幅 | 0/1 |
| `saturated_beta` | 内框速率指令是否限幅 | 0/1 |

## 自检

```powershell
python -m unittest discover -s tests -v
```

- 23 个测试全部通过（原有 14 个 + 新增 9 个耦合/能量测试）。
- 符号：`cmg_roll_torque` 与 `DualFrameCMG.torque_reduced(...)[0]` 逐点一致；`α̇>0` 在零姿态产生 `+x` 力矩；`β̇` 在 `α=β=0` 不产生横摇力矩。
- 能量：自由衰减关闭/开 PD、规则波开 PD 均通过能量积分闭合检查；自由衰减关闭时机械能单调下降。
- 限幅：缩比算例的外框角 ≤60°、框架角速度 ≤2 rad/s。

## 重要备注

- “缩比”是把 `mass` 乘 `1e-3`，使 `I_eff`、`C`、`B` 同步缩小 `1e-3`，保持 `GM/k_xx/ζ/T_n` 不变；不是几何相似船模，不能拿它直接换算实船`h`需求。
- 本阶段四状态模型采用转子主导 CMG 模型；框架惯量、电机带宽和飞轮转速波动是后续扩展项。与前一阶段 CMG 完整模型相比，框架惯量对横摇力矩的贡献很小。
- 全尺寸 1200 t 算例暴露的是**单台 CMG 权限量级不足**；后续需在方案层面选择增大 `h`/多台阵列/缩比实验台，不能用调增益掩盖。
