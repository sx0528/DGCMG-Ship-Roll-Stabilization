# 项目文件索引（逐目录/逐文件说明）

> 本文由 `scripts/generate_file_index.py` 自动生成，记录当前仓库中 **414 个文件、82 个目录** 的位置与用途。
> 目录整理日期：2026-12-17；报告/图表/数据口径见 `README.md` 和 `results/*/README.md`。

## 0. 使用说明

- 当前主线复现、报告、PPT 只使用 `results/`、`hardware/`、`docs/` 中带阶段 README 的当前版本；
- `archive/` 只保存被替代的历史资产，不作为最终结果引用；
- 本文件出现 `docs/figures/` 时，仅因为 WPS 仍占用原始方案副本，关闭 WPS 后该目录会被清理；
- 表内“作用”列说明每个文件是什么；生成命令/复现命令见 `README.md` 和对应阶段 README。

## 1. 根目录

| 入口 | 作用 |
|---|---|
| `README.md` | 项目总入口、阶段结果、运行命令、报告索引 |
| `LICENSE` | MIT License |
| `.gitignore` | Git 忽略规则 |
| `docs/` | 全部报告、阶段说明、模板、原始方案和归档说明 |
| `models/` | Python 物理模型 |
| `controllers/` | PID/LQR/力矩分配/伺服控制器 |
| `simulation/` | 波浪、运行器、控制/故障/创新/调试算法 |
| `modelica/` | MWORKS/Sysplorer Modelica 包 |
| `results/` | 当前有效分阶段结果（数据/表/图/README） |
| `hardware/` | 机械/电气/三维硬件交付包 |
| `scripts/` | 复现、生成、对比、索引脚本 |
| `tests/` | 51 项自动化测试 |
| `visualization/` | Python 绘图模块 |
| `archive/` | 被替代的历史资产（不参与主线复现） |

## 2. 全目录清单（先看每个文件夹是做什么的）

| 目录 | 作用 |
|---|---|
| `archive/` | 已被替代但保留溯源价值的历史资产；不参与当前主线复现，详见 archive/README.md。 |
| `archive/early_blender_demo/` | 旧版 Blender 演示（180 mm 深外框）；当前三维以 hardware/3d/ 为准。 |
| `archive/early_blender_demo/renders/` | 旧版 Blender 演示的 MP4 与 3 张静帧。 |
| `archive/legacy_cad/` | 旧版 180 mm 深外框装配图、三视图预览和备份。 |
| `archive/legacy_ship_roll/` | 旧版横摇脚本/早期 MWORKS 验证的原始输出。 |
| `archive/legacy_ship_roll/processed/` | 旧版 simulation_runner 直接输出的横摇时域 CSV。 |
| `archive/legacy_ship_roll/results_data/` | 旧版 MWORKS 横摇验证导出的 3 个 Sysplorer CSV。 |
| `archive/legacy_ship_roll/results_figures/` | 旧版横摇 Python/MWORKS 曲线图。 |
| `archive/legacy_ship_roll/results_tables/` | 旧版横摇汇总 JSON。 |
| `controllers/` | 控制算法：PID、LQR、单台双框架 CMG 力矩分配、外框位置伺服。 |
| `docs/` | 项目文档与报告入口；按大赛模板撰写的全项目报告和阶段说明。 |
| `docs/cmg_model/` | 阶段 1 CMG 建模过程与 MWORKS 互校说明。 |
| `docs/figures/` | 仅保留被 WPS 占用的研究方案副本（清理中）；正式方案见 docs/reference/。 |
| `docs/reference/` | 用户提供的原始研究方案与说明。 |
| `docs/templates/` | 大赛报告模板与模板说明。 |
| `hardware/` | 机械与电控硬件交付包（台架配置）。 |
| `hardware/3d/` | 当前台架三维模型（Blender .blend/.glb、渲染图、动画、重建脚本）。 |
| `hardware/3d/renders/` | 当前三张 1600×900 报告/PPT 用渲染图。 |
| `hardware/bom/` | 机械 BOM（21 项，CSV/XLSX）。 |
| `hardware/cad/` | CMG-ME-001 机械装配图与零件图（A1/A3；DWG/DXF/PDF/PNG/SVG）。 |
| `hardware/electrical/` | 电控方案：功率预算、保护配合、BOM、IO/线缆表、6 张 A2 原理图。 |
| `hardware/electrical/schematics/` | 6 张 A2 方案级电气原理图（SVG/PNG/PDF）与绘制规格。 |
| `hardware/mech/` | 机械选型、强度/质量/转速计算与设计汇总。 |
| `modelica/` | MWORKS Sysplorer 2026b 的 Modelica 模型包及运行说明。 |
| `models/` | Python 物理模型：船舶横摇、飞轮、框架、双框架 CMG、耦合与受控耦合。 |
| `results/` | 当前有效的分阶段结果（原始/导出数据、汇总表、300 dpi 图、阶段 README）。 |
| `results/cmg_model/` | 阶段 1：双框架 CMG 本体 Python 验证（16 个文件）。 |
| `results/cmg_model/data/` | CMG 验证的 CSV 数值数据。 |
| `results/cmg_model/figures/` | CMG 验证的 5 张报告级图表。 |
| `results/cmg_model/tables/` | CMG 参数、机动汇总、奇异值与数值自检 JSON/CSV。 |
| `results/coupled_control/` | 阶段 3：PID/LQR 与力矩分配、约束、能量验证（22 个文件）。 |
| `results/coupled_control/data/` | 12 个控制工况的 120 s 时域 CSV。 |
| `results/coupled_control/figures/` | 控制对比、约束曲线与能量平衡图。 |
| `results/coupled_ship_cmg/` | 阶段 2：船-CMG 四状态耦合与尺度效应（18 个文件）。 |
| `results/coupled_ship_cmg/data/` | 8 个耦合工况的时域 CSV。 |
| `results/coupled_ship_cmg/figures/` | 自由衰减/规则波、控制状态、能量平衡与汇总图。 |
| `results/electrical_system/` | 电气计算图表（由 scripts/electrical_design.py 生成）。 |
| `results/electrical_system/figures/` | 功率预算、保护配合、上电时序 3 张图。 |
| `results/fault_tolerant/` | 阶段 6：故障诊断、容错运行与性能对比（28 个文件）。 |
| `results/fault_tolerant/data/` | 9 个工况的时域 CSV 与诊断 JSON。 |
| `results/fault_tolerant/figures/` | 故障对比、健康残差、性能、模式与检测时间图。 |
| `results/innovation_study/` | 创新研究：频率/飞轮/初始角/奇异性/MPC（18 个文件）。 |
| `results/innovation_study/data/` | 频率、h、Js、初始角、奇异网格与控制器对比数据。 |
| `results/innovation_study/figures/` | 创新研究 5 张报告级图表。 |
| `results/mechanical_design/` | 机械计算图表（由 scripts/mechanical_design.py 生成）。 |
| `results/mechanical_design/figures/` | 飞轮转速-角动量、电机裕量、质量预算 3 张图。 |
| `results/modelica_validation_cmg/` | 阶段 1 MWORKS/Sysplorer 与 Python 的 CMG 互校结果。 |
| `results/modelica_validation_cmg/data/` | 3 个 CMG 测试台的 Sysplorer 导出 CSV。 |
| `results/modelica_validation_cmg/figures/` | CMG 力矩、角动量、误差、奇异与零姿态对比图。 |
| `results/modelica_validation_cmg/raw/` | Sysplorer 原始 Result.msr（HDF5 兼容）。 |
| `results/modelica_validation_cmg/tables/` | CMG 互校误差汇总。 |
| `results/modelica_validation_control/` | 阶段 3 MWORKS 控制互校（8 个测试台）。 |
| `results/modelica_validation_control/data/` | Sysplorer 导出的 8 个控制测试台 CSV。 |
| `results/modelica_validation_control/figures/` | PID/LQR、自由衰减与误差汇总对比图。 |
| `results/modelica_validation_control/raw/` | Sysplorer 原始 Result.msr（8 个）。 |
| `results/modelica_validation_coupled/` | 阶段 2 MWORKS 耦合互校（4 个测试台）。 |
| `results/modelica_validation_coupled/data/` | Sysplorer 导出的 4 个耦合测试台 CSV。 |
| `results/modelica_validation_coupled/figures/` | 耦合横摇、框架状态、角动量与误差图。 |
| `results/modelica_validation_coupled/raw/` | Sysplorer 原始 Result.msr（4 个）。 |
| `results/modelica_validation_fault/` | 阶段 6 MWORKS 故障/容错互校（8 个测试台）。 |
| `results/modelica_validation_fault/data/` | Sysplorer 导出的 8 个故障测试台 CSV。 |
| `results/modelica_validation_fault/figures/` | 故障工况 MWORKS vs Python 对比图。 |
| `results/modelica_validation_fault/raw/` | Sysplorer 原始 Result.msr（8 个）。 |
| `results/modelica_validation_innovation/` | 阶段 7 MWORKS 创新代表工况互校（T=12 s、h=500、β0=90°）。 |
| `results/modelica_validation_innovation/data/` | Sysplorer 导出的 3 个代表测试台 CSV。 |
| `results/modelica_validation_innovation/figures/` | 3 个代表工况对比图。 |
| `results/modelica_validation_innovation/python_data/` | 与上述 3 个工况一一对应的 Python 基准 CSV。 |
| `results/modelica_validation_innovation/raw/` | Sysplorer 原始 Result.msr（3 个）。 |
| `results/modelica_validation_shiproll/` | 初版 MWORKS 横摇互校（自由衰减/规则波/共振）。 |
| `results/modelica_validation_shiproll/figures/` | 3 张 MWORKS vs Python 横摇对比图。 |
| `results/modelica_validation_shiproll/tables/` | MWORKS 横摇互校误差 CSV。 |
| `results/ship_roll_baseline/` | 横摇基准（4 个标准工况 + 汇总；报告/PPT 使用版）。 |
| `results/ship_roll_baseline/data/` | 编号 01–04 的时域 CSV。 |
| `results/ship_roll_baseline/figures/` | 编号 01–04 的响应曲线与 05 汇总柱状图。 |
| `results/ship_roll_baseline/tables/` | 各工况摘要 JSON 与 05 全工况汇总表。 |
| `results/simulation_analysis/` | 全项目仿真分析汇总（全尺寸/缩比/故障/互校）。 |
| `results/simulation_analysis/figures/` | 3 张汇总图（控制/故障/MWORKS 误差包络）。 |
| `results/simulation_analysis/tables/` | 实验矩阵与 MWORKS 验证汇总表。 |
| `scripts/` | 可复现实验、生成图表/图纸/报告、MWORKS 对比与文件索引脚本。 |
| `simulation/` | 仿真运行器、参数、波浪模型、控制/故障/创新/调试算法。 |
| `tests/` | pytest/unittest 自动化测试（51 项）。 |
| `visualization/` | Python 绘图模块（横摇、耦合、控制响应）。 |

## 3. 逐文件清单

> 每个文件按所在目录分组；“类型/大小”为当前文件大小，用于判断是否为完整数据/图/文档。

### 3.1 `docs/`

