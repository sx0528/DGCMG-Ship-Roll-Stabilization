# 双框架 CMG 建模过程详解（阶段 1：CMG 本体）

## 1. 本阶段要解决什么

本阶段只做 **CMG 本体** 的 Python 建模与验证，不接入船体横摇模型，也不做控制闭环。
目标是先把坐标轴、角动量、输出力矩、奇异性和工作限位讲清楚，并给出可重复的
Python 基准；确认无误后，再按同一套参数和工况进入 MWORKS/Sysplorer 建模。

交付内容包括：

- 飞轮、框架、CMG 三个 Python 模块；
- 14 项单元测试（原横摇 4 项 + CMG 10 项）；
- 5 张报告/PPT 用图、原始 CSV、参数/验证/机动汇总表；
- 本文档和 `results/cmg_model/README.md`。

## 2. 参数口径与 CAD 不一致项

飞轮按 **方案 A** 取目标自转角动量

```text
h = 750 N·m·s
```

CAD 给出的飞轮尺寸为 φ300×40 mm、质量约 22.8 kg。按实心圆盘估算自转惯量

```text
J_s = 0.5 * m * R^2 = 0.5 * 22.8 * 0.15^2 = 0.2565 kg·m^2
```

于是所需等效自转速度为

```text
Omega = h / J_s = 750 / 0.2565 = 2923.9766 rad/s
rpm   = Omega * 60 / (2*pi) = 27,921.9 r/min
```

这与 CAD 标注的 3000 r/min **不一致**：

```text
h_CAD = J_s * 3000 * 2*pi/60 = 80.58 N·m·s
```

即使把 22.8 kg 全部放到轮缘（J=mR²=0.5130 kg·m²），3000 r/min 也只有约
161.2 N·m·s，仍远小于 750 N·m·s。因此：

1. 本阶段模型按方案 A 使用 h=750 N·m·s、Ω=27,921.9 r/min；
2. CAD 的 3000 r/min 作为待修正项，**不参与计算**；
3. 在后续飞轮选型、电机选型或控制闭环之前，必须提醒用户修正该标注/选型。

飞轮横向惯量（按实心圆柱）为

```text
J_t = 0.25*m*R^2 + m*t^2/12 = 0.13129 kg·m^2
```

## 3. 坐标系与轴的选择

采用右手坐标系：

| 坐标系 | 定义 |
|---|---|
| B（船体/基座） | x 沿船体纵轴，也是横摇轴；y 指向左舷；z 向上 |
| O（外框） | 由 B 绕 z 轴转 α 得到 |
| I（内框） | 由 O 绕 x 轴转 β 得到 |

旋转矩阵：

```text
R_BO = Rz(α)
R_OI = Rx(β)
R_BI = Rz(α) Rx(β)
```

飞轮自转轴取内框 y 轴，在 B 系中的方向：

```text
s_B = R_BI * e_y
```

**为什么这样选：** CAD 中飞轮自转轴沿内框 y 向，外框轴线竖直（z 向），内框
轴线横向（x 向）。按右手系，B 系 x 取船体纵轴/横摇轴，恰好让“横摇力矩”对应
τ_x；y 取左舷，z 向上，与 CAD 的 z 向竖轴一致。α 是外框绕 z 的转角，β 是内框
绕 x 的转角。

**横摇控制通道是外框 α：** 在 α=β=0 附近，外框角速度 α̇ 使 s_B 在 x-y 平面
内转动，产生 x 轴（横摇）力矩；内框角速度 β̇ 主要产生 z 轴（偏航）力矩，
同时 β 会通过 cosβ 缩放横摇控制能力。后面做控制器时，应把“横摇控制量”映射到
α（或 α 与 β 的协调分配），不能把 β 当成单框架模型里的那一个 δ 直接套用。

## 4. 运动学

外框、内框和转子的绝对角速度（不含转子自转 Ω），都表示在 B 系：

```text
ω_b   = 船体角速度（本阶段可置 0）
ω_o   = ω_b + α̇ e_z
ω_i   = ω_o + β̇ x_O,   x_O = R_BO e_x
ω_s   = ω_i + Ω s_B
```

对应的角动量：

```text
H = M_o ω_o + M_i ω_i + M_r ω_s
```

其中

