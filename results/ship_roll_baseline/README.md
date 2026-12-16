# 初始船舶横摇仿真：结果与图表

本文件夹由 **Python 单自由度船舶横摇基线模型** 导出，对应 `models/ship_roll.py` 与 `simulation/simulation_runner.py`，**不是** MWORKS/Sysplorer 模型的结果。

整理目的：把第一批仿真的原始时序、响应曲线和指标汇总放到一起，方便直接插入研究报告或 PPT。所有算例来自同一组船体参数，未接入 DGCMG 控制力矩。

## 目录

```text
results/ship_roll_baseline/
├── README.md
├── data/       各工况时域数据（CSV，可直接用 Excel/Origin 打开）
├── figures/    各工况响应曲线与汇总对比图（PNG，180–200 dpi）
└── tables/     各工况指标 JSON、汇总 CSV/JSON
```

## 文件清单

| 工况 | 时域数据 | 响应曲线 | 指标摘要 |
|---|---|---|---|
| 01 自由衰减（初始横摇 5°） | `data/01_free_decay_phi0-5deg_timeseries.csv` | `figures/01_free_decay_phi0-5deg_response.png` | `tables/01_free_decay_phi0-5deg_summary.json` |
| 02 规则波（H = 2 m，T = 8 s） | `data/02_regular_wave_H2m_T8s_timeseries.csv` | `figures/02_regular_wave_H2m_T8s_response.png` | `tables/02_regular_wave_H2m_T8s_summary.json` |
| 03 JONSWAP 不规则波（Hs = 2 m，Tp = 8 s，seed = 42） | `data/03_irregular_wave_Hs2m_Tp8s_seed42_timeseries.csv` | `figures/03_irregular_wave_Hs2m_Tp8s_seed42_response.png` | `tables/03_irregular_wave_Hs2m_Tp8s_seed42_summary.json` |
| 04 近共振规则波（H = 2 m，T = 11.647 s ≈ Tn） | `data/04_resonant_wave_H2m_Tn11p65s_timeseries.csv` | `figures/04_resonant_wave_H2m_Tn11p65s_response.png` | `tables/04_resonant_wave_H2m_Tn11p65s_summary.json` |
| 汇总 | — | `figures/05_all_cases_summary.png` | `tables/05_all_cases_summary.csv` |

文件编号与工况一一对应，编号顺序即建议在报告/PPT 中展示的顺序：自由衰减 → 规则波 → 不规则波 → 近共振。

## 主要结果（横摇角，deg）

| 工况 | 全时段最大 | 全程 RMS | 后 40% 时间窗最大 | 后 40% RMS |
|---|---:|---:|---:|---:|
| 01 自由衰减 | 5.000 | 1.940 | 1.666 | 0.986 |
| 02 规则波 H2/T8 | 4.106 | 1.815 | 2.605 | 1.688 |
| 03 不规则波 Hs2/Tp8 | 4.101 | 1.410 | 2.814 | 1.449 |
| 04 近共振 H2/Tn | 12.726 | 7.884 | 12.726 | 8.864 |

> 说明：这里的“后 40% 时间窗”从仿真总时长的 60% 处开始（自由衰减 36–60 s，其余工况 72–120 s，近共振 144–240 s）。它只是统一的后段统计口径；自由衰减并非稳态，报告里建议称为“后段”。

## 共同船体参数

| 参数 | 取值 |
|---|---|
| 船舶质量 m | 1200 t |
| 初稳性高 GM | 1.00 m |
| 横摇惯性半径 k_xx | 5.30 m |
| 附加转动惯量比例 | 0.20 |
| 阻尼比 ζ | 0.050 |
| 固有周期 Tn | 11.647 s |
| 有效转动惯量 I_eff | 4.045e7 kg·m² |
| 恢复刚度 C | 1.177e7 N·m/rad |
| 阻尼系数 B | 2.182e6 N·m·s/rad |
| 模型 | 单自由度线性横摇，SciPy `solve_ivp` RK45 |

## 各图说明

- `figures/01–04_..._response.png`：每个工况一张三联图，从上到下为横摇角、波面升高（自由衰减无此项）、波浪力矩。
- `figures/05_all_cases_summary.png`：四个工况的最大横摇幅值对比柱状图，适合作为总览页或报告中的一张汇总图。
- `data/..._timeseries.csv`：列为 `time_s`、`roll_deg`、`roll_rate_deg_s`、`wave_elevation_m`、`wave_moment_Nm`；自由衰减的波浪列为 0。

## 复现

重新运行四个工况并导出：

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python scripts/export_ship_roll_baseline.py --run
```

只重新整理已有结果（不重跑仿真）：

```powershell
python scripts/export_ship_roll_baseline.py
```

原始运行输出写入 `results/ship_roll_baseline/raw_run/`；本目录整理版与 `archive/legacy_ship_roll/` 中的早期输出内容一致，仅做了统一编号和重命名。