项目文档与报告入口；按大赛模板撰写的全项目报告和阶段说明。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `docs/basic_control.md` | 10.3 KB | 阶段 3 控制设计说明：PID/LQR/MPC、力矩分配、约束、能量与 MWORKS 互校。 |
| `docs/coupled_system_model.md` | 10.6 KB | 阶段 2 船-CMG 耦合方程、符号/能量验证、结果与局限。 |
| `docs/electrical_system.md` | 9.5 KB | 阶段 5 电控方案：主控、驱动、电源、安全、BOM 与原理图。 |
| `docs/fault_tolerant_control.md` | 8.4 KB | 阶段 6 故障诊断/容错设计、阈值、性能与边界。 |
| `docs/final_verification_report.docx` | 42.4 KB | 阶段 6 最终验证报告 Word 版。 |
| `docs/final_verification_report.md` | 9.3 KB | 阶段 6 最终验证报告 Markdown：全项目验证结论与边界。 |
| `docs/innovation_study.docx` | 2.28 MB | 阶段 7 创新研究专题报告 Word 版。 |
| `docs/innovation_study.md` | 12.7 KB | 阶段 7 创新研究专题报告 Markdown（频率、飞轮、初始角、奇异性、MPC）。 |
| `docs/mechanical_design.md` | 10.2 KB | 阶段 4 机械设计：飞轮、双框架、轴承、电机、BOM、图纸与强度/质量口径。 |
| `docs/project_file_index.docx` | 67.7 KB | 项目文件索引 Word 版：按 Markdown 索引排版的目录表、文件表和用途说明（由 scripts/generate_file_index_docx.py 生成）。 |
| `docs/project_file_index.md` | 82.3 KB | 本文件：逐目录、逐文件说明全项目结构与用途（由 scripts/generate_file_index.py 生成）。 |
| `docs/simulation_experiment_report.docx` | 3.21 MB | 全项目仿真分析报告 Word 版（252 段、11 表、10 图、带标题层级）。 |
| `docs/simulation_experiment_report.md` | 29.7 KB | 全项目仿真分析报告 Markdown（按大赛模板，含 10 张附图源）。 |
| `docs/~$mulation_experiment_report.docx` | 0.2 KB | 项目文档：~$mulation_experiment_report.docx。 |

#### `docs/cmg_model/`

阶段 1 CMG 建模过程与 MWORKS 互校说明。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `docs/cmg_model/CMG建模过程详解.md` | 9.9 KB | CMG 本体建模过程、方程/符号、组件实现与验证步骤。 |
| `docs/cmg_model/MWORKS建模验证.md` | 6.0 KB | CMG 的 MWORKS/Sysplorer 建模与 Python 互校说明。 |

#### `docs/figures/`

仅保留被 WPS 占用的研究方案副本（清理中）；正式方案见 docs/reference/。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `docs/figures/双框架CMG船舶减摇完整研究方案.docx` | 55.9 KB | 与 docs/reference/ 重复的研究方案副本；WPS 关闭后可删除该目录。 |

#### `docs/reference/`

用户提供的原始研究方案与说明。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `docs/reference/README.md` | 0.3 KB | 原始研究方案说明与来源。 |
| `docs/reference/双框架CMG船舶减摇完整研究方案.docx` | 55.9 KB | 用户提供的原始研究方案（各阶段任务与参数口径依据）。 |

#### `docs/templates/`

大赛报告模板与模板说明。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `docs/templates/README.md` | 0.3 KB | 大赛报告模板的来源与用途说明。 |
| `docs/templates/competition_report_template.docx` | 48.0 KB | 大赛《仿真分析报告》官方模板（下载自用户提供文件，仅作格式参考）。 |

### 3.2 `models/`

Python 物理模型：船舶横摇、飞轮、框架、双框架 CMG、耦合与受控耦合。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `models/__init__.py` | 0.0 KB | models 包标记。 |
| `models/cmg.py` | 0.3 KB | CMG 公开兼容入口，转发 dgcmg 的实现。 |
| `models/controlled_coupled.py` | 7.6 KB | 六状态受控耦合方程（含累计功），供 PID/LQR/MPC 控制。 |
| `models/coupled_system.py` | 6.9 KB | 四状态船-CMG 耦合 ODE、横摇力矩、能量项与 1:1000 缩比参数。 |
| `models/dgcmg.py` | 13.8 KB | 双框架 CMG 角动量、力矩映射、反作用力矩与限位。 |
| `models/flywheel.py` | 2.8 KB | 飞轮参数、转动惯量 Js/Jt、角动量与转速换算。 |
| `models/gimbal.py` | 2.5 KB | 框架旋转矩阵、坐标轴、运动学。 |
| `models/ship_roll.py` | 2.5 KB | 1-DOF 船舶横摇 ODE 右端项与 solve_ivp 封装。 |

### 3.3 `controllers/`

控制算法：PID、LQR、单台双框架 CMG 力矩分配、外框位置伺服。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `controllers/__init__.py` | 0.4 KB | controllers 包标记。 |
| `controllers/allocator.py` | 4.2 KB | 单台双框架 CMG 的力矩分配、角度/速率/奇异约束。 |
| `controllers/gimbal_pd.py` | 3.0 KB | 外框位置伺服 + 内框回零 + 速率/角度限幅控制器。 |
| `controllers/lqr.py` | 2.6 KB | LQR 增益求解与状态反馈控制器。 |
| `controllers/pid.py` | 1.6 KB | 带抗积分饱和的 PID 力矩控制器。 |

### 3.4 `simulation/`

仿真运行器、参数、波浪模型、控制/故障/创新/调试算法。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `simulation/__init__.py` | 0.1 KB | simulation 包标记。 |
| `simulation/commissioning.py` | 19.9 KB | 整机调试台架模型与控制（4 类调试+联合仿真）。 |
| `simulation/control_runner.py` | 11.8 KB | PID/LQR/MPC 控制 12 工况批量运行器。 |
| `simulation/coupled_runner.py` | 14.4 KB | 船-CMG 耦合 8 工况批量运行器（CSV/JSON/图）。 |
| `simulation/fault_tolerant.py` | 24.8 KB | 故障注入、残差诊断、FTT 模式机与容错控制器。 |
| `simulation/fault_tolerant_runner.py` | 12.0 KB | 健康/外框卡滞/传感器冻结/飞轮退化 8 工况运行器。 |
| `simulation/innovation.py` | 8.7 KB | 奇异感知分配器与有限时域 MPC 等创新算法。 |
| `simulation/parameters.py` | 3.5 KB | 船体参数 dataclass、固有周期/阻尼/有效惯量计算。 |
| `simulation/simulation_runner.py` | 11.9 KB | 第一版横摇命令行仿真入口（写 raw_run 与整理版）。 |
| `simulation/wave_disturbance.py` | 6.5 KB | 规则波、JONSWAP 不规则波、波面升高与波浪力矩。 |

### 3.5 `modelica/`

MWORKS Sysplorer 2026b 的 Modelica 模型包及运行说明。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `modelica/CMG.mo` | 10.3 KB | 双框架 CMG 本体包（机动/零姿态/奇异扫描测试台）。 |
| `modelica/CMGFaultTolerant.mo` | 6.8 KB | 故障诊断/容错 FTT 包（8 个互校测试台）。 |
| `modelica/CMGInnovationStudy.mo` | 9.9 KB | 创新代表工况包（T=12 s、h=500、β0=90° 3 个互校测试台）。 |
| `modelica/CoupledShipCMG.mo` | 7.4 KB | 船-CMG 耦合包（4 个互校测试台）。 |
| `modelica/CoupledShipCMGControl.mo` | 25.0 KB | PID/LQR 受控耦合包（8 个互校测试台）。 |
| `modelica/README.md` | 11.8 KB | Modelica 各包/测试台说明、加载顺序、Sysplorer 仿真与导出命令。 |
| `modelica/ShipRoll.mo` | 5.6 KB | 线性 1-DOF 横摇包（自由衰减/规则波/共振测试台）。 |

### 3.6 `results/`

当前有效的分阶段结果（原始/导出数据、汇总表、300 dpi 图、阶段 README）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/README.md` | 1.4 KB | results 根目录总览：各阶段结果目录、用途与当前/归档边界。 |

#### `results/cmg_model/`

阶段 1：双框架 CMG 本体 Python 验证（16 个文件）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/cmg_model/README.md` | 3.0 KB | cmg_model 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |

#### `results/cmg_model/data/`

CMG 验证的 CSV 数值数据。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/cmg_model/data/flywheel_speed_momentum.csv` | 43.7 KB | 飞轮转速-角动量曲线原始数据（CAD 3000 r/min 与目标 h=750 对比）。 |
| `results/cmg_model/data/maneuver_time_series.csv` | 497.6 KB | CMG 平滑摆角机动时域数据（h、τ_red、τ_full）。 |
| `results/cmg_model/data/singular_values_vs_beta.csv` | 23.3 KB | 力矩映射奇异值随内框角 β 变化数据。 |
| `results/cmg_model/data/torque_map_grid.csv` | 3.50 MB | α–β 网格上的力矩映射/权限数值。 |

#### `results/cmg_model/figures/`

CMG 验证的 5 张报告级图表。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/cmg_model/figures/01_flywheel_speed_vs_momentum.png` | 249.5 KB | 飞轮角动量-转速与目标 h=750/3000 r/min 不自洽说明图。 |
| `results/cmg_model/figures/02_roll_authority_map.png` | 334.9 KB | α–β 网格横摇控制能力/归一化力矩系数图。 |
| `results/cmg_model/figures/03_singularity_and_output.png` | 240.8 KB | 奇异值、奇异位形与输出力矩/力矩映射热图。 |
| `results/cmg_model/figures/04_maneuver_reduced_vs_full_torque.png` | 482.0 KB | 平滑摆角机动：简化 vs 完整反作用力矩与框架惯量差。 |
| `results/cmg_model/figures/05_validation_checks.png` | 155.7 KB | 数值自检误差柱状图（解析式/矩阵 vs 有限差分）。 |

#### `results/cmg_model/tables/`