```text
M_o = R_BO I_o R_BO^T
M_i = R_BI I_i R_BI^T
M_r = R_BI I_r R_BI^T
I_r = diag(J_t, J_s, J_t)
```

`I_o`、`I_i` 是按 CAD 外形和质量估算的框架惯量（外框约
diag(0.060, 0.120, 0.100)，内框约 diag(0.040, 0.050, 0.050) kg·m²），
**不是 CAD 质量属性的精确结果**，后续拿到质量属性后应替换。

## 5. 输出力矩

CMG 对船体的反作用力矩：

```text
τ = -(dH/dt + ω_b × H)
```

### 5.1 控制用简化模型

只保留飞轮自转角动量 `h s_B`，忽略框架惯量：

```text
τ_red = -h [ α̇ (e_z × s_B) + β̇ (x_O × s_B) ] - ω_b × (h s_B)
```

写成矩阵形式：

```text
τ_red = A(α, β) [α̇, β̇]^T - ω_b × (h s_B)
A(α, β) = -h [ e_z × s_B,  x_O × s_B ]   (3×2)
```

在零位形 α=β=0：

```text
A(0,0) = 750 * [[1, 0],
                [0, 0],
                [0,-1]]  N·m·s
```

即 α̇ 产生 x 轴（横摇）力矩，β̇ 产生 -z 轴（偏航）力矩。

### 5.2 完整角动量模型

`DualFrameCMG.reaction_torque(..., include_frames=True)` 在 H 中计入飞轮横向惯量、
内框惯量和外框惯量，并对 `M_o`、`M_i`、`M_r`、`ω_o`、`ω_i`、`ω_s` 求解析时间导数。
该模型用于评估“忽略框架惯量”的误差；控制设计仍以简化模型为主。

## 6. 奇异性和工作包线

对 A(α,β) 做奇异值分解，两个奇异值有解析结果：

```text
σ1 = h
σ2 = h |cosβ|
```

因此：

- β=0° 时 σ1=σ2=750 N·m·s，满秩；
- β=±90° 时 σ2=0，A 降为秩 1，是奇异位形；
- 横摇方向系数 `A_xα = h cosα cosβ`，归一化为 `|cosα cosβ|`；
- α 只改变力矩矢量在 x-y 平面的方向，不改变给定 [α̇,β̇] 的力矩幅值；
  力矩幅值随 β 增大而下降，β=±90° 时横摇能力为 0。

参数中的工作限位：

| 项目 | 取值 | 性质 |
|---|---:|---|
| α 范围 | -60° … +60° | CAD/方案限位 |
| β 机械范围 | -90° … +90° | CAD/方案限位 |
| β 软限位 | ±85° | 本阶段分析用奇异性裕度，不是 CAD 指标 |
| β 横摇推荐工作区 | 约 ±60° 内 | 工程建议：cosβ 不低于 0.5 |
| α̇、β̇ 软限位 | 默认不设 | 待电机选型；P2 中 2.35 rad/s 仅作后续对照参考 |

> 注意：±85° 只能保证“不精确落在奇异点”，此时横摇能力只剩 8.7%。
> 如果以横摇减摇为主，β 应控制在 0° 附近；β 更适合做偏航/冗余通道或
> 奇异规避，而不是取代 α 作为横摇主控制量。

## 7. Python 实现

| 文件 | 内容 |
|---|---|
| `models/flywheel.py` | `FlywheelParameters`：飞轮惯量、h、Ω、rpm、CAD 对照值 |
| `models/gimbal.py` | `rot_x/rot_z`、`rotation_matrices`、`gimbal_kinematics`、`flywheel_axis` |
| `models/dgcmg.py` | `CMGParameters`、`DualFrameCMG`：角动量、力矩映射、反作用力矩、奇异值、限位检查 |
| `tests/test_cmg.py` | 10 项 CMG 自检：几何/角动量/力矩映射/有限差分/奇异值/限位 |
| `scripts/run_cmg_validation.py` | 导出全部 CSV、图、JSON 和 README |

