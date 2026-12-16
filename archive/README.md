# 历史资产归档说明

本目录保存“已被替代但仍有溯源价值”的文件，不参与当前主线复现。当前有效交付以
`hardware/3d/`、`results/`、`docs/` 为准。

## 目录

| 目录 | 原位置 | 内容与替代关系 |
|---|---|---|
| `legacy_cad/` | `docs/figures/` | 早期 180 mm 深外框的 `CMG_双框架装配图_A1.*`（DXF/DWG/PDF/BAK）与三视图预览；当前加工图以 `hardware/cad/` 的 CMG-ME-001（320 mm 深外框）为准 |
| `legacy_ship_roll/processed/` | `data/processed/` | 旧版 `simulation_runner.py` 直接输出的横摇 CSV 原始运行结果 |
| `legacy_ship_roll/results_data/` | `results/data/` | 旧版 MWORKS 横摇验证的三个 Sysplorer CSV 导出 |
| `legacy_ship_roll/results_tables/` | `results/tables/` | 旧版横摇统计 JSON |
| `legacy_ship_roll/results_figures/` | `results/figures/` | 旧版横摇 Python/MWORKS 曲线图 |
| `early_blender_demo/` | `visualization/blender/` | 早期 180 mm 深外框 Blender 场景、GLB、MP4 与 3 张渲染图；当前台架三维以 `hardware/3d/` 为准 |

旧路径到新路径的对应关系：

```text
data/processed/*                         -> archive/legacy_ship_roll/processed/*
results/data/*                           -> archive/legacy_ship_roll/results_data/*
results/tables/*                         -> archive/legacy_ship_roll/results_tables/*
results/figures/*                        -> archive/legacy_ship_roll/results_figures/*
docs/figures/CMG_双框架装配图_A1.*        -> archive/legacy_cad/CMG_双框架装配图_A1.*
docs/figures/CMG_双框架机构_三视图_预览.png -> archive/legacy_cad/CMG_双框架机构_三视图_预览.png
visualization/blender/*                  -> archive/early_blender_demo/*
```

当前论文/报告/PPT 请使用 `results/` 下分阶段整理版或 `hardware/3d/`，不要引用本目录旧图旧数据作为最终结果。