CMG 参数、机动汇总、奇异值与数值自检 JSON/CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/cmg_model/tables/maneuver_summary.csv` | 0.4 KB | 机动仿真统计（τ_red/τ_full/角动量）JSON/CSV。 |
| `results/cmg_model/tables/maneuver_summary.json` | 0.4 KB | 机动仿真统计（τ_red/τ_full/角动量）JSON/CSV。 |
| `results/cmg_model/tables/model_summary.json` | 2.2 KB | CMG 模型结构/验证结果 JSON。 |
| `results/cmg_model/tables/parameters.json` | 0.7 KB | CMG 几何/质量/惯量/目标 h 参数 JSON。 |
| `results/cmg_model/tables/validation_errors.csv` | 0.3 KB | 解析式/矩阵/有限差分自检误差 JSON/CSV。 |
| `results/cmg_model/tables/validation_errors.json` | 0.3 KB | 解析式/矩阵/有限差分自检误差 JSON/CSV。 |

#### `results/coupled_control/`

阶段 3：PID/LQR 与力矩分配、约束、能量验证（22 个文件）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/coupled_control/README.md` | 2.6 KB | coupled_control 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/coupled_control/summary.csv` | 4.4 KB | 控制 12 工况汇总（summary.csv）：横摇峰值/RMS、饱和占比、能量残差。 |
| `results/coupled_control/summary.json` | 14.5 KB | 控制 12 工况汇总（summary.json）：横摇峰值/RMS、饱和占比、能量残差。 |

#### `results/coupled_control/data/`

12 个控制工况的 120 s 时域 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/coupled_control/data/free_decay_full_LQR.csv` | 1.02 MB | 1:1000 缩比船自由衰减 full 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/free_decay_full_PID.csv` | 954.8 KB | 1:1000 缩比船自由衰减 full 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/free_decay_full_off.csv` | 658.0 KB | 1:1000 缩比船自由衰减 full 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/free_decay_scaled_LQR.csv` | 1.14 MB | 1:1000 缩比船自由衰减 scaled 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/free_decay_scaled_PID.csv` | 1.19 MB | 1:1000 缩比船自由衰减 scaled 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/free_decay_scaled_off.csv` | 670.7 KB | 1:1000 缩比船自由衰减 scaled 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/regular_full_LQR.csv` | 1.14 MB | 全尺寸船规则波 H=2 m,T=8 s LQR 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/regular_full_PID.csv` | 1.06 MB | 全尺寸船规则波 H=2 m,T=8 s PID 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/regular_full_off.csv` | 786.5 KB | 全尺寸船规则波 H=2 m,T=8 s off 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/regular_scaled_LQR.csv` | 1.09 MB | 1:1000 缩比船规则波 H=2 m,T=8 s LQR 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/regular_scaled_PID.csv` | 1.23 MB | 1:1000 缩比船规则波 H=2 m,T=8 s PID 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_control/data/regular_scaled_off.csv` | 790.8 KB | 1:1000 缩比船规则波 H=2 m,T=8 s off 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |

#### `results/coupled_control/figures/`

控制对比、约束曲线与能量平衡图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/coupled_control/figures/01_regular_full_roll_compare.png` | 526.3 KB | 全尺寸规则波：CMG 关/PID/LQR 对比（权限不足）。 |
| `results/coupled_control/figures/02_regular_scaled_roll_compare.png` | 627.5 KB | 缩比船规则波：关/PID/LQR 与力矩对比。 |
| `results/coupled_control/figures/03_regular_scaled_pid_constraints.png` | 759.3 KB | 缩比 PID：φ、α、角速度、期望/实际力矩与饱和。 |
| `results/coupled_control/figures/04_regular_scaled_lqr_constraints.png` | 799.0 KB | 缩比 LQR：φ、α、角速度、期望/实际力矩与饱和。 |
| `results/coupled_control/figures/05_free_decay_scaled_compare.png` | 287.8 KB | 缩比自由衰减：关/PID/LQR 对比。 |
| `results/coupled_control/figures/06_summary_bars.png` | 228.6 KB | 控制器/尺度稳态横摇幅值汇总柱状图。 |
| `results/coupled_control/figures/07_regular_scaled_energy_balance.png` | 900.0 KB | 缩比规则波：机械能 ΔE 与 ∫P dt 能量平衡。 |

#### `results/coupled_ship_cmg/`

阶段 2：船-CMG 四状态耦合与尺度效应（18 个文件）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/coupled_ship_cmg/README.md` | 5.0 KB | coupled_ship_cmg 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/coupled_ship_cmg/summary.csv` | 3.4 KB | 耦合 8 工况汇总（summary.csv）：横摇、框架、力矩、能量残差。 |
| `results/coupled_ship_cmg/summary.json` | 11.0 KB | 耦合 8 工况汇总（summary.json）：横摇、框架、力矩、能量残差。 |

#### `results/coupled_ship_cmg/data/`

8 个耦合工况的时域 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/coupled_ship_cmg/data/free_decay_full_cmg_off.csv` | 208.8 KB | 1:1000 缩比船自由衰减 full 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_ship_cmg/data/free_decay_full_cmg_pd.csv` | 355.8 KB | 1:1000 缩比船自由衰减 full 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_ship_cmg/data/free_decay_scaled_cmg_off.csv` | 213.9 KB | 1:1000 缩比船自由衰减 scaled 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_ship_cmg/data/free_decay_scaled_cmg_pd.csv` | 408.1 KB | 1:1000 缩比船自由衰减 scaled 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_ship_cmg/data/regular_full_cmg_off.csv` | 262.9 KB | 全尺寸船规则波 H=2 m,T=8 s cmg 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_ship_cmg/data/regular_full_cmg_pd.csv` | 405.3 KB | 全尺寸船规则波 H=2 m,T=8 s cmg 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_ship_cmg/data/regular_scaled_cmg_off.csv` | 264.6 KB | 1:1000 缩比船规则波 H=2 m,T=8 s cmg 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |
| `results/coupled_ship_cmg/data/regular_scaled_cmg_pd.csv` | 418.5 KB | 1:1000 缩比船规则波 H=2 m,T=8 s cmg 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。 |

#### `results/coupled_ship_cmg/figures/`

自由衰减/规则波、控制状态、能量平衡与汇总图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/coupled_ship_cmg/figures/01_free_decay_full_scale.png` | 236.0 KB | 全尺寸自由衰减：CMG 关/PD 对比。 |
| `results/coupled_ship_cmg/figures/02_free_decay_scaled.png` | 213.2 KB | 缩比船自由衰减：CMG 关/PD 对比。 |
| `results/coupled_ship_cmg/figures/03_energy_balance_free_decay_scaled.png` | 227.5 KB | 缩比自由衰减机械能与能量平衡。 |
| `results/coupled_ship_cmg/figures/04_regular_full_scale.png` | 340.3 KB | 全尺寸规则波：CMG 关/PD（权限不足，几乎重合）。 |
| `results/coupled_ship_cmg/figures/05_regular_scaled.png` | 320.6 KB | 缩比船规则波：CMG 关/PD 对比。 |
| `results/coupled_ship_cmg/figures/06_scaled_control_states.png` | 853.7 KB | 缩比规则波：φ/α/α̇/β̇/τ 状态与控制量。 |
| `results/coupled_ship_cmg/figures/07_summary_bars.png` | 180.8 KB | 规则波横摇 RMS/峰值开/关与尺度对比柱状图。 |

#### `results/electrical_system/`

电气计算图表（由 scripts/electrical_design.py 生成）。

#### `results/electrical_system/figures/`

功率预算、保护配合、上电时序 3 张图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/electrical_system/figures/01_power_budget.png` | 116.0 KB | 48V 功率预算：负载 3517 W / PSU 4800 W。 |
| `results/electrical_system/figures/02_protection_coordination.png` | 134.8 KB | AC/48V/支路保护器件额定配合图。 |
| `results/electrical_system/figures/03_startup_sequence.png` | 109.1 KB | 预充 4 s→主接触器→STO 释放→驱动器使能时序图。 |

#### `results/fault_tolerant/`

阶段 6：故障诊断、容错运行与性能对比（28 个文件）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/fault_tolerant/README.md` | 1.1 KB | fault_tolerant 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/fault_tolerant/summary.csv` | 2.7 KB | 故障容错工况汇总（summary.csv）：横摇、框架、力矩、诊断/延迟、h 估计与能量残差。 |
| `results/fault_tolerant/summary.json` | 6.7 KB | 故障容错工况汇总（summary.json）：横摇、框架、力矩、诊断/延迟、h 估计与能量残差。 |

#### `results/fault_tolerant/data/`

9 个工况的时域 CSV 与诊断 JSON。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/fault_tolerant/data/detection_flywheel_degraded_base.json` | 1.5 KB | 故障容错工况 `flywheel_degraded_base` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_flywheel_degraded_ftt.json` | 1.5 KB | 故障容错工况 `flywheel_degraded_ftt` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_healthy_ftt.json` | 1.4 KB | 故障容错工况 `healthy_ftt` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_inner_stuck_base.json` | 1.4 KB | 故障容错工况 `inner_stuck_base` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_inner_stuck_ftt.json` | 1.4 KB | 故障容错工况 `inner_stuck_ftt` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_outer_stuck_base.json` | 1.4 KB | 故障容错工况 `outer_stuck_base` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_outer_stuck_ftt.json` | 1.4 KB | 故障容错工况 `outer_stuck_ftt` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_roll_sensor_frozen_base.json` | 1.5 KB | 故障容错工况 `roll_sensor_frozen_base` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/detection_roll_sensor_frozen_ftt.json` | 1.5 KB | 故障容错工况 `roll_sensor_frozen_ftt` 的诊断结果 JSON（检测标志、延迟、h 估计）。 |
| `results/fault_tolerant/data/timeseries_flywheel_degraded_base.csv` | 2.51 MB | 故障容错工况 `flywheel_degraded_base` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_flywheel_degraded_ftt.csv` | 2.55 MB | 故障容错工况 `flywheel_degraded_ftt` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_healthy_ftt.csv` | 2.53 MB | 故障容错工况 `healthy_ftt` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_inner_stuck_base.csv` | 2.50 MB | 故障容错工况 `inner_stuck_base` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_inner_stuck_ftt.csv` | 2.52 MB | 故障容错工况 `inner_stuck_ftt` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_outer_stuck_base.csv` | 2.51 MB | 故障容错工况 `outer_stuck_base` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_outer_stuck_ftt.csv` | 2.58 MB | 故障容错工况 `outer_stuck_ftt` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_roll_sensor_frozen_base.csv` | 2.50 MB | 故障容错工况 `roll_sensor_frozen_base` 时域 CSV（横摇/框架/力矩/诊断量）。 |
| `results/fault_tolerant/data/timeseries_roll_sensor_frozen_ftt.csv` | 2.60 MB | 故障容错工况 `roll_sensor_frozen_ftt` 时域 CSV（横摇/框架/力矩/诊断量）。 |

#### `results/fault_tolerant/figures/`

故障对比、健康残差、性能、模式与检测时间图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/fault_tolerant/figures/01_outer_stuck_compare.png` | 467.7 KB | 外框卡滞：无 FTT/FTT 的 φ、α/β 与横摇力矩对比。 |
| `results/fault_tolerant/figures/02_roll_sensor_frozen_compare.png` | 613.5 KB | 横摇角传感器冻结：无 FTT/FTT 对比。 |
| `results/fault_tolerant/figures/03_flywheel_degraded_compare.png` | 492.4 KB | 飞轮角动量下降 45%：无 FTT/FTT 对比。 |
| `results/fault_tolerant/figures/04_healthy_residuals.png` | 367.4 KB | 健康工况：残差监控与框架协调（无误报）。 |
| `results/fault_tolerant/figures/05_performance_compare.png` | 152.3 KB | 三类故障后 40% RMS 与最大横摇对比柱状图。 |
| `results/fault_tolerant/figures/06_mode_timeline.png` | 120.9 KB | 8 个台架工况的故障诊断/容错模式时间线。 |
| `results/fault_tolerant/figures/07_detection_time.png` | 85.7 KB | 四类故障诊断延迟柱状图。 |

#### `results/innovation_study/`

创新研究：频率/飞轮/初始角/奇异性/MPC（18 个文件）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/innovation_study/README.md` | 1.8 KB | innovation_study 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/innovation_study/summary.json` | 1.2 KB | 创新研究汇总（summary.json）：频率/飞轮/初始角/奇异性/控制器关键指标。 |

#### `results/innovation_study/data/`