常用入口：

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python -m unittest discover -s tests -v
python scripts/run_cmg_validation.py
```

`DualFrameCMG` 主要方法：

- `torque_map(alpha, beta)`：控制用 3×2 映射 A；
- `torque_reduced(alpha, beta, alpha_dot, beta_dot, omega_b)`：简化反作用力矩；
- `reaction_torque(..., include_frames=True)`：完整反作用力矩；
- `angular_momentum(..., include_frames=True)`：总角动量；
- `singular_values`、`rank`、`roll_authority`、`normalized_roll_authority`；
- `limit_check`：机械限位、软限位、奇异裕度、秩、控制能力检查。

## 8. 数值验证结果

### 8.1 运动学/几何

- 旋转矩阵正交性误差：2.22e-16；
- `R_BI = R_BO R_OI` 误差 < 1e-12；
- 飞轮轴、外框轴与旋转矩阵结果一致；
- 角速度合成关系误差 < 1e-12。

### 8.2 力矩映射

- `torque_map` 两列与简化模型 α̇=1/β̇=1 的结果一致（误差 0）；
- 完整模型反作用力矩与中心差分最大误差：1.64e-7 N·m；
- 简化模型反作用力矩与中心差分最大误差：6.11e-8 N·m；
- 奇异值解析式最大误差：2.27e-13 N·m·s；
- β=0°：σ=[750,750]，rank=2；β=90°：rank=1，横摇系数=0。

### 8.3 平滑摆角机动

输入：α：0→45°→0，β：0→30°→0，持续时间 8 s，首尾角速度为 0，
船体角速度为 0，飞轮 Ω 恒定。结果：

| 指标 | 数值 |
|---|---:|
| 最大 |τ_red| | 271.78 N·m |
| 最大 |τ_full| | 271.78 N·m |
| 最大 |τ_full-τ_red| | 0.0817 N·m |
| 相对最大简化力矩 | 0.030% |
| 最大自转角动量幅值 | 750 N·m·s |

这说明在本阶段估算的框架惯量下，忽略框架惯量对主力矩的影响很小；但完整模型
仍是后续与 MWORKS 互校的基准。

## 9. 结果文件

见 `results/cmg_model/README.md`。建议报告/PPT 使用顺序：

1. `figures/01_flywheel_speed_vs_momentum.png`：说明 h=750 与 3000 r/min 的矛盾；
2. `figures/02_roll_authority_map.png`：横摇控制能力与 β 的缩放关系；
3. `figures/03_singularity_and_output.png`：奇异性与示例位形的力矩映射矩阵；
4. `figures/04_maneuver_reduced_vs_full_torque.png`：简化/完整模型对比；
5. `figures/05_validation_checks.png`：数值自检误差。

## 10. 与 MWORKS/Sysplorer 的衔接（已完成互校）

本阶段已按相同参数和工况在 MWORKS/Sysplorer 中建立并运行 `modelica/CMG.mo`：

- 飞轮角动量常量/组件（h=750 N·m·s，由 J_s、ω_spin 计算）；
- 外框 α 与内框 β 的运动学、力矩映射与完整/简化反作用力矩；
- 三个测试台：`ManeuverTest`、`ZeroPoseTest`、`SingularitySweep`；
- 与 Python 同工况对比：最大绝对误差约 4.0e-9，最大相对误差约 5.3e-12，
  处于 CSV 12 位有效数字输出的舍入量级。

详细结果、图表和复现步骤见
`docs/cmg_model/MWORKS建模验证.md` 与
`results/modelica_validation_cmg/README.md`。

**流程约束：** 每个阶段都先在 Python 验证，通过后再去 MWORKS 建模并用同工况
互校；阶段结束保存原始 CSV、汇总表、300 dpi 图到 `results/<阶段名>/`。
这样做是为了让后续报告和 PPT 能直接取用，而不是回头补图。

## 11. 局限与待办

1. `I_o`、`I_i` 是按 CAD 外形估算的惯量，需用 CAD 质量属性替换；
2. 飞轮按实心圆盘估算，实际轮缘/轮毂结构需更新 J_s；
3. 未考虑轴承摩擦、电机力矩饱和、框架柔性和动平衡；
4. α̇、β̇、α̈、β̈ 的电机能力未选型，默认速度限值为空；
5. 尚未接入船体横摇和控制器，不能直接给出减摇率；
6. CAD 3000 r/min 与 h=750 的不一致必须在飞轮选型/闭环前修正。
