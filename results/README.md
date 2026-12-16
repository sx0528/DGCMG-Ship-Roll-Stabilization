# 结果目录总览

当前有效的阶段结果按“阶段”分目录；每个目录保留 `README.md`、`data/`、`figures/`，需要时再有 `tables/`、`raw/` 或 `python_data/`。

| 目录 | 内容 | 用途 |
|---|---|---|
| `ship_roll_baseline/` | 4 个横摇标准工况 + 汇总图 | 第一版基准、报告/PPT 曲线 |
| `cmg_model/` | 双框架 CMG 本体 16 个文件 | CMG 参数、力矩映射、奇异性和数值自检 |
| `coupled_ship_cmg/` | 船-CMG 8 工况 | 耦合方程、尺度效应和能量验证 |
| `coupled_control/` | PID/LQR 12 工况 | 控制、力矩分配、约束和能量 |
| `fault_tolerant/` | 9 工况 + 诊断 JSON | 故障诊断/容错运行/性能 |
| `innovation_study/` | 频率、h、Js、初始角、奇异网格、控制器 | 创新专题参数规律与 MPC/奇异规避 |
| `modelica_validation_*/` | 各阶段 MWORKS/Sysplorer 互校 | 模型可信度证据；`raw/` 为原始 `.msr` |
| `electrical_system/` | 3 张电气计算图 | 功率/保护/上电时序 |
| `mechanical_design/` | 3 张机械计算图 | 飞轮/电机/质量预算 |
| `simulation_analysis/` | 3 张横向汇总图 + 2 张表 | 《仿真实验报告》引用 |

历史资产已移到 `archive/`（旧版 180 mm 深外框 CAD、旧版 Blender 演示、旧版横摇输出），不再作为当前结果引用。

完整到文件级别的用途见 [`docs/project_file_index.md`](../docs/project_file_index.md)。