频率、h、Js、初始角、奇异网格与控制器对比数据。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/innovation_study/data/controller_compare.csv` | 1.4 KB | 开环、PID（固定/感知）、LQR、MPC 的横摇与力矩汇总。 |
| `results/innovation_study/data/flywheel_h_sweep.csv` | 2.0 KB | 飞轮角动量 h=79.2–2000 N·m·s 的闭环横摇、角速度/力矩限幅扫描。 |
| `results/innovation_study/data/flywheel_js_sweep.csv` | 0.5 KB | 飞轮自转惯量 Js=0.1–0.6 kg·m² 对应转速、动能与饱和扫描。 |
| `results/innovation_study/data/frequency_sweep.csv` | 2.1 KB | 11 个波浪周期（6–16 s）的开环 RAO、PID/MPC 尾段最大/RMS/力矩受限占比。 |
| `results/innovation_study/data/initial_angle_sweep.csv` | 18.5 KB | α0×β0 共 70 组网格：固定内框与奇异规避的横摇/权限对比。 |
| `results/innovation_study/data/singularity_grid.csv` | 163.4 KB | 49×73 网格的全 3×2 力矩映射最小奇异值/条件数/横摇权限。 |
| `results/innovation_study/data/timeseries_PID_aware_beta90.csv` | 478.3 KB | 创新研究时域 CSV：timeseries_PID_aware_beta90.csv（timeseries_PID_aware_beta90） |
| `results/innovation_study/data/timeseries_PID_fixed_beta90.csv` | 348.5 KB | 创新研究时域 CSV：timeseries_PID_fixed_beta90.csv（timeseries_PID_fixed_beta90） |
| `results/innovation_study/data/timeseries_T8_lqr.csv` | 476.5 KB | 创新研究时域 CSV：timeseries_T8_lqr.csv（timeseries_T8_lqr） |
| `results/innovation_study/data/timeseries_T8_mpc.csv` | 491.5 KB | 创新研究时域 CSV：timeseries_T8_mpc.csv（timeseries_T8_mpc） |
| `results/innovation_study/data/timeseries_T8_pid.csv` | 497.9 KB | 创新研究时域 CSV：timeseries_T8_pid.csv（timeseries_T8_pid） |

#### `results/innovation_study/figures/`

创新研究 5 张报告级图表。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/innovation_study/figures/01_wave_frequency.png` | 201.0 KB | 波浪周期对开环 RAO 与 PID/MPC 闭环横摇影响。 |
| `results/innovation_study/figures/02_flywheel_parameters.png` | 312.9 KB | 飞轮 h 与 Js 参数扫描：横摇、饱和、转速、动能。 |
| `results/innovation_study/figures/03_initial_angles.png` | 176.9 KB | 初始 α0/β0 网格：固定内框/奇异规避横摇与最小权限。 |
| `results/innovation_study/figures/04_singularity_map.png` | 173.8 KB | 全 3×2 力矩映射最小奇异值、横摇权限、条件数图。 |
| `results/innovation_study/figures/05_controller_compare.png` | 125.1 KB | 控制器/分配器对比柱状图（open/PID/LQR/MPC）。 |

#### `results/mechanical_design/`

机械计算图表（由 scripts/mechanical_design.py 生成）。

#### `results/mechanical_design/figures/`

飞轮转速-角动量、电机裕量、质量预算 3 张图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/mechanical_design/figures/01_flywheel_speed_momentum.png` | 172.9 KB | 台架飞轮转速-角动量与全尺寸目标对比。 |
| `results/mechanical_design/figures/02_motor_selection_margins.png` | 93.8 KB | 三路电机需求/额定输出扭矩对比。 |
| `results/mechanical_design/figures/03_mass_budget.png` | 101.8 KB | 台架质量预算（合计约 134.7/134.8 kg）。 |

#### `results/modelica_validation_cmg/`

阶段 1 MWORKS/Sysplorer 与 Python 的 CMG 互校结果。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_cmg/README.md` | 4.7 KB | modelica_validation_cmg 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/modelica_validation_cmg/evidence_01_model_check.png` | 121.2 KB | Sysplorer 模型检查/运行证据截图：evidence_01_model_check.png。 |

#### `results/modelica_validation_cmg/data/`

3 个 CMG 测试台的 Sysplorer 导出 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_cmg/data/ManeuverTest.csv` | 503.1 KB | MWORKS 导出 CSV：ManeuverTest.csv（`modelica_validation_cmg` 对应测试台时域结果）。 |
| `results/modelica_validation_cmg/data/SingularitySweep.csv` | 115.5 KB | MWORKS 导出 CSV：SingularitySweep.csv（`modelica_validation_cmg` 对应测试台时域结果）。 |
| `results/modelica_validation_cmg/data/ZeroPoseTest.csv` | 0.4 KB | MWORKS 导出 CSV：ZeroPoseTest.csv（`modelica_validation_cmg` 对应测试台时域结果）。 |

#### `results/modelica_validation_cmg/figures/`

CMG 力矩、角动量、误差、奇异与零姿态对比图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_cmg/figures/01_maneuver_tau_red_mwoks_vs_python.png` | 350.7 KB | MWORKS/Sysplorer vs Python 对比图：`01_maneuver_tau_red`（横摇/力矩或状态）。 |
| `results/modelica_validation_cmg/figures/02_maneuver_tau_full_mwoks_vs_python.png` | 353.0 KB | MWORKS/Sysplorer vs Python 对比图：`02_maneuver_tau_full`（横摇/力矩或状态）。 |
| `results/modelica_validation_cmg/figures/03_maneuver_angular_momentum_mwoks_vs_python.png` | 494.2 KB | MWORKS/Sysplorer vs Python 对比图：`03_maneuver_angular_momentum`（横摇/力矩或状态）。 |
| `results/modelica_validation_cmg/figures/04_maneuver_torque_error.png` | 379.4 KB | CMG 力矩时域绝对误差（对数坐标）。 |
| `results/modelica_validation_cmg/figures/05_singularity_sweep_mwoks_vs_python.png` | 245.1 KB | MWORKS/Sysplorer vs Python 对比图：`05_singularity_sweep`（横摇/力矩或状态）。 |
| `results/modelica_validation_cmg/figures/06_zero_pose_static_check.png` | 105.0 KB | 零姿态力矩映射 A（静态检查）热图。 |

#### `results/modelica_validation_cmg/raw/`

Sysplorer 原始 Result.msr（HDF5 兼容）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_cmg/raw/ManeuverTest_Result.msr` | 588.0 KB | Sysplorer 原始结果 `ManeuverTest_Result.msr`（HDF5 兼容，MWORKS 测试台 `ManeuverTest`）。 |
| `results/modelica_validation_cmg/raw/SingularitySweep_Result.msr` | 313.7 KB | Sysplorer 原始结果 `SingularitySweep_Result.msr`（HDF5 兼容，MWORKS 测试台 `SingularitySweep`）。 |
| `results/modelica_validation_cmg/raw/ZeroPoseTest_Result.msr` | 35.6 KB | Sysplorer 原始结果 `ZeroPoseTest_Result.msr`（HDF5 兼容，MWORKS 测试台 `ZeroPoseTest`）。 |

#### `results/modelica_validation_cmg/tables/`

CMG 互校误差汇总。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_cmg/tables/comparison_metrics.csv` | 1.5 KB | CMG 互校最大绝对/相对误差汇总 CSV/JSON。 |
| `results/modelica_validation_cmg/tables/comparison_metrics.json` | 4.1 KB | CMG 互校最大绝对/相对误差汇总 CSV/JSON。 |

#### `results/modelica_validation_control/`

阶段 3 MWORKS 控制互校（8 个测试台）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_control/README.md` | 2.8 KB | modelica_validation_control 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/modelica_validation_control/evidence_control_model_check.png` | 142.5 KB | Sysplorer 模型检查/运行证据截图：evidence_control_model_check.png。 |
| `results/modelica_validation_control/summary.csv` | 5.4 KB | MWORKS 互校汇总（summary.csv）：各测试台最大绝对误差。 |
| `results/modelica_validation_control/summary.json` | 14.0 KB | MWORKS 互校汇总（summary.json）：各测试台最大绝对误差。 |

#### `results/modelica_validation_control/data/`

Sysplorer 导出的 8 个控制测试台 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_control/data/FullFreeLQR.csv` | 643.8 KB | MWORKS 导出 CSV：FullFreeLQR.csv（`modelica_validation_control` 对应测试台时域结果）。 |
| `results/modelica_validation_control/data/FullFreePID.csv` | 603.0 KB | MWORKS 导出 CSV：FullFreePID.csv（`modelica_validation_control` 对应测试台时域结果）。 |
| `results/modelica_validation_control/data/FullRegLQR.csv` | 722.6 KB | MWORKS 导出 CSV：FullRegLQR.csv（`modelica_validation_control` 对应测试台时域结果）。 |
| `results/modelica_validation_control/data/FullRegPID.csv` | 665.1 KB | MWORKS 导出 CSV：FullRegPID.csv（`modelica_validation_control` 对应测试台时域结果）。 |
| `results/modelica_validation_control/data/ScaledFreeLQR.csv` | 690.4 KB | MWORKS 导出 CSV：ScaledFreeLQR.csv（`modelica_validation_control` 对应测试台时域结果）。 |
| `results/modelica_validation_control/data/ScaledFreePID.csv` | 760.1 KB | MWORKS 导出 CSV：ScaledFreePID.csv（`modelica_validation_control` 对应测试台时域结果）。 |
| `results/modelica_validation_control/data/ScaledRegLQR.csv` | 664.9 KB | MWORKS 导出 CSV：ScaledRegLQR.csv（`modelica_validation_control` 对应测试台时域结果）。 |
| `results/modelica_validation_control/data/ScaledRegPID.csv` | 769.1 KB | MWORKS 导出 CSV：ScaledRegPID.csv（`modelica_validation_control` 对应测试台时域结果）。 |

#### `results/modelica_validation_control/figures/`

PID/LQR、自由衰减与误差汇总对比图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_control/figures/01_scaled_regular_pid_mwoks_vs_python.png` | 837.6 KB | MWORKS/Sysplorer vs Python 对比图：`01_scaled_regular_pid`（横摇/力矩或状态）。 |
| `results/modelica_validation_control/figures/02_scaled_regular_lqr_mwoks_vs_python.png` | 847.0 KB | MWORKS/Sysplorer vs Python 对比图：`02_scaled_regular_lqr`（横摇/力矩或状态）。 |
| `results/modelica_validation_control/figures/03_free_decay_scaled_mwoks_vs_python.png` | 211.7 KB | MWORKS/Sysplorer vs Python 对比图：`03_free_decay_scaled`（横摇/力矩或状态）。 |
| `results/modelica_validation_control/figures/04_full_regular_control_mwoks_vs_python.png` | 617.9 KB | MWORKS/Sysplorer vs Python 对比图：`04_full_regular_control`（横摇/力矩或状态）。 |
| `results/modelica_validation_control/figures/05_error_summary.png` | 209.9 KB | MWORKS 互校图：05_error_summary.png |

#### `results/modelica_validation_control/raw/`

Sysplorer 原始 Result.msr（8 个）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_control/raw/FullFreeLQR_Result.msr` | 2.48 MB | Sysplorer 原始结果 `FullFreeLQR_Result.msr`（HDF5 兼容，MWORKS 测试台 `FullFreeLQR`）。 |
| `results/modelica_validation_control/raw/FullFreePID_Result.msr` | 2.48 MB | Sysplorer 原始结果 `FullFreePID_Result.msr`（HDF5 兼容，MWORKS 测试台 `FullFreePID`）。 |
| `results/modelica_validation_control/raw/FullRegLQR_Result.msr` | 2.48 MB | Sysplorer 原始结果 `FullRegLQR_Result.msr`（HDF5 兼容，MWORKS 测试台 `FullRegLQR`）。 |
| `results/modelica_validation_control/raw/FullRegPID_Result.msr` | 2.48 MB | Sysplorer 原始结果 `FullRegPID_Result.msr`（HDF5 兼容，MWORKS 测试台 `FullRegPID`）。 |
| `results/modelica_validation_control/raw/ScaledFreeLQR_Result.msr` | 2.48 MB | Sysplorer 原始结果 `ScaledFreeLQR_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledFreeLQR`）。 |
| `results/modelica_validation_control/raw/ScaledFreePID_Result.msr` | 2.48 MB | Sysplorer 原始结果 `ScaledFreePID_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledFreePID`）。 |
| `results/modelica_validation_control/raw/ScaledRegLQR_Result.msr` | 2.48 MB | Sysplorer 原始结果 `ScaledRegLQR_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledRegLQR`）。 |
| `results/modelica_validation_control/raw/ScaledRegPID_Result.msr` | 2.48 MB | Sysplorer 原始结果 `ScaledRegPID_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledRegPID`）。 |

