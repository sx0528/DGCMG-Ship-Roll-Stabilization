# 双框架 CMG 模型：Python 验证结果与图表

本文件夹由 `scripts/run_cmg_validation.py` 生成，对应 `models/dgcmg.py`、`models/gimbal.py`、`models/flywheel.py`，是后续 MWORKS/Sysplorer 建模的 Python 基准。

本阶段**只验证 CMG 本体**（运动学、角动量、力矩映射、奇异性、工作限位），尚未接入船体横摇模型，也没有控制闭环。

## 1. 关键口径

- 飞轮方案 A：h = 750 N·m·s，J_s = 0.2565 kg·m²，等效 Ω = 2924.0 rad/s = 27,922 r/min。
- CAD 标注 3000 r/min 对应 h ≈ 80.6 N·m·s；即使把全部质量放到轮缘也只有约 161 N·m·s。**这是待修正项，后续飞轮选型/控制闭环前必须提醒用户。**
- 坐标：B 系 x 纵轴（横摇轴）、y 左舷、z 向上；α 外框绕 z，β 内框绕 x，s_B = Rz(α)Rx(β)e_y。
- **横摇控制通道是外框 α**：A_xα = h cosα cosβ；β 主要提供偏航（z 轴）力矩，并缩放横摇控制能力。
- 工作限位：α ∈ [-60°, 60°]，β ∈ [-90°, 90°]，β 软限位 ±85°。

## 2. 主要结果

| 项目 | 数值 |
|---|---:|
| 飞轮自转惯量 J_s | 0.2565 kg·m² |
| 目标角动量 h | 750 N·m·s |
| 等效转速 | 27,922 r/min |
| 与 CAD 3000 r/min 的倍数 | 9.31× |
| β=0° 时奇异值 | 750.0, 750.0 N·m·s |
| β=90° 时秩 | 1 |
| 平稳机动最大 |τ_red| | 271.8 N·m |
| 完整模型与简化模型最大差值 | 0.08 N·m |
| 完整/简化最大相对差值 | 0.0301 % |

## 3. 图表与数据

| 文件 | 用途 |
|---|---|
| `figures/01_flywheel_speed_vs_momentum.png` | 说明 3000 r/min 与目标 h=750 的矛盾，及方案 A 对应转速 |
| `figures/02_roll_authority_map.png` | 横摇控制能力 abs(cosα·cosβ) 随 α、β 的分布；标出软/硬限位 |
| `figures/03_singularity_and_output.png` | 奇异性（β=±90° 降秩）与单位 β̇ 输出力矩 |
| `figures/04_maneuver_reduced_vs_full_torque.png` | 简化模型与完整模型的反作用力矩对比 |
| `figures/05_validation_checks.png` | 解析式/矩阵与有限差分的数值自检 |
| `data/flywheel_speed_momentum.csv` | 图 1 原始数据 |
| `data/torque_map_grid.csv` | α-β 网格上的控制能力、奇异值、秩、力矩映射矩阵 |
| `data/singular_values_vs_beta.csv` | 图 3 奇异值原始数据 |
| `data/maneuver_time_series.csv` | 机动时域数据（角度、角速度、角加速度、简化/完整力矩） |
| `tables/parameters.json` | 全部参数与派生量 |
| `tables/validation_summary.json` / `.csv` | 数值自检误差 |
| `tables/maneuver_summary.json` / `.csv` | 机动验证指标 |

## 4. 复现与验证

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python -m unittest discover -s tests -v
python scripts/run_cmg_validation.py
```

模型约定、公式推导、适用边界见 `docs/cmg_model/CMG建模过程详解.md`。本阶段之后才进入 MWORKS/Sysplorer：按同一套参数和工况建立 CMG 组件，并把这组 Python 结果作为对照基准。