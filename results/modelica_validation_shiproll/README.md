# MWORKS/Sysplorer 横摇模型验收结果

本目录是 `modelica/ShipRoll.mo` 与 Python 基线模型的对比验收包，由
`scripts/compare_shiproll_mwoks.py` 生成。

## 目录

```text
results/modelica_validation_shiproll/
├── figures/
│   ├── 01_free_decay_phi0-5deg_mwoks_vs_python.png
│   ├── 02_regular_wave_H2m_T8s_mwoks_vs_python.png
│   └── 04_resonant_wave_H2m_Tn11p65s_mwoks_vs_python.png
├── tables/
│   └── mwoks_vs_python_summary.csv
└── README.md
```

原始数据与原始窗口截图仍在原位置：

- Sysplorer CSV：`archive/legacy_ship_roll/results_data/FreeDecayTest.csv`、`RegularWaveTest.csv`、`RegularWaveResonantTest.csv`
- Python 基线 CSV：`results/ship_roll_baseline/data/`
- Sysplorer 原始窗口截图：`archive/legacy_ship_roll/results_figures/mwoks_*.png`

## 验收结果

| 工况编号 | 工况 | MWORKS 最大 / 后段最大 | Python 最大 / 后段最大 | 逐点最大误差 | 结论 |
|---|---|---|---:|---:|---|
| 01 | 自由衰减（初始 5°） | 5.000° / 1.666° | 5.000° / 1.666° | 5.5e-5° | PASS |
| 02 | 规则波（H=2 m，T=8 s） | 4.106° / 2.605° | 4.106° / 2.605° | 2.1e-5° | PASS |
| 04 | 近共振（T≈11.647 s） | 12.726° / 12.726° | 12.726° / 12.726° | 7.1e-3° | PASS |

“后段”统一取仿真后 40% 时间窗：自由衰减 36–60 s，规则波 72–120 s，近共振 144–240 s。

## 关键核对项

- 采样点数为 1201 / 2401 / 4801，步长均为 0.05 s。
- `p.T_n = 11.6469405 s`。
- 规则波：波面升高幅值 1.000 m，波浪力矩幅值 555.165 kN·m。
- 近共振：波面升高幅值约 1.000 m，波浪力矩幅值 261.926 kN·m。
- 自由衰减：最大横摇角 5.000°，后段最大 1.666°。

## 说明

- 近共振工况的 Python 基线使用 `T = 11.647 s`，MWORKS 使用精确的 `T_n = 11.6469405 s`，因此存在约 0.0071° 的最大横摇角差和约 170 N·m 的波浪力矩差；属于输入周期取整造成的差异，不是模型错误。
- MWORKS 版只有自由衰减和规则波测试，没有 JONSWAP 不规则波；不规则波仍由 Python 版提供。
- Sysplorer 原始截图 `mwoks_01_free_decay_phi0-5deg.png` 中的 `body.phi` 单位是 rad；CSV 同时包含 `body.phi`（rad）和 `body.phi_deg`（deg），对比图统一使用 `body.phi_deg`。
- 图 2、图 3 已改为分面板叠加图，避免原始截图中波浪力矩把横摇角压成直线的问题。

## 复现

在项目根目录执行：

```powershell
python scripts/compare_shiproll_mwoks.py
```

脚本会重新读取全部 CSV，生成 3 张对比图和 `tables/mwoks_vs_python_summary.csv`。