#### `results/modelica_validation_coupled/`

阶段 2 MWORKS 耦合互校（4 个测试台）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_coupled/README.md` | 3.7 KB | modelica_validation_coupled 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/modelica_validation_coupled/evidence_coupled_model_check.png` | 137.0 KB | Sysplorer 模型检查/运行证据截图：evidence_coupled_model_check.png。 |
| `results/modelica_validation_coupled/summary.csv` | 2.6 KB | MWORKS 互校汇总（summary.csv）：各测试台最大绝对误差。 |
| `results/modelica_validation_coupled/summary.json` | 5.9 KB | MWORKS 互校汇总（summary.json）：各测试台最大绝对误差。 |

#### `results/modelica_validation_coupled/data/`

Sysplorer 导出的 4 个耦合测试台 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_coupled/data/FullScaleFreeDecay.csv` | 357.4 KB | MWORKS 导出 CSV：FullScaleFreeDecay.csv（`modelica_validation_coupled` 对应测试台时域结果）。 |
| `results/modelica_validation_coupled/data/FullScaleRegularWave.csv` | 802.3 KB | MWORKS 导出 CSV：FullScaleRegularWave.csv（`modelica_validation_coupled` 对应测试台时域结果）。 |
| `results/modelica_validation_coupled/data/ScaledFreeDecay.csv` | 372.1 KB | MWORKS 导出 CSV：ScaledFreeDecay.csv（`modelica_validation_coupled` 对应测试台时域结果）。 |
| `results/modelica_validation_coupled/data/ScaledRegularWave.csv` | 794.2 KB | MWORKS 导出 CSV：ScaledRegularWave.csv（`modelica_validation_coupled` 对应测试台时域结果）。 |

#### `results/modelica_validation_coupled/figures/`

耦合横摇、框架状态、角动量与误差图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_coupled/figures/01_full_regular_phi_tau.png` | 554.7 KB | MWORKS 互校图：01_full_regular_phi_tau.png |
| `results/modelica_validation_coupled/figures/02_scaled_regular_phi_tau.png` | 621.6 KB | MWORKS 互校图：02_scaled_regular_phi_tau.png |
| `results/modelica_validation_coupled/figures/03_scaled_regular_states.png` | 931.9 KB | MWORKS 互校图：03_scaled_regular_states.png |
| `results/modelica_validation_coupled/figures/04_scaled_free_decay_states.png` | 305.4 KB | MWORKS 互校图：04_scaled_free_decay_states.png |
| `results/modelica_validation_coupled/figures/05_validation_error_summary.png` | 121.6 KB | MWORKS 互校图：05_validation_error_summary.png |

#### `results/modelica_validation_coupled/raw/`

Sysplorer 原始 Result.msr（4 个）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_coupled/raw/FullScaleFreeDecay_Result.msr` | 860.4 KB | Sysplorer 原始结果 `FullScaleFreeDecay_Result.msr`（HDF5 兼容，MWORKS 测试台 `FullScaleFreeDecay`）。 |
| `results/modelica_validation_coupled/raw/FullScaleRegularWave_Result.msr` | 1.64 MB | Sysplorer 原始结果 `FullScaleRegularWave_Result.msr`（HDF5 兼容，MWORKS 测试台 `FullScaleRegularWave`）。 |
| `results/modelica_validation_coupled/raw/ScaledFreeDecay_Result.msr` | 860.4 KB | Sysplorer 原始结果 `ScaledFreeDecay_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledFreeDecay`）。 |
| `results/modelica_validation_coupled/raw/ScaledRegularWave_Result.msr` | 1.64 MB | Sysplorer 原始结果 `ScaledRegularWave_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledRegularWave`）。 |

#### `results/modelica_validation_fault/`

阶段 6 MWORKS 故障/容错互校（8 个测试台）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_fault/README.md` | 1.4 KB | modelica_validation_fault 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |
| `results/modelica_validation_fault/comparison.csv` | 1.6 KB | MWORKS 故障互校误差汇总 CSV（8 个台架最大 φ/α/β/τ 偏差）。 |
| `results/modelica_validation_fault/evidence_fault_model_check.png` | 143.3 KB | Sysplorer 模型检查/运行证据截图：evidence_fault_model_check.png。 |

#### `results/modelica_validation_fault/data/`

Sysplorer 导出的 8 个故障测试台 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_fault/data/FlywheelDegradedBase.csv` | 366.1 KB | MWORKS 导出 CSV：FlywheelDegradedBase.csv（`modelica_validation_fault` 对应测试台时域结果）。 |
| `results/modelica_validation_fault/data/FlywheelDegradedFTT.csv` | 366.0 KB | MWORKS 导出 CSV：FlywheelDegradedFTT.csv（`modelica_validation_fault` 对应测试台时域结果）。 |
| `results/modelica_validation_fault/data/Healthy.csv` | 363.4 KB | MWORKS 导出 CSV：Healthy.csv（`modelica_validation_fault` 对应测试台时域结果）。 |
| `results/modelica_validation_fault/data/InnerStuckFTT.csv` | 360.5 KB | MWORKS 导出 CSV：InnerStuckFTT.csv（`modelica_validation_fault` 对应测试台时域结果）。 |
| `results/modelica_validation_fault/data/OuterStuckBase.csv` | 297.0 KB | MWORKS 导出 CSV：OuterStuckBase.csv（`modelica_validation_fault` 对应测试台时域结果）。 |
| `results/modelica_validation_fault/data/OuterStuckFTT.csv` | 390.1 KB | MWORKS 导出 CSV：OuterStuckFTT.csv（`modelica_validation_fault` 对应测试台时域结果）。 |
| `results/modelica_validation_fault/data/SensorFrozenBase.csv` | 364.4 KB | MWORKS 导出 CSV：SensorFrozenBase.csv（`modelica_validation_fault` 对应测试台时域结果）。 |
| `results/modelica_validation_fault/data/SensorFrozenFTT.csv` | 362.0 KB | MWORKS 导出 CSV：SensorFrozenFTT.csv（`modelica_validation_fault` 对应测试台时域结果）。 |

#### `results/modelica_validation_fault/figures/`

故障工况 MWORKS vs Python 对比图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_fault/figures/flywheeldegradedftt_mwoks_vs_python.png` | 386.9 KB | MWORKS/Sysplorer vs Python 对比图：`flywheeldegradedftt`（横摇/力矩或状态）。 |
| `results/modelica_validation_fault/figures/healthy_mwoks_vs_python.png` | 425.4 KB | MWORKS/Sysplorer vs Python 对比图：`healthy`（横摇/力矩或状态）。 |
| `results/modelica_validation_fault/figures/outerstuckftt_mwoks_vs_python.png` | 389.5 KB | MWORKS/Sysplorer vs Python 对比图：`outerstuckftt`（横摇/力矩或状态）。 |
| `results/modelica_validation_fault/figures/phi_error_summary.png` | 142.1 KB | MWORKS 互校图：phi_error_summary.png |
| `results/modelica_validation_fault/figures/sensorfrozenftt_mwoks_vs_python.png` | 441.2 KB | MWORKS/Sysplorer vs Python 对比图：`sensorfrozenftt`（横摇/力矩或状态）。 |

#### `results/modelica_validation_fault/raw/`

Sysplorer 原始 Result.msr（8 个）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_fault/raw/FlywheelDegradedBase_Result.msr` | 1.43 MB | Sysplorer 原始结果 `FlywheelDegradedBase_Result.msr`（HDF5 兼容，MWORKS 测试台 `FlywheelDegradedBase`）。 |
| `results/modelica_validation_fault/raw/FlywheelDegradedFTT_Result.msr` | 1.43 MB | Sysplorer 原始结果 `FlywheelDegradedFTT_Result.msr`（HDF5 兼容，MWORKS 测试台 `FlywheelDegradedFTT`）。 |
| `results/modelica_validation_fault/raw/Healthy_Result.msr` | 1.43 MB | Sysplorer 原始结果 `Healthy_Result.msr`（HDF5 兼容，MWORKS 测试台 `Healthy`）。 |
| `results/modelica_validation_fault/raw/InnerStuckFTT_Result.msr` | 1.43 MB | Sysplorer 原始结果 `InnerStuckFTT_Result.msr`（HDF5 兼容，MWORKS 测试台 `InnerStuckFTT`）。 |
| `results/modelica_validation_fault/raw/OuterStuckBase_Result.msr` | 1.43 MB | Sysplorer 原始结果 `OuterStuckBase_Result.msr`（HDF5 兼容，MWORKS 测试台 `OuterStuckBase`）。 |
| `results/modelica_validation_fault/raw/OuterStuckFTT_Result.msr` | 9.60 MB | Sysplorer 原始结果 `OuterStuckFTT_Result.msr`（HDF5 兼容，MWORKS 测试台 `OuterStuckFTT`）。 |
| `results/modelica_validation_fault/raw/SensorFrozenBase_Result.msr` | 1.52 MB | Sysplorer 原始结果 `SensorFrozenBase_Result.msr`（HDF5 兼容，MWORKS 测试台 `SensorFrozenBase`）。 |
| `results/modelica_validation_fault/raw/SensorFrozenFTT_Result.msr` | 1.43 MB | Sysplorer 原始结果 `SensorFrozenFTT_Result.msr`（HDF5 兼容，MWORKS 测试台 `SensorFrozenFTT`）。 |

#### `results/modelica_validation_innovation/`

阶段 7 MWORKS 创新代表工况互校（T=12 s、h=500、β0=90°）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_innovation/README.md` | 1.5 KB | 创新研究 3 个代表工况的 MWORKS 互校说明、输入与误差。 |
| `results/modelica_validation_innovation/evidence_model_check.png` | 143.8 KB | Sysplorer 模型检查/运行证据截图：evidence_model_check.png。 |
| `results/modelica_validation_innovation/summary.csv` | 0.3 KB | MWORKS 互校汇总（summary.csv）：各测试台最大绝对误差。 |

#### `results/modelica_validation_innovation/data/`

Sysplorer 导出的 3 个代表测试台 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_innovation/data/ScaledBeta90FixedPID.csv` | 423.2 KB | MWORKS 导出 CSV：ScaledBeta90FixedPID.csv（`modelica_validation_innovation` 对应测试台时域结果）。 |
| `results/modelica_validation_innovation/data/ScaledH500PID.csv` | 455.8 KB | MWORKS 导出 CSV：ScaledH500PID.csv（`modelica_validation_innovation` 对应测试台时域结果）。 |
| `results/modelica_validation_innovation/data/ScaledT12PID.csv` | 527.1 KB | MWORKS 导出 CSV：ScaledT12PID.csv（`modelica_validation_innovation` 对应测试台时域结果）。 |

#### `results/modelica_validation_innovation/figures/`

3 个代表工况对比图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_innovation/figures/ScaledBeta90FixedPID_mwoks_vs_python.png` | 365.4 KB | MWORKS/Sysplorer vs Python 对比图：`ScaledBeta90FixedPID`（横摇/力矩或状态）。 |
| `results/modelica_validation_innovation/figures/ScaledH500PID_mwoks_vs_python.png` | 595.8 KB | MWORKS/Sysplorer vs Python 对比图：`ScaledH500PID`（横摇/力矩或状态）。 |
| `results/modelica_validation_innovation/figures/ScaledT12PID_mwoks_vs_python.png` | 557.4 KB | MWORKS/Sysplorer vs Python 对比图：`ScaledT12PID`（横摇/力矩或状态）。 |

#### `results/modelica_validation_innovation/python_data/`

与上述 3 个工况一一对应的 Python 基准 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_innovation/python_data/ScaledBeta90FixedPID.csv` | 423.2 KB | 创新互校的 Python 基准 CSV：`ScaledBeta90FixedPID.csv`。 |
| `results/modelica_validation_innovation/python_data/ScaledH500PID.csv` | 459.2 KB | 创新互校的 Python 基准 CSV：`ScaledH500PID.csv`。 |
| `results/modelica_validation_innovation/python_data/ScaledT12PID.csv` | 527.0 KB | 创新互校的 Python 基准 CSV：`ScaledT12PID.csv`。 |

#### `results/modelica_validation_innovation/raw/`

Sysplorer 原始 Result.msr（3 个）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_innovation/raw/ScaledBeta90FixedPID_Result.msr` | 2.48 MB | Sysplorer 原始结果 `ScaledBeta90FixedPID_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledBeta90FixedPID`）。 |
| `results/modelica_validation_innovation/raw/ScaledH500PID_Result.msr` | 2.48 MB | Sysplorer 原始结果 `ScaledH500PID_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledH500PID`）。 |
| `results/modelica_validation_innovation/raw/ScaledT12PID_Result.msr` | 2.48 MB | Sysplorer 原始结果 `ScaledT12PID_Result.msr`（HDF5 兼容，MWORKS 测试台 `ScaledT12PID`）。 |

#### `results/modelica_validation_shiproll/`

初版 MWORKS 横摇互校（自由衰减/规则波/共振）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_shiproll/README.md` | 2.6 KB | modelica_validation_shiproll 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |

#### `results/modelica_validation_shiproll/figures/`

3 张 MWORKS vs Python 横摇对比图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_shiproll/figures/01_free_decay_phi0-5deg_mwoks_vs_python.png` | 342.7 KB | MWORKS/Sysplorer vs Python 对比图：`01_free_decay_phi0-5deg`（横摇/力矩或状态）。 |
| `results/modelica_validation_shiproll/figures/02_regular_wave_H2m_T8s_mwoks_vs_python.png` | 836.5 KB | MWORKS/Sysplorer vs Python 对比图：`02_regular_wave_H2m_T8s`（横摇/力矩或状态）。 |
| `results/modelica_validation_shiproll/figures/04_resonant_wave_H2m_Tn11p65s_mwoks_vs_python.png` | 1020.5 KB | MWORKS/Sysplorer vs Python 对比图：`04_resonant_wave_H2m_Tn11p65s`（横摇/力矩或状态）。 |

#### `results/modelica_validation_shiproll/tables/`

MWORKS 横摇互校误差 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/modelica_validation_shiproll/tables/mwoks_vs_python_summary.csv` | 1.4 KB | 初版横摇 MWORKS vs Python 互校汇总 CSV（3 个标准工况的最大绝对误差与相对误差）。 |

#### `results/ship_roll_baseline/`

横摇基准（4 个标准工况 + 汇总；报告/PPT 使用版）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/ship_roll_baseline/README.md` | 3.9 KB | ship_roll_baseline 阶段结果说明（数据字典、图注、复现命令、口径与边界）。 |

#### `results/ship_roll_baseline/data/`

编号 01–04 的时域 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/ship_roll_baseline/data/01_free_decay_phi0-5deg_timeseries.csv` | 56.2 KB | 自由衰减（初始 5°，60 s）时域 CSV。 |
| `results/ship_roll_baseline/data/02_regular_wave_H2m_T8s_timeseries.csv` | 126.5 KB | 规则波 H=2 m、T=8 s（120 s）时域 CSV。 |
| `results/ship_roll_baseline/data/03_irregular_wave_Hs2m_Tp8s_seed42_timeseries.csv` | 126.8 KB | JONSWAP 不规则波 Hs=2 m、Tp=8 s、seed=42 时域 CSV。 |
| `results/ship_roll_baseline/data/04_resonant_wave_H2m_Tn11p65s_timeseries.csv` | 255.8 KB | 近共振规则波 H=2 m、T=Tn（240 s）时域 CSV。 |

#### `results/ship_roll_baseline/figures/`

编号 01–04 的响应曲线与 05 汇总柱状图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/ship_roll_baseline/figures/01_free_decay_phi0-5deg_response.png` | 108.3 KB | 自由衰减响应图（横摇角）。 |
| `results/ship_roll_baseline/figures/02_regular_wave_H2m_T8s_response.png` | 315.8 KB | 规则波 H=2 m、T=8 s 响应图（横摇/波面/波浪力矩）。 |
| `results/ship_roll_baseline/figures/03_irregular_wave_Hs2m_Tp8s_seed42_response.png` | 332.2 KB | 不规则波响应图（横摇/波面/波浪力矩）。 |
| `results/ship_roll_baseline/figures/04_resonant_wave_H2m_Tn11p65s_response.png` | 367.8 KB | 近共振规则波响应图（横摇/波面/波浪力矩）。 |
| `results/ship_roll_baseline/figures/05_all_cases_summary.png` | 76.1 KB | 四工况最大横摇幅值汇总柱状图（PPT 总览图）。 |

#### `results/ship_roll_baseline/tables/`

各工况摘要 JSON 与 05 全工况汇总表。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/ship_roll_baseline/tables/01_free_decay_phi0-5deg_summary.json` | 1.8 KB | 横摇基准摘要 JSON/CSV：`01_free_decay_phi0-5deg_summary`（参数、波况、响应统计与工况汇总）。 |
| `results/ship_roll_baseline/tables/02_regular_wave_H2m_T8s_summary.json` | 2.0 KB | 横摇基准摘要 JSON/CSV：`02_regular_wave_H2m_T8s_summary`（参数、波况、响应统计与工况汇总）。 |
| `results/ship_roll_baseline/tables/03_irregular_wave_Hs2m_Tp8s_seed42_summary.json` | 2.3 KB | 横摇基准摘要 JSON/CSV：`03_irregular_wave_Hs2m_Tp8s_seed42_summary`（参数、波况、响应统计与工况汇总）。 |
| `results/ship_roll_baseline/tables/04_resonant_wave_H2m_Tn11p65s_summary.json` | 2.1 KB | 横摇基准摘要 JSON/CSV：`04_resonant_wave_H2m_Tn11p65s_summary`（参数、波况、响应统计与工况汇总）。 |
| `results/ship_roll_baseline/tables/05_all_cases_summary.csv` | 2.2 KB | 横摇基准摘要 JSON/CSV：`05_all_cases_summary`（参数、波况、响应统计与工况汇总）。 |
| `results/ship_roll_baseline/tables/05_all_cases_summary.json` | 4.8 KB | 横摇基准摘要 JSON/CSV：`05_all_cases_summary`（参数、波况、响应统计与工况汇总）。 |

#### `results/simulation_analysis/`

全项目仿真分析汇总（全尺寸/缩比/故障/互校）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/simulation_analysis/README.md` | 1.1 KB | 全项目仿真分析汇总说明：3 张横向汇总图、2 张表的来源与重生成方法。 |

#### `results/simulation_analysis/figures/`

3 张汇总图（控制/故障/MWORKS 误差包络）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/simulation_analysis/figures/01_coupled_control_comparison.png` | 104.6 KB | 全尺寸/缩比规则波 CMG 关/PID/LQR 汇总柱状图。 |
| `results/simulation_analysis/figures/02_fault_tolerance_summary.png` | 121.8 KB | 健康与外框/传感器/飞轮故障的 FTT 尾段横摇对比。 |
| `results/simulation_analysis/figures/03_mwoks_validation_envelope.png` | 203.2 KB | 六阶段 MWORKS/Sysplorer 与 Python 最大偏差包络。 |

#### `results/simulation_analysis/tables/`

实验矩阵与 MWORKS 验证汇总表。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `results/simulation_analysis/tables/mwoks_validation_summary.csv` | 1.0 KB | 各阶段 MWORKS 验证最大 φ/框架角/力矩偏差汇总。 |
| `results/simulation_analysis/tables/simulation_experiment_matrix.csv` | 1.5 KB | 全项目实验矩阵：阶段/模型/工况/数据/图表/结论索引。 |

### 3.7 `hardware/`

机械与电控硬件交付包（台架配置）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/README.md` | 2.3 KB | 硬件交付总入口：机械/电控/三维/安全提示。 |

#### `hardware/3d/`

当前台架三维模型（Blender .blend/.glb、渲染图、动画、重建脚本）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/3d/CMG_dual_frame_demo.blend` | 182.2 KB | 当前台架 CMG 可编辑 Blender 场景（含 8 s 动画）。 |
| `hardware/3d/CMG_dual_frame_demo.glb` | 1.02 MB | 当前台架 CMG 带关键帧动画 GLB。 |
| `hardware/3d/README.md` | 0.8 KB | 当前台架三维模型说明、重建命令、层级与用途边界。 |
| `hardware/3d/build_cmg_demo.py` | 17.3 KB | 用 Blender 5.3 重建当前 320 mm 深外框模型并输出 .blend/.glb/渲染图/动画。 |

#### `hardware/3d/renders/`

当前三张 1600×900 报告/PPT 用渲染图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/3d/renders/CMG_pose_01_neutral.png` | 1.53 MB | 当前模型中性姿态 1600×900 渲染。 |
| `hardware/3d/renders/CMG_pose_02_yaw_inner.png` | 1.53 MB | 当前模型外框偏航+内框滚转姿态渲染。 |
| `hardware/3d/renders/CMG_pose_03_opposite.png` | 1.49 MB | 当前模型反向极限姿态渲染。 |

#### `hardware/bom/`

机械 BOM（21 项，CSV/XLSX）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/bom/CMG_BOM_v1.csv` | 2.4 KB | 21 项机械 BOM（CSV，供脚本/表格导入）。 |
| `hardware/bom/CMG_BOM_v1.xlsx` | 7.7 KB | 21 项机械 BOM（Excel 可编辑）。 |

#### `hardware/cad/`

CMG-ME-001 机械装配图与零件图（A1/A3；DWG/DXF/PDF/PNG/SVG）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/cad/CMG-04_外框架零件图_A3.dwg` | 22.0 KB | 外框架焊接件零件图（A3，440×320×348），AutoCAD DWG（可编辑）。 |
| `hardware/cad/CMG-04_外框架零件图_A3.dxf` | 12.4 KB | 外框架焊接件零件图（A3，440×320×348），AutoCAD DXF（交换格式）。 |
| `hardware/cad/CMG-04_外框架零件图_A3.pdf` | 1.69 MB | 外框架焊接件零件图（A3，440×320×348），PDF 打印版。 |
| `hardware/cad/CMG-04_外框架零件图_A3.png` | 88.7 KB | 外框架焊接件零件图（A3，440×320×348），PNG 预览图。 |
| `hardware/cad/CMG-04_外框架零件图_A3.svg` | 14.7 KB | 外框架焊接件零件图（A3，440×320×348），SVG 矢量图。 |
| `hardware/cad/CMG-05_内框架零件图_A3.dwg` | 22.1 KB | 内框架加工件零件图（A3，350×190×230），AutoCAD DWG（可编辑）。 |
| `hardware/cad/CMG-05_内框架零件图_A3.dxf` | 12.6 KB | 内框架加工件零件图（A3，350×190×230），AutoCAD DXF（交换格式）。 |
| `hardware/cad/CMG-05_内框架零件图_A3.pdf` | 1.69 MB | 内框架加工件零件图（A3，350×190×230），PDF 打印版。 |
| `hardware/cad/CMG-05_内框架零件图_A3.png` | 81.8 KB | 内框架加工件零件图（A3，350×190×230），PNG 预览图。 |
| `hardware/cad/CMG-05_内框架零件图_A3.svg` | 15.0 KB | 内框架加工件零件图（A3，350×190×230），SVG 矢量图。 |
| `hardware/cad/CMG-06_飞轮零件图_A3.dwg` | 23.7 KB | 飞轮零件图（A3，φ300×40，40Cr），AutoCAD DWG（可编辑）。 |
| `hardware/cad/CMG-06_飞轮零件图_A3.dxf` | 16.6 KB | 飞轮零件图（A3，φ300×40，40Cr），AutoCAD DXF（交换格式）。 |
| `hardware/cad/CMG-06_飞轮零件图_A3.pdf` | 1.69 MB | 飞轮零件图（A3，φ300×40，40Cr），PDF 打印版。 |
| `hardware/cad/CMG-06_飞轮零件图_A3.png` | 125.6 KB | 飞轮零件图（A3，φ300×40，40Cr），PNG 预览图。 |
| `hardware/cad/CMG-06_飞轮零件图_A3.svg` | 20.4 KB | 飞轮零件图（A3，φ300×40，40Cr），SVG 矢量图。 |
| `hardware/cad/CMG-08_主轴零件图_A3.dwg` | 21.3 KB | 飞轮主轴零件图（A3，φ40×260），AutoCAD DWG（可编辑）。 |
| `hardware/cad/CMG-08_主轴零件图_A3.dxf` | 10.2 KB | 飞轮主轴零件图（A3，φ40×260），AutoCAD DXF（交换格式）。 |
| `hardware/cad/CMG-08_主轴零件图_A3.pdf` | 1.69 MB | 飞轮主轴零件图（A3，φ40×260），PDF 打印版。 |
| `hardware/cad/CMG-08_主轴零件图_A3.png` | 77.5 KB | 飞轮主轴零件图（A3，φ40×260），PNG 预览图。 |
| `hardware/cad/CMG-08_主轴零件图_A3.svg` | 11.7 KB | 飞轮主轴零件图（A3，φ40×260），SVG 矢量图。 |
| `hardware/cad/CMG机械装配图_A1.dwg` | 46.6 KB | 双框架 CMG 台架机械装配图（A1，含 BOM、技术要求和标题栏），AutoCAD DWG（可编辑）。 |
| `hardware/cad/CMG机械装配图_A1.dxf` | 98.8 KB | 双框架 CMG 台架机械装配图（A1，含 BOM、技术要求和标题栏），AutoCAD DXF（交换格式）。 |
| `hardware/cad/CMG机械装配图_A1.pdf` | 1.70 MB | 双框架 CMG 台架机械装配图（A1，含 BOM、技术要求和标题栏），PDF 打印版。 |
| `hardware/cad/CMG机械装配图_A1.png` | 404.2 KB | 双框架 CMG 台架机械装配图（A1，含 BOM、技术要求和标题栏），PNG 预览图。 |
| `hardware/cad/CMG机械装配图_A1.svg` | 130.5 KB | 双框架 CMG 台架机械装配图（A1，含 BOM、技术要求和标题栏），SVG 矢量图。 |

#### `hardware/electrical/`

电控方案：功率预算、保护配合、BOM、IO/线缆表、6 张 A2 原理图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/electrical/README.md` | 2.4 KB | 电控交付说明：电源/驱动/主控/安全/图号/复现命令。 |
| `hardware/electrical/cable_schedule.csv` | 0.9 KB | 线缆/连接器清单与线径/长度/屏蔽要求。 |
| `hardware/electrical/electrical_BOM_v1.csv` | 6.3 KB | 67 行电气 BOM（CSV）。 |
| `hardware/electrical/electrical_BOM_v1.xlsx` | 12.4 KB | 67 行电气 BOM（Excel）。 |
| `hardware/electrical/electrical_summary.json` | 3.0 KB | 电气设计汇总（功率/电流/器件数量等）。 |
| `hardware/electrical/io_map.csv` | 1.3 KB | 主控 IO/通信口分配表（电机、编码器、IMU、安全 IO）。 |
| `hardware/electrical/power_budget.csv` | 0.3 KB | 48V/24V 分项功率预算与余量。 |
| `hardware/electrical/protection_schedule.csv` | 0.8 KB | AC/48V/24V/支路保护器件与额定值配合表。 |

#### `hardware/electrical/schematics/`

6 张 A2 方案级电气原理图（SVG/PNG/PDF）与绘制规格。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/electrical/schematics/CMG-EL-01_系统电气架构图.pdf` | 1.69 MB | 系统电气架构图（A2），PDF 打印版。 |
| `hardware/electrical/schematics/CMG-EL-01_系统电气架构图.png` | 376.3 KB | 系统电气架构图（A2），PNG 预览图。 |
| `hardware/electrical/schematics/CMG-EL-01_系统电气架构图.svg` | 33.7 KB | 系统电气架构图（A2），SVG 矢量图。 |
| `hardware/electrical/schematics/CMG-EL-02A_主控板原理图（一）：电源与 MCU 核心.pdf` | 1.69 MB | 主控板原理图（一）：电源与 MCU 核心（A2），PDF 打印版。 |
| `hardware/electrical/schematics/CMG-EL-02A_主控板原理图（一）：电源与 MCU 核心.png` | 339.4 KB | 主控板原理图（一）：电源与 MCU 核心（A2），PNG 预览图。 |
| `hardware/electrical/schematics/CMG-EL-02A_主控板原理图（一）：电源与 MCU 核心.svg` | 25.2 KB | 主控板原理图（一）：电源与 MCU 核心（A2），SVG 矢量图。 |
| `hardware/electrical/schematics/CMG-EL-02B_主控板原理图（二）：通信与传感器接口.pdf` | 1.69 MB | 主控板原理图（二）：通信与传感器接口（A2），PDF 打印版。 |
| `hardware/electrical/schematics/CMG-EL-02B_主控板原理图（二）：通信与传感器接口.png` | 366.1 KB | 主控板原理图（二）：通信与传感器接口（A2），PNG 预览图。 |
| `hardware/electrical/schematics/CMG-EL-02B_主控板原理图（二）：通信与传感器接口.svg` | 29.8 KB | 主控板原理图（二）：通信与传感器接口（A2），SVG 矢量图。 |
| `hardware/electrical/schematics/CMG-EL-02C_主控板原理图（三）：安全 IO 与模拟量.pdf` | 1.69 MB | 主控板原理图（三）：安全 IO 与模拟量（A2），PDF 打印版。 |
| `hardware/electrical/schematics/CMG-EL-02C_主控板原理图（三）：安全 IO 与模拟量.png` | 330.8 KB | 主控板原理图（三）：安全 IO 与模拟量（A2），PNG 预览图。 |
| `hardware/electrical/schematics/CMG-EL-02C_主控板原理图（三）：安全 IO 与模拟量.svg` | 19.7 KB | 主控板原理图（三）：安全 IO 与模拟量（A2），SVG 矢量图。 |
| `hardware/electrical/schematics/CMG-EL-03_电源分配与安全保护原理图.pdf` | 1.69 MB | 电源分配与安全保护原理图（A2），PDF 打印版。 |
| `hardware/electrical/schematics/CMG-EL-03_电源分配与安全保护原理图.png` | 297.4 KB | 电源分配与安全保护原理图（A2），PNG 预览图。 |
| `hardware/electrical/schematics/CMG-EL-03_电源分配与安全保护原理图.svg` | 25.3 KB | 电源分配与安全保护原理图（A2），SVG 矢量图。 |
| `hardware/electrical/schematics/CMG-EL-04_电机驱动与反馈接线图.pdf` | 1.69 MB | 电机驱动与反馈接线图（A2），PDF 打印版。 |
| `hardware/electrical/schematics/CMG-EL-04_电机驱动与反馈接线图.png` | 306.4 KB | 电机驱动与反馈接线图（A2），PNG 预览图。 |
| `hardware/electrical/schematics/CMG-EL-04_电机驱动与反馈接线图.svg` | 21.2 KB | 电机驱动与反馈接线图（A2），SVG 矢量图。 |
| `hardware/electrical/schematics/_drawing_spec.md` | 1.2 KB | 6 张 A2 原理图的图面/图号/符号绘制规格。 |

#### `hardware/mech/`

机械选型、强度/质量/转速计算与设计汇总。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `hardware/mech/bom_table.md` | 1.9 KB | 21 项机械 BOM 的 Markdown 速查版。 |
| `hardware/mech/calculations.md` | 1.1 KB | 机械计算：飞轮惯量/转速、轴承载荷、电机裕量、框架强度/质量口径。 |
| `hardware/mech/component_sizing.csv` | 0.9 KB | 飞轮/电机/减速器/轴承等选型计算表。 |
| `hardware/mech/design_summary.json` | 1.5 KB | 机械设计参数汇总（尺寸、质量、h、限位等）。 |

### 3.8 `scripts/`

可复现实验、生成图表/图纸/报告、MWORKS 对比与文件索引脚本。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `scripts/build_mech_cad.py` | 21.0 KB | 生成 5 张机械图（A1 装配 + 4 张 A3 零件；DXF/SVG/PDF/PNG）。 |
| `scripts/cad_drawing.py` | 13.0 KB | 轻量 DXF/SVG 绘图封装（线、弧、文字、填充、图框、标注）。 |
| `scripts/compare_cmg_mwoks.py` | 14.0 KB | 导出 CMG .msr，生成与 Python 的角动量/力矩对比图和误差汇总。 |
| `scripts/compare_control_mwoks.py` | 10.7 KB | 导出控制 .msr，生成 PID/LQR 8 工况 MWORKS vs Python 对比。 |
| `scripts/compare_coupled_mwoks.py` | 8.9 KB | 导出耦合 .msr，生成 4 工况耦合互校图与误差。 |
| `scripts/compare_fault_mwoks.py` | 6.1 KB | 导出故障 .msr，生成 8 故障工况对比与误差汇总。 |
| `scripts/compare_innovation_mwoks.py` | 4.5 KB | 导出创新 3 工况 .msr，生成 MWORKS vs Python 对比。 |
| `scripts/compare_shiproll_mwoks.py` | 10.1 KB | 读取归档横摇 Sysplorer CSV，生成 MWORKS vs Python 对比。 |
| `scripts/electrical_design.py` | 25.1 KB | 电气计算：功率预算/BOM/保护/启动时序与 3 张图。 |
| `scripts/electrical_schematics.py` | 37.4 KB | 生成 6 张 A2 方案级原理图（SVG/PNG/PDF）。 |
| `scripts/export_mwoks_cmg.py` | 4.4 KB | 把 CMG 的 Sysplorer .msr 解析为 CSV 并复制 raw。 |
| `scripts/export_ship_roll_baseline.py` | 13.9 KB | 运行/整理横摇 4 工况到 results/ship_roll_baseline。 |
| `scripts/generate_file_index.py` | 43.5 KB | 扫描全项目并生成本索引文档（自动列出所有目录和文件）。 |
| `scripts/generate_file_index_docx.py` | 9.3 KB | 把 docs/project_file_index.md 转换为带重复表头、页码和标题层级的 Word 版索引。 |
| `scripts/innovation_study.py` | 20.0 KB | 频率/飞轮/初始角/奇异网格/控制器对比与 MPC 研究主脚本。 |
| `scripts/mechanical_design.py` | 17.2 KB | 机械计算、BOM 与 3 张设计图。 |
| `scripts/run_cmg_validation.py` | 28.4 KB | CMG 本体验证：数据、汇总、5 张图与 README。 |
| `scripts/simulation_analysis.py` | 11.3 KB | 汇总全项目关键数字、实验矩阵与 3 张分析图。 |

### 3.9 `tests/`

pytest/unittest 自动化测试（51 项）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `tests/test_cmg.py` | 8.5 KB | 10 项 CMG 本体数值自检（力矩映射、有限差分、奇异值等）。 |
| `tests/test_controllers.py` | 7.6 KB | 11 项 PID/LQR/分配器/约束/能量测试。 |
| `tests/test_coupled_system.py` | 7.7 KB | 9 项耦合模型/符号/能量/限幅测试。 |
| `tests/test_electrical.py` | 2.8 KB | 电气计算、BOM、保护与上电逻辑测试。 |
| `tests/test_fault_tolerant.py` | 3.9 KB | 故障诊断、容错重构与模式切换测试。 |
| `tests/test_innovation.py` | 2.8 KB | 创新算法测试（分配器、MPC、初始角/奇异性相关）。 |
| `tests/test_ship_roll.py` | 3.0 KB | 4 项横摇基础测试（固有周期、衰减、规则波稳态、JONSWAP 归一化）。 |

### 3.10 `visualization/`

Python 绘图模块（横摇、耦合、控制响应）。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `visualization/__init__.py` | 0.0 KB | visualization 包标记。 |
| `visualization/control_response.py` | 6.1 KB | PID/LQR 控制响应、约束、误差与能量图。 |
| `visualization/coupled_response.py` | 6.3 KB | 船-CMG 耦合响应、能量、控制状态与汇总图。 |
| `visualization/roll_response.py` | 3.2 KB | 第一版横摇 3 栏响应曲线绘图。 |

### 3.11 `archive/`

已被替代但保留溯源价值的历史资产；不参与当前主线复现，详见 archive/README.md。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/README.md` | 1.9 KB | 历史资产归档说明和旧路径→新路径对应表。 |

#### `archive/early_blender_demo/`

旧版 Blender 演示（180 mm 深外框）；当前三维以 hardware/3d/ 为准。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/early_blender_demo/CMG_dual_frame_demo.blend` | 184.5 KB | 旧版 Blender 场景（含 8 s 动画）。 |
| `archive/early_blender_demo/CMG_dual_frame_demo.glb` | 1.05 MB | 旧版带关键帧动画的 GLB。 |
| `archive/early_blender_demo/README.md` | 3.7 KB | 旧版 Blender 演示的说明（尺寸已过时，保留作展示/溯源）。 |
| `archive/early_blender_demo/build_cmg_demo.py` | 16.8 KB | 旧版 Blender 场景重建脚本（180 mm 深外框）。 |

#### `archive/early_blender_demo/renders/`

旧版 Blender 演示的 MP4 与 3 张静帧。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/early_blender_demo/renders/CMG_dual_frame_demo.mp4` | 1.10 MB | 旧版 1280×720、24 fps、8 s 演示视频。 |
| `archive/early_blender_demo/renders/CMG_pose_01_neutral.png` | 1.54 MB | 旧版中性姿态静帧。 |
| `archive/early_blender_demo/renders/CMG_pose_02_yaw_inner.png` | 1.54 MB | 旧版外框偏航+内框滚转静帧。 |
| `archive/early_blender_demo/renders/CMG_pose_03_opposite.png` | 1.51 MB | 旧版反向极限姿态静帧。 |

#### `archive/legacy_cad/`

旧版 180 mm 深外框装配图、三视图预览和备份。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/legacy_cad/CMG_双框架机构_三视图_预览.png` | 143.5 KB | 旧版三视图预览图。 |
| `archive/legacy_cad/CMG_双框架装配图_A1.bak` | 52.0 KB | 旧版 A1 装配图备份（AutoCAD 自动备份）。 |
| `archive/legacy_cad/CMG_双框架装配图_A1.dwg` | 56.1 KB | 旧版 180 mm 深外框 A1 装配图（AutoCAD 可编辑）。 |
| `archive/legacy_cad/CMG_双框架装配图_A1.dxf` | 100.0 KB | 旧版 A1 装配图 DXF。 |
| `archive/legacy_cad/CMG_双框架装配图_A1.pdf` | 226.6 KB | 旧版 A1 装配图 PDF 预览。 |

#### `archive/legacy_ship_roll/`

旧版横摇脚本/早期 MWORKS 验证的原始输出。

#### `archive/legacy_ship_roll/processed/`

旧版 simulation_runner 直接输出的横摇时域 CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/legacy_ship_roll/processed/roll_response_free_decay.csv` | 56.2 KB | 旧版横摇运行 CSV（roll_response_free_decay.csv），与整理版 results/ship_roll_baseline 内容对应。 |
| `archive/legacy_ship_roll/processed/roll_response_irregular.csv` | 126.8 KB | 旧版横摇运行 CSV（roll_response_irregular.csv），与整理版 results/ship_roll_baseline 内容对应。 |
| `archive/legacy_ship_roll/processed/roll_response_regular.csv` | 126.5 KB | 旧版横摇运行 CSV（roll_response_regular.csv），与整理版 results/ship_roll_baseline 内容对应。 |
| `archive/legacy_ship_roll/processed/roll_response_regular_resonant.csv` | 255.8 KB | 旧版横摇运行 CSV（roll_response_regular_resonant.csv），与整理版 results/ship_roll_baseline 内容对应。 |

#### `archive/legacy_ship_roll/results_data/`

旧版 MWORKS 横摇验证导出的 3 个 Sysplorer CSV。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/legacy_ship_roll/results_data/FreeDecayTest.csv` | 378.6 KB | 旧版横摇运行 CSV（FreeDecayTest.csv），与整理版 results/ship_roll_baseline 内容对应。 |
| `archive/legacy_ship_roll/results_data/RegularWaveResonantTest.csv` | 2.44 MB | 旧版横摇运行 CSV（RegularWaveResonantTest.csv），与整理版 results/ship_roll_baseline 内容对应。 |
| `archive/legacy_ship_roll/results_data/RegularWaveTest.csv` | 1.15 MB | 旧版横摇运行 CSV（RegularWaveTest.csv），与整理版 results/ship_roll_baseline 内容对应。 |

#### `archive/legacy_ship_roll/results_figures/`

旧版横摇 Python/MWORKS 曲线图。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/legacy_ship_roll/results_figures/mwoks_01_free_decay_phi0-5deg.png` | 65.0 KB | 旧版横摇曲线图（mwoks_01_free_decay_phi0-5deg.png），保留用于溯源。 |
| `archive/legacy_ship_roll/results_figures/mwoks_02_regular_wave_H2m_T8s.png` | 89.5 KB | 旧版横摇曲线图（mwoks_02_regular_wave_H2m_T8s.png），保留用于溯源。 |
| `archive/legacy_ship_roll/results_figures/mwoks_04_resonant_wave_H2m_Tn11p65s.png` | 99.9 KB | 旧版横摇曲线图（mwoks_04_resonant_wave_H2m_Tn11p65s.png），保留用于溯源。 |
| `archive/legacy_ship_roll/results_figures/roll_response_free_decay.png` | 108.3 KB | 旧版横摇曲线图（roll_response_free_decay.png），保留用于溯源。 |
| `archive/legacy_ship_roll/results_figures/roll_response_irregular.png` | 332.2 KB | 旧版横摇曲线图（roll_response_irregular.png），保留用于溯源。 |
| `archive/legacy_ship_roll/results_figures/roll_response_regular.png` | 315.8 KB | 旧版横摇曲线图（roll_response_regular.png），保留用于溯源。 |
| `archive/legacy_ship_roll/results_figures/roll_response_regular_resonant.png` | 367.8 KB | 旧版横摇曲线图（roll_response_regular_resonant.png），保留用于溯源。 |

#### `archive/legacy_ship_roll/results_tables/`

旧版横摇汇总 JSON。

| 文件 | 类型/大小 | 作用 |
|---|---:|---|
| `archive/legacy_ship_roll/results_tables/roll_summary_free_decay.json` | 1.4 KB | 旧版横摇摘要 JSON（roll_summary_free_decay.json），保留用于溯源。 |
| `archive/legacy_ship_roll/results_tables/roll_summary_irregular.json` | 1.8 KB | 旧版横摇摘要 JSON（roll_summary_irregular.json），保留用于溯源。 |
| `archive/legacy_ship_roll/results_tables/roll_summary_regular.json` | 1.6 KB | 旧版横摇摘要 JSON（roll_summary_regular.json），保留用于溯源。 |
| `archive/legacy_ship_roll/results_tables/roll_summary_regular_resonant.json` | 1.6 KB | 旧版横摇摘要 JSON（roll_summary_regular_resonant.json），保留用于溯源。 |

## 4. 维护约定

- 新增/移动文件后执行 `python scripts/generate_file_index.py` 更新索引；
- 当前阶段结果放 `results/<stage>/`，每阶段保留 `README.md`、`data/`、`figures/`、`tables/`（按需）；
- 替代方案放入 `archive/` 并在 `archive/README.md` 写清替代关系；
- 报告/PPT 使用 `results/` 整理版和 `hardware/3d/` 当前模型，不引用 `archive/` 旧资产。

---

*自动生成：414 个文件，82 个目录。*
