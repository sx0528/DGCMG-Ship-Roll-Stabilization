#!/usr/bin/env python3
"""Generate docs/project_file_index.md with a description of every file/folder.

Run from the project root:
    python scripts/generate_file_index.py
"""
from __future__ import annotations

from pathlib import Path
from collections import defaultdict
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "project_file_index.md"
EXCLUDE = {".git", "__pycache__", ".pytest_cache"}

DIR_DESC = {
    "archive": "已被替代但保留溯源价值的历史资产；不参与当前主线复现，详见 archive/README.md。",
    "archive/early_blender_demo": "旧版 Blender 演示（180 mm 深外框）；当前三维以 hardware/3d/ 为准。",
    "archive/early_blender_demo/renders": "旧版 Blender 演示的 MP4 与 3 张静帧。",
    "archive/legacy_cad": "旧版 180 mm 深外框装配图、三视图预览和备份。",
    "archive/legacy_ship_roll": "旧版横摇脚本/早期 MWORKS 验证的原始输出。",
    "archive/legacy_ship_roll/processed": "旧版 simulation_runner 直接输出的横摇时域 CSV。",
    "archive/legacy_ship_roll/results_data": "旧版 MWORKS 横摇验证导出的 3 个 Sysplorer CSV。",
    "archive/legacy_ship_roll/results_figures": "旧版横摇 Python/MWORKS 曲线图。",
    "archive/legacy_ship_roll/results_tables": "旧版横摇汇总 JSON。",
    "controllers": "控制算法：PID、LQR、单台双框架 CMG 力矩分配、外框位置伺服。",
    "docs": "项目文档与报告入口；按大赛模板撰写的全项目报告和阶段说明。",
    "docs/cmg_model": "阶段 1 CMG 建模过程与 MWORKS 互校说明。",
    "docs/figures": "仅保留被 WPS 占用的研究方案副本（清理中）；正式方案见 docs/reference/。",
    "docs/reference": "用户提供的原始研究方案与说明。",
    "docs/templates": "大赛报告模板与模板说明。",
    "hardware": "机械与电控硬件交付包（台架配置）。",
    "hardware/3d": "当前台架三维模型（Blender .blend/.glb、渲染图、动画、重建脚本）。",
    "hardware/3d/renders": "当前三张 1600×900 报告/PPT 用渲染图。",
    "hardware/bom": "机械 BOM（21 项，CSV/XLSX）。",
    "hardware/cad": "CMG-ME-001 机械装配图与零件图（A1/A3；DWG/DXF/PDF/PNG/SVG）。",
    "hardware/electrical": "电控方案：功率预算、保护配合、BOM、IO/线缆表、6 张 A2 原理图。",
    "hardware/electrical/schematics": "6 张 A2 方案级电气原理图（SVG/PNG/PDF）与绘制规格。",
    "hardware/mech": "机械选型、强度/质量/转速计算与设计汇总。",
    "modelica": "MWORKS Sysplorer 2026b 的 Modelica 模型包及运行说明。",
    "models": "Python 物理模型：船舶横摇、飞轮、框架、双框架 CMG、耦合与受控耦合。",
    "results": "当前有效的分阶段结果（原始/导出数据、汇总表、300 dpi 图、阶段 README）。",
    "results/cmg_model": "阶段 1：双框架 CMG 本体 Python 验证（16 个文件）。",
    "results/cmg_model/data": "CMG 验证的 CSV 数值数据。",
    "results/cmg_model/figures": "CMG 验证的 5 张报告级图表。",
    "results/cmg_model/tables": "CMG 参数、机动汇总、奇异值与数值自检 JSON/CSV。",
    "results/coupled_control": "阶段 3：PID/LQR 与力矩分配、约束、能量验证（22 个文件）。",
    "results/coupled_control/data": "12 个控制工况的 120 s 时域 CSV。",
    "results/coupled_control/figures": "控制对比、约束曲线与能量平衡图。",
    "results/coupled_ship_cmg": "阶段 2：船-CMG 四状态耦合与尺度效应（18 个文件）。",
    "results/coupled_ship_cmg/data": "8 个耦合工况的时域 CSV。",
    "results/coupled_ship_cmg/figures": "自由衰减/规则波、控制状态、能量平衡与汇总图。",
    "results/electrical_system": "电气计算图表（由 scripts/electrical_design.py 生成）。",
    "results/electrical_system/figures": "功率预算、保护配合、上电时序 3 张图。",
    "results/fault_tolerant": "阶段 6：故障诊断、容错运行与性能对比（28 个文件）。",
    "results/fault_tolerant/data": "9 个工况的时域 CSV 与诊断 JSON。",
    "results/fault_tolerant/figures": "故障对比、健康残差、性能、模式与检测时间图。",
    "results/innovation_study": "创新研究：频率/飞轮/初始角/奇异性/MPC（18 个文件）。",
    "results/innovation_study/data": "频率、h、Js、初始角、奇异网格与控制器对比数据。",
    "results/innovation_study/figures": "创新研究 5 张报告级图表。",
    "results/mechanical_design": "机械计算图表（由 scripts/mechanical_design.py 生成）。",
    "results/mechanical_design/figures": "飞轮转速-角动量、电机裕量、质量预算 3 张图。",
    "results/modelica_validation_cmg": "阶段 1 MWORKS/Sysplorer 与 Python 的 CMG 互校结果。",
    "results/modelica_validation_cmg/data": "3 个 CMG 测试台的 Sysplorer 导出 CSV。",
    "results/modelica_validation_cmg/figures": "CMG 力矩、角动量、误差、奇异与零姿态对比图。",
    "results/modelica_validation_cmg/raw": "Sysplorer 原始 Result.msr（HDF5 兼容）。",
    "results/modelica_validation_cmg/tables": "CMG 互校误差汇总。",
    "results/modelica_validation_control": "阶段 3 MWORKS 控制互校（8 个测试台）。",
    "results/modelica_validation_control/data": "Sysplorer 导出的 8 个控制测试台 CSV。",
    "results/modelica_validation_control/figures": "PID/LQR、自由衰减与误差汇总对比图。",
    "results/modelica_validation_control/raw": "Sysplorer 原始 Result.msr（8 个）。",
    "results/modelica_validation_coupled": "阶段 2 MWORKS 耦合互校（4 个测试台）。",
    "results/modelica_validation_coupled/data": "Sysplorer 导出的 4 个耦合测试台 CSV。",
    "results/modelica_validation_coupled/figures": "耦合横摇、框架状态、角动量与误差图。",
    "results/modelica_validation_coupled/raw": "Sysplorer 原始 Result.msr（4 个）。",
    "results/modelica_validation_fault": "阶段 6 MWORKS 故障/容错互校（8 个测试台）。",
    "results/modelica_validation_fault/data": "Sysplorer 导出的 8 个故障测试台 CSV。",
    "results/modelica_validation_fault/figures": "故障工况 MWORKS vs Python 对比图。",
    "results/modelica_validation_fault/raw": "Sysplorer 原始 Result.msr（8 个）。",
    "results/modelica_validation_innovation": "阶段 7 MWORKS 创新代表工况互校（T=12 s、h=500、β0=90°）。",
    "results/modelica_validation_innovation/data": "Sysplorer 导出的 3 个代表测试台 CSV。",
    "results/modelica_validation_innovation/figures": "3 个代表工况对比图。",
    "results/modelica_validation_innovation/python_data": "与上述 3 个工况一一对应的 Python 基准 CSV。",
    "results/modelica_validation_innovation/raw": "Sysplorer 原始 Result.msr（3 个）。",
    "results/modelica_validation_shiproll": "初版 MWORKS 横摇互校（自由衰减/规则波/共振）。",
    "results/modelica_validation_shiproll/figures": "3 张 MWORKS vs Python 横摇对比图。",
    "results/modelica_validation_shiproll/tables": "MWORKS 横摇互校误差 CSV。",
    "results/ship_roll_baseline": "横摇基准（4 个标准工况 + 汇总；报告/PPT 使用版）。",
    "results/ship_roll_baseline/data": "编号 01–04 的时域 CSV。",
    "results/ship_roll_baseline/figures": "编号 01–04 的响应曲线与 05 汇总柱状图。",
    "results/ship_roll_baseline/tables": "各工况摘要 JSON 与 05 全工况汇总表。",
    "results/simulation_analysis": "全项目仿真分析汇总（全尺寸/缩比/故障/互校）。",
    "results/simulation_analysis/figures": "3 张汇总图（控制/故障/MWORKS 误差包络）。",
    "results/simulation_analysis/tables": "实验矩阵与 MWORKS 验证汇总表。",
    "scripts": "可复现实验、生成图表/图纸/报告、MWORKS 对比与文件索引脚本。",
    "simulation": "仿真运行器、参数、波浪模型、控制/故障/创新/调试算法。",
    "tests": "pytest/unittest 自动化测试（51 项）。",
    "visualization": "Python 绘图模块（横摇、耦合、控制响应）。",
}

FILE_DESC = {
    "results/README.md": "results 根目录总览：各阶段结果目录、用途与当前/归档边界。",
    "results/simulation_analysis/README.md": "全项目仿真分析汇总说明：3 张横向汇总图、2 张表的来源与重生成方法。",
    "results/modelica_validation_innovation/README.md": "创新研究 3 个代表工况的 MWORKS 互校说明、输入与误差。",
    ".gitignore": "Git 忽略规则（Python 缓存、虚拟环境、系统文件、*.blend1 等）。",
    "LICENSE": "MIT License。",
    "results/modelica_validation_shiproll/tables/mwoks_vs_python_summary.csv": "初版横摇 MWORKS vs Python 互校汇总 CSV（3 个标准工况的最大绝对误差与相对误差）。",
    "README.md": "项目总入口：目录、阶段结果、运行命令与报告索引。",
    "docs/project_file_index.md": "本文件：逐目录、逐文件说明全项目结构与用途（由 scripts/generate_file_index.py 生成）。",
    "docs/project_file_index.docx": "项目文件索引 Word 版：按 Markdown 索引排版的目录表、文件表和用途说明（由 scripts/generate_file_index_docx.py 生成）。",
    "docs/basic_control.md": "阶段 3 控制设计说明：PID/LQR/MPC、力矩分配、约束、能量与 MWORKS 互校。",
    "docs/coupled_system_model.md": "阶段 2 船-CMG 耦合方程、符号/能量验证、结果与局限。",
    "docs/electrical_system.md": "阶段 5 电控方案：主控、驱动、电源、安全、BOM 与原理图。",
    "docs/fault_tolerant_control.md": "阶段 6 故障诊断/容错设计、阈值、性能与边界。",
    "docs/mechanical_design.md": "阶段 4 机械设计：飞轮、双框架、轴承、电机、BOM、图纸与强度/质量口径。",
    "docs/final_verification_report.md": "阶段 6 最终验证报告 Markdown：全项目验证结论与边界。",
    "docs/final_verification_report.docx": "阶段 6 最终验证报告 Word 版。",
    "docs/innovation_study.md": "阶段 7 创新研究专题报告 Markdown（频率、飞轮、初始角、奇异性、MPC）。",
    "docs/innovation_study.docx": "阶段 7 创新研究专题报告 Word 版。",
    "docs/simulation_experiment_report.md": "全项目仿真分析报告 Markdown（按大赛模板，含 10 张附图源）。",
    "docs/simulation_experiment_report.docx": "全项目仿真分析报告 Word 版（252 段、11 表、10 图、带标题层级）。",
    "docs/cmg_model/CMG建模过程详解.md": "CMG 本体建模过程、方程/符号、组件实现与验证步骤。",
    "docs/cmg_model/MWORKS建模验证.md": "CMG 的 MWORKS/Sysplorer 建模与 Python 互校说明。",
    "docs/reference/README.md": "原始研究方案说明与来源。",
    "docs/reference/双框架CMG船舶减摇完整研究方案.docx": "用户提供的原始研究方案（各阶段任务与参数口径依据）。",
    "docs/templates/README.md": "大赛报告模板的来源与用途说明。",
    "docs/templates/competition_report_template.docx": "大赛《仿真分析报告》官方模板（下载自用户提供文件，仅作格式参考）。",
    "docs/figures/双框架CMG船舶减摇完整研究方案.docx": "与 docs/reference/ 重复的研究方案副本；WPS 关闭后可删除该目录。",
    "archive/README.md": "历史资产归档说明和旧路径→新路径对应表。",
    "archive/legacy_cad/CMG_双框架装配图_A1.bak": "旧版 A1 装配图备份（AutoCAD 自动备份）。",
    "archive/legacy_cad/CMG_双框架装配图_A1.dwg": "旧版 180 mm 深外框 A1 装配图（AutoCAD 可编辑）。",
    "archive/legacy_cad/CMG_双框架装配图_A1.dxf": "旧版 A1 装配图 DXF。",
    "archive/legacy_cad/CMG_双框架装配图_A1.pdf": "旧版 A1 装配图 PDF 预览。",
    "archive/legacy_cad/CMG_双框架机构_三视图_预览.png": "旧版三视图预览图。",
    "archive/early_blender_demo/README.md": "旧版 Blender 演示的说明（尺寸已过时，保留作展示/溯源）。",
    "archive/early_blender_demo/build_cmg_demo.py": "旧版 Blender 场景重建脚本（180 mm 深外框）。",
    "archive/early_blender_demo/CMG_dual_frame_demo.blend": "旧版 Blender 场景（含 8 s 动画）。",
    "archive/early_blender_demo/CMG_dual_frame_demo.glb": "旧版带关键帧动画的 GLB。",
    "archive/early_blender_demo/renders/CMG_dual_frame_demo.mp4": "旧版 1280×720、24 fps、8 s 演示视频。",
    "archive/early_blender_demo/renders/CMG_pose_01_neutral.png": "旧版中性姿态静帧。",
    "archive/early_blender_demo/renders/CMG_pose_02_yaw_inner.png": "旧版外框偏航+内框滚转静帧。",
    "archive/early_blender_demo/renders/CMG_pose_03_opposite.png": "旧版反向极限姿态静帧。",
    "controllers/__init__.py": "controllers 包标记。",
    "controllers/pid.py": "带抗积分饱和的 PID 力矩控制器。",
    "controllers/lqr.py": "LQR 增益求解与状态反馈控制器。",
    "controllers/allocator.py": "单台双框架 CMG 的力矩分配、角度/速率/奇异约束。",
    "controllers/gimbal_pd.py": "外框位置伺服 + 内框回零 + 速率/角度限幅控制器。",
    "models/__init__.py": "models 包标记。",
    "models/ship_roll.py": "1-DOF 船舶横摇 ODE 右端项与 solve_ivp 封装。",
    "models/flywheel.py": "飞轮参数、转动惯量 Js/Jt、角动量与转速换算。",
    "models/gimbal.py": "框架旋转矩阵、坐标轴、运动学。",
    "models/dgcmg.py": "双框架 CMG 角动量、力矩映射、反作用力矩与限位。",
    "models/cmg.py": "CMG 公开兼容入口，转发 dgcmg 的实现。",
    "models/coupled_system.py": "四状态船-CMG 耦合 ODE、横摇力矩、能量项与 1:1000 缩比参数。",
    "models/controlled_coupled.py": "六状态受控耦合方程（含累计功），供 PID/LQR/MPC 控制。",
    "simulation/__init__.py": "simulation 包标记。",
    "simulation/parameters.py": "船体参数 dataclass、固有周期/阻尼/有效惯量计算。",
    "simulation/wave_disturbance.py": "规则波、JONSWAP 不规则波、波面升高与波浪力矩。",
    "simulation/simulation_runner.py": "第一版横摇命令行仿真入口（写 raw_run 与整理版）。",
    "simulation/coupled_runner.py": "船-CMG 耦合 8 工况批量运行器（CSV/JSON/图）。",
    "simulation/control_runner.py": "PID/LQR/MPC 控制 12 工况批量运行器。",
    "simulation/fault_tolerant.py": "故障注入、残差诊断、FTT 模式机与容错控制器。",
    "simulation/fault_tolerant_runner.py": "健康/外框卡滞/传感器冻结/飞轮退化 8 工况运行器。",
    "simulation/innovation.py": "奇异感知分配器与有限时域 MPC 等创新算法。",
    "simulation/commissioning.py": "整机调试台架模型与控制（4 类调试+联合仿真）。",
    "tests/test_ship_roll.py": "4 项横摇基础测试（固有周期、衰减、规则波稳态、JONSWAP 归一化）。",
    "tests/test_cmg.py": "10 项 CMG 本体数值自检（力矩映射、有限差分、奇异值等）。",
    "tests/test_coupled_system.py": "9 项耦合模型/符号/能量/限幅测试。",
    "tests/test_controllers.py": "11 项 PID/LQR/分配器/约束/能量测试。",
    "tests/test_fault_tolerant.py": "故障诊断、容错重构与模式切换测试。",
    "tests/test_innovation.py": "创新算法测试（分配器、MPC、初始角/奇异性相关）。",
    "tests/test_electrical.py": "电气计算、BOM、保护与上电逻辑测试。",
    "visualization/__init__.py": "visualization 包标记。",
    "visualization/roll_response.py": "第一版横摇 3 栏响应曲线绘图。",
    "visualization/coupled_response.py": "船-CMG 耦合响应、能量、控制状态与汇总图。",
    "visualization/control_response.py": "PID/LQR 控制响应、约束、误差与能量图。",
    "modelica/README.md": "Modelica 各包/测试台说明、加载顺序、Sysplorer 仿真与导出命令。",
    "modelica/ShipRoll.mo": "线性 1-DOF 横摇包（自由衰减/规则波/共振测试台）。",
    "modelica/CMG.mo": "双框架 CMG 本体包（机动/零姿态/奇异扫描测试台）。",
    "modelica/CoupledShipCMG.mo": "船-CMG 耦合包（4 个互校测试台）。",
    "modelica/CoupledShipCMGControl.mo": "PID/LQR 受控耦合包（8 个互校测试台）。",
    "modelica/CMGFaultTolerant.mo": "故障诊断/容错 FTT 包（8 个互校测试台）。",
    "modelica/CMGInnovationStudy.mo": "创新代表工况包（T=12 s、h=500、β0=90° 3 个互校测试台）。",
    "hardware/README.md": "硬件交付总入口：机械/电控/三维/安全提示。",
    "hardware/mech/calculations.md": "机械计算：飞轮惯量/转速、轴承载荷、电机裕量、框架强度/质量口径。",
    "hardware/mech/bom_table.md": "21 项机械 BOM 的 Markdown 速查版。",
    "hardware/mech/component_sizing.csv": "飞轮/电机/减速器/轴承等选型计算表。",
    "hardware/mech/design_summary.json": "机械设计参数汇总（尺寸、质量、h、限位等）。",
    "hardware/bom/CMG_BOM_v1.csv": "21 项机械 BOM（CSV，供脚本/表格导入）。",
    "hardware/bom/CMG_BOM_v1.xlsx": "21 项机械 BOM（Excel 可编辑）。",
    "hardware/electrical/README.md": "电控交付说明：电源/驱动/主控/安全/图号/复现命令。",
    "hardware/electrical/cable_schedule.csv": "线缆/连接器清单与线径/长度/屏蔽要求。",
    "hardware/electrical/electrical_BOM_v1.csv": "67 行电气 BOM（CSV）。",
    "hardware/electrical/electrical_BOM_v1.xlsx": "67 行电气 BOM（Excel）。",
    "hardware/electrical/electrical_summary.json": "电气设计汇总（功率/电流/器件数量等）。",
    "hardware/electrical/io_map.csv": "主控 IO/通信口分配表（电机、编码器、IMU、安全 IO）。",
    "hardware/electrical/power_budget.csv": "48V/24V 分项功率预算与余量。",
    "hardware/electrical/protection_schedule.csv": "AC/48V/24V/支路保护器件与额定值配合表。",
    "hardware/electrical/schematics/_drawing_spec.md": "6 张 A2 原理图的图面/图号/符号绘制规格。",
    "hardware/3d/README.md": "当前台架三维模型说明、重建命令、层级与用途边界。",
    "hardware/3d/build_cmg_demo.py": "用 Blender 5.3 重建当前 320 mm 深外框模型并输出 .blend/.glb/渲染图/动画。",
    "hardware/3d/CMG_dual_frame_demo.blend": "当前台架 CMG 可编辑 Blender 场景（含 8 s 动画）。",
    "hardware/3d/CMG_dual_frame_demo.glb": "当前台架 CMG 带关键帧动画 GLB。",
    "hardware/3d/renders/CMG_pose_01_neutral.png": "当前模型中性姿态 1600×900 渲染。",
    "hardware/3d/renders/CMG_pose_02_yaw_inner.png": "当前模型外框偏航+内框滚转姿态渲染。",
    "hardware/3d/renders/CMG_pose_03_opposite.png": "当前模型反向极限姿态渲染。",
    "scripts/build_mech_cad.py": "生成 5 张机械图（A1 装配 + 4 张 A3 零件；DXF/SVG/PDF/PNG）。",
    "scripts/cad_drawing.py": "轻量 DXF/SVG 绘图封装（线、弧、文字、填充、图框、标注）。",
    "scripts/compare_cmg_mwoks.py": "导出 CMG .msr，生成与 Python 的角动量/力矩对比图和误差汇总。",
    "scripts/compare_control_mwoks.py": "导出控制 .msr，生成 PID/LQR 8 工况 MWORKS vs Python 对比。",
    "scripts/compare_coupled_mwoks.py": "导出耦合 .msr，生成 4 工况耦合互校图与误差。",
    "scripts/compare_fault_mwoks.py": "导出故障 .msr，生成 8 故障工况对比与误差汇总。",
    "scripts/compare_innovation_mwoks.py": "导出创新 3 工况 .msr，生成 MWORKS vs Python 对比。",
    "scripts/compare_shiproll_mwoks.py": "读取归档横摇 Sysplorer CSV，生成 MWORKS vs Python 对比。",
    "scripts/electrical_design.py": "电气计算：功率预算/BOM/保护/启动时序与 3 张图。",
    "scripts/electrical_schematics.py": "生成 6 张 A2 方案级原理图（SVG/PNG/PDF）。",
    "scripts/export_mwoks_cmg.py": "把 CMG 的 Sysplorer .msr 解析为 CSV 并复制 raw。",
    "scripts/export_ship_roll_baseline.py": "运行/整理横摇 4 工况到 results/ship_roll_baseline。",
    "scripts/innovation_study.py": "频率/飞轮/初始角/奇异网格/控制器对比与 MPC 研究主脚本。",
    "scripts/mechanical_design.py": "机械计算、BOM 与 3 张设计图。",
    "scripts/run_cmg_validation.py": "CMG 本体验证：数据、汇总、5 张图与 README。",
    "scripts/simulation_analysis.py": "汇总全项目关键数字、实验矩阵与 3 张分析图。",
    "scripts/generate_file_index.py": "扫描全项目并生成本索引文档（自动列出所有目录和文件）。",
    "scripts/generate_file_index_docx.py": "把 docs/project_file_index.md 转换为带重复表头、页码和标题层级的 Word 版索引。",
}

CAD_NAMES = {
    "CMG机械装配图_A1": "双框架 CMG 台架机械装配图（A1，含 BOM、技术要求和标题栏）",
    "CMG-04_外框架零件图_A3": "外框架焊接件零件图（A3，440×320×348）",
    "CMG-05_内框架零件图_A3": "内框架加工件零件图（A3，350×190×230）",
    "CMG-06_飞轮零件图_A3": "飞轮零件图（A3，φ300×40，40Cr）",
    "CMG-08_主轴零件图_A3": "飞轮主轴零件图（A3，φ40×260）",
}

FORMAT_DESC = {
    ".dwg": "AutoCAD DWG（可编辑）",
    ".dxf": "AutoCAD DXF（交换格式）",
    ".pdf": "PDF 打印版",
    ".png": "PNG 预览图",
    ".svg": "SVG 矢量图",
}

ELEC_NAMES = {
    "CMG-EL-01_系统电气架构图": "系统电气架构图（A2）",
    "CMG-EL-02A_主控板原理图（一）：电源与 MCU 核心": "主控板原理图（一）：电源与 MCU 核心（A2）",
    "CMG-EL-02B_主控板原理图（二）：通信与传感器接口": "主控板原理图（二）：通信与传感器接口（A2）",
    "CMG-EL-02C_主控板原理图（三）：安全 IO 与模拟量": "主控板原理图（三）：安全 IO 与模拟量（A2）",
    "CMG-EL-03_电源分配与安全保护原理图": "电源分配与安全保护原理图（A2）",
    "CMG-EL-04_电机驱动与反馈接线图": "电机驱动与反馈接线图（A2）",
}


def explicit(rel: str) -> str | None:
    if rel in FILE_DESC:
        return FILE_DESC[rel]
    return None


def describe_results(rel: str) -> str:
    p = rel.split("/")
    stage, name = p[1], p[-1]
    stem = Path(name).stem
    suffix = Path(name).suffix.lower()
    sub = p[2] if len(p) > 3 else ""
    if name == "README.md":
        return f"{stage} 阶段结果说明（数据字典、图注、复现命令、口径与边界）。"
    if sub == "data":
        if stage == "ship_roll_baseline":
            return {
                "01_free_decay_phi0-5deg_timeseries": "自由衰减（初始 5°，60 s）时域 CSV。",
                "02_regular_wave_H2m_T8s_timeseries": "规则波 H=2 m、T=8 s（120 s）时域 CSV。",
                "03_irregular_wave_Hs2m_Tp8s_seed42_timeseries": "JONSWAP 不规则波 Hs=2 m、Tp=8 s、seed=42 时域 CSV。",
                "04_resonant_wave_H2m_Tn11p65s_timeseries": "近共振规则波 H=2 m、T=Tn（240 s）时域 CSV。",
            }.get(stem, f"横摇基准时域 CSV：{name}")
        if stage == "cmg_model":
            return {
                "flywheel_speed_momentum": "飞轮转速-角动量曲线原始数据（CAD 3000 r/min 与目标 h=750 对比）。",
                "maneuver_time_series": "CMG 平滑摆角机动时域数据（h、τ_red、τ_full）。",
                "singular_values_vs_beta": "力矩映射奇异值随内框角 β 变化数据。",
                "torque_map_grid": "α–β 网格上的力矩映射/权限数值。",
            }.get(stem, f"CMG 本体验证数据：{name}")
        if stage in ("coupled_ship_cmg", "coupled_control"):
            parts = stem.split("_")
            return (
                f"{'全尺寸' if parts[1]=='full' else '1:1000 缩比'}船"
                f"{'自由衰减' if parts[0]=='free' else '规则波 H=2 m,T=8 s'} "
                f"{parts[2]} 控制 120 s 时域 CSV（φ/φ̇/α/β/力矩/能量等）。"
            )
        if stage == "fault_tolerant":
            if stem.startswith("timeseries_"):
                return f"故障容错工况 `{stem[11:]}` 时域 CSV（横摇/框架/力矩/诊断量）。"
            if stem.startswith("detection_"):
                return f"故障容错工况 `{stem[10:]}` 的诊断结果 JSON（检测标志、延迟、h 估计）。"
        if stage == "innovation_study":
            return {
                "frequency_sweep": "11 个波浪周期（6–16 s）的开环 RAO、PID/MPC 尾段最大/RMS/力矩受限占比。",
                "flywheel_h_sweep": "飞轮角动量 h=79.2–2000 N·m·s 的闭环横摇、角速度/力矩限幅扫描。",
                "flywheel_js_sweep": "飞轮自转惯量 Js=0.1–0.6 kg·m² 对应转速、动能与饱和扫描。",
                "initial_angle_sweep": "α0×β0 共 70 组网格：固定内框与奇异规避的横摇/权限对比。",
                "singularity_grid": "49×73 网格的全 3×2 力矩映射最小奇异值/条件数/横摇权限。",
                "controller_compare": "开环、PID（固定/感知）、LQR、MPC 的横摇与力矩汇总。",
            }.get(stem, f"创新研究时域 CSV：{name}（{stem}）")
        if stage.startswith("modelica_validation_") and name.endswith(".csv"):
            return f"MWORKS 导出 CSV：{name}（`{stage}` 对应测试台时域结果）。"
    if sub == "figures":
        if name == "README.md":
            return "图目录说明。"
        if stage == "ship_roll_baseline":
            return {
                "01_free_decay_phi0-5deg_response": "自由衰减响应图（横摇角）。",
                "02_regular_wave_H2m_T8s_response": "规则波 H=2 m、T=8 s 响应图（横摇/波面/波浪力矩）。",
                "03_irregular_wave_Hs2m_Tp8s_seed42_response": "不规则波响应图（横摇/波面/波浪力矩）。",
                "04_resonant_wave_H2m_Tn11p65s_response": "近共振规则波响应图（横摇/波面/波浪力矩）。",
                "05_all_cases_summary": "四工况最大横摇幅值汇总柱状图（PPT 总览图）。",
            }.get(stem, f"横摇基准图：{name}")
        if stage == "cmg_model":
            return {
                "01_flywheel_speed_vs_momentum": "飞轮角动量-转速与目标 h=750/3000 r/min 不自洽说明图。",
                "02_roll_authority_map": "α–β 网格横摇控制能力/归一化力矩系数图。",
                "03_singularity_and_output": "奇异值、奇异位形与输出力矩/力矩映射热图。",
                "04_maneuver_reduced_vs_full_torque": "平滑摆角机动：简化 vs 完整反作用力矩与框架惯量差。",
                "05_validation_checks": "数值自检误差柱状图（解析式/矩阵 vs 有限差分）。",
            }.get(stem, f"CMG 验证图：{name}")
        if stage == "coupled_ship_cmg":
            return {
                "01_free_decay_full_scale": "全尺寸自由衰减：CMG 关/PD 对比。",
                "02_free_decay_scaled": "缩比船自由衰减：CMG 关/PD 对比。",
                "03_energy_balance_free_decay_scaled": "缩比自由衰减机械能与能量平衡。",
                "04_regular_full_scale": "全尺寸规则波：CMG 关/PD（权限不足，几乎重合）。",
                "05_regular_scaled": "缩比船规则波：CMG 关/PD 对比。",
                "06_scaled_control_states": "缩比规则波：φ/α/α̇/β̇/τ 状态与控制量。",
                "07_summary_bars": "规则波横摇 RMS/峰值开/关与尺度对比柱状图。",
            }.get(stem, f"耦合结果图：{name}")
        if stage == "coupled_control":
            return {
                "01_regular_full_roll_compare": "全尺寸规则波：CMG 关/PID/LQR 对比（权限不足）。",
                "02_regular_scaled_roll_compare": "缩比船规则波：关/PID/LQR 与力矩对比。",
                "03_regular_scaled_pid_constraints": "缩比 PID：φ、α、角速度、期望/实际力矩与饱和。",
                "04_regular_scaled_lqr_constraints": "缩比 LQR：φ、α、角速度、期望/实际力矩与饱和。",
                "05_free_decay_scaled_compare": "缩比自由衰减：关/PID/LQR 对比。",
                "06_summary_bars": "控制器/尺度稳态横摇幅值汇总柱状图。",
                "07_regular_scaled_energy_balance": "缩比规则波：机械能 ΔE 与 ∫P dt 能量平衡。",
            }.get(stem, f"控制结果图：{name}")
        if stage == "fault_tolerant":
            return {
                "01_outer_stuck_compare": "外框卡滞：无 FTT/FTT 的 φ、α/β 与横摇力矩对比。",
                "02_roll_sensor_frozen_compare": "横摇角传感器冻结：无 FTT/FTT 对比。",
                "03_flywheel_degraded_compare": "飞轮角动量下降 45%：无 FTT/FTT 对比。",
                "04_healthy_residuals": "健康工况：残差监控与框架协调（无误报）。",
                "05_performance_compare": "三类故障后 40% RMS 与最大横摇对比柱状图。",
                "06_mode_timeline": "8 个台架工况的故障诊断/容错模式时间线。",
                "07_detection_time": "四类故障诊断延迟柱状图。",
            }.get(stem, f"故障容错图：{name}")
        if stage == "innovation_study":
            return {
                "01_wave_frequency": "波浪周期对开环 RAO 与 PID/MPC 闭环横摇影响。",
                "02_flywheel_parameters": "飞轮 h 与 Js 参数扫描：横摇、饱和、转速、动能。",
                "03_initial_angles": "初始 α0/β0 网格：固定内框/奇异规避横摇与最小权限。",
                "04_singularity_map": "全 3×2 力矩映射最小奇异值、横摇权限、条件数图。",
                "05_controller_compare": "控制器/分配器对比柱状图（open/PID/LQR/MPC）。",
            }.get(stem, f"创新研究图：{name}")
        if stage == "electrical_system":
            return {
                "01_power_budget": "48V 功率预算：负载 3517 W / PSU 4800 W。",
                "02_protection_coordination": "AC/48V/支路保护器件额定配合图。",
                "03_startup_sequence": "预充 4 s→主接触器→STO 释放→驱动器使能时序图。",
            }.get(stem, f"电气计算图：{name}")
        if stage == "mechanical_design":
            return {
                "01_flywheel_speed_momentum": "台架飞轮转速-角动量与全尺寸目标对比。",
                "02_motor_selection_margins": "三路电机需求/额定输出扭矩对比。",
                "03_mass_budget": "台架质量预算（合计约 134.7/134.8 kg）。",
            }.get(stem, f"机械计算图：{name}")
        if stage == "simulation_analysis":
            return {
                "01_coupled_control_comparison": "全尺寸/缩比规则波 CMG 关/PID/LQR 汇总柱状图。",
                "02_fault_tolerance_summary": "健康与外框/传感器/飞轮故障的 FTT 尾段横摇对比。",
                "03_mwoks_validation_envelope": "六阶段 MWORKS/Sysplorer 与 Python 最大偏差包络。",
            }.get(stem, f"全项目汇总图：{name}")
        if stage.startswith("modelica_validation_"):
            if "mwoks_vs_python" in name:
                case = name.replace("_mwoks_vs_python.png", "")
                return f"MWORKS/Sysplorer vs Python 对比图：`{case}`（横摇/力矩或状态）。"
            if stage == "modelica_validation_cmg":
                return {
                    "01_maneuver_tau_red_mwoks_vs_python": "简化横摇反作用力矩 τ_red 时域对比。",
                    "02_maneuver_tau_full_mwoks_vs_python": "完整反作用力矩 τ_full（含框架惯量）对比。",
                    "03_maneuver_angular_momentum_mwoks_vs_python": "角动量 H/H_red 对比。",
                    "04_maneuver_torque_error": "CMG 力矩时域绝对误差（对数坐标）。",
                    "05_singularity_sweep_mwoks_vs_python": "奇异位形扫描：奇异值与横摇权限对比。",
                    "06_zero_pose_static_check": "零姿态力矩映射 A（静态检查）热图。",
                }.get(stem, f"CMG 互校图：{name}")
            return f"MWORKS 互校图：{name}"
    if sub == "tables":
        if stage == "ship_roll_baseline":
            return (
                f"横摇基准摘要 JSON/CSV：`{stem}`（参数、波况、响应统计与工况汇总）。"
                if suffix in (".json", ".csv")
                else f"横摇基准表：{name}"
            )
        if stage == "cmg_model":
            return {
                "parameters": "CMG 几何/质量/惯量/目标 h 参数 JSON。",
                "model_summary": "CMG 模型结构/验证结果 JSON。",
                "maneuver_summary": "机动仿真统计（τ_red/τ_full/角动量）JSON/CSV。",
                "validation_errors": "解析式/矩阵/有限差分自检误差 JSON/CSV。",
            }.get(stem, f"CMG 验证表：{name}")
        if stage == "modelica_validation_cmg":
            return "CMG 互校最大绝对/相对误差汇总 CSV/JSON。"
        if stage == "simulation_analysis":
            return {
                "simulation_experiment_matrix": "全项目实验矩阵：阶段/模型/工况/数据/图表/结论索引。",
                "mwoks_validation_summary": "各阶段 MWORKS 验证最大 φ/框架角/力矩偏差汇总。",
            }.get(stem, f"分析汇总表：{name}")
    if sub == "raw":
        if suffix == ".msr":
            return f"Sysplorer 原始结果 `{name}`（HDF5 兼容，MWORKS 测试台 `{stem.replace('_Result','')}`）。"
    if sub == "python_data":
        return f"创新互校的 Python 基准 CSV：`{name}`。"
    if name == "summary.csv" or name == "summary.json":
        if stage == "fault_tolerant":
            return f"故障容错工况汇总（{name}）：横摇、框架、力矩、诊断/延迟、h 估计与能量残差。"
        if stage == "coupled_control":
            return f"控制 12 工况汇总（{name}）：横摇峰值/RMS、饱和占比、能量残差。"
        if stage == "coupled_ship_cmg":
            return f"耦合 8 工况汇总（{name}）：横摇、框架、力矩、能量残差。"
        if stage == "innovation_study":
            return f"创新研究汇总（{name}）：频率/飞轮/初始角/奇异性/控制器关键指标。"
        if stage.startswith("modelica_validation_"):
            return f"MWORKS 互校汇总（{name}）：各测试台最大绝对误差。"
    if name == "comparison.csv":
        return "MWORKS 故障互校误差汇总 CSV（8 个台架最大 φ/α/β/τ 偏差）。"
    if name == "api_comparison.csv":
        return "CMG 互校误差汇总 CSV。"
    if name == "comparison_metrics.csv" or name == "comparison_metrics.json":
        return f"CMG 互校误差汇总（{name}）。"
    if name.startswith("evidence_") and suffix == ".png":
        return f"Sysplorer 模型检查/运行证据截图：{name}。"
    return f"{stage} 结果文件：{name}。"


def describe_hardware(rel: str) -> str:
    p = rel.split("/")
    name = p[-1]
    stem = Path(name).stem
    suffix = Path(name).suffix.lower()
    if p[1] == "cad":
        for base, label in CAD_NAMES.items():
            if stem == base:
                return f"{label}，{FORMAT_DESC.get(suffix, suffix)}。"
        return f"机械 CAD 文件：{name}。"
    if p[1] == "electrical" and p[2] == "schematics":
        for base, label in ELEC_NAMES.items():
            if stem == base:
                return f"{label}，{FORMAT_DESC.get(suffix, suffix)}。"
        return f"电气原理图文件：{name}。"
    if p[1] == "3d":
        return f"三维模型相关文件：{name}。"
    return f"硬件交付文件：{name}。"


def describe_archive(rel: str) -> str:
    name = rel.split("/")[-1]
    stem = Path(name).stem
    if "early_blender_demo" in rel:
        if "mp4" in name:
            return "旧版 Blender 动画视频（1280×720，24 fps，8 s）。"
        if "renders" in rel:
            return "旧版 Blender 静帧渲染（已由 hardware/3d 新模型替代）。"
        if suffix := Path(name).suffix:
            return f"旧版 Blender 场景/脚本/说明（180 mm 深外框，当前方案已替代）。"
    if "legacy_cad" in rel:
        return f"旧版 180 mm 深外框 CAD 资产（{name}）；当前 320 mm 深外框图纸见 hardware/cad/。"
    if "legacy_ship_roll" in rel:
        if name.endswith(".csv"):
            return f"旧版横摇运行 CSV（{name}），与整理版 results/ship_roll_baseline 内容对应。"
        if name.endswith(".json"):
            return f"旧版横摇摘要 JSON（{name}），保留用于溯源。"
        return f"旧版横摇曲线图（{name}），保留用于溯源。"
    return f"历史归档文件：{name}。"


def describe(rel: str) -> str:
    d = explicit(rel)
    if d:
        return d
    parts = rel.split("/")
    if parts[0] == "results":
        return describe_results(rel)
    if parts[0] == "hardware":
        return describe_hardware(rel)
    if parts[0] == "archive":
        return describe_archive(rel)
    if parts[0] == "docs":
        return f"项目文档：{parts[-1]}。"
    if parts[0] == "scripts":
        return f"项目脚本：{parts[-1]}（详见根 README 或脚本头注释）。"
    if parts[0] == "modelica":
        return f"Modelica 模型文件：{parts[-1]}。"
    return f"项目文件：{rel}。"


def collect_files() -> list[str]:
    out = []
    for p in ROOT.rglob("*"):
        if any(x in EXCLUDE for x in p.parts):
            continue
        if p.is_file():
            out.append(p.relative_to(ROOT).as_posix())
    return sorted(out)


def collect_dirs() -> list[str]:
    out = []
    for p in ROOT.rglob("*"):
        if any(x in EXCLUDE for x in p.parts):
            continue
        if p.is_dir():
            out.append(p.relative_to(ROOT).as_posix())
    return sorted(out)


def dir_desc(d: str) -> str:
    if d in DIR_DESC:
        return DIR_DESC[d]
    return f"`{d}` 目录：用于存放其下文件的专用目录。"


def render_table(paths: list[str]) -> list[str]:
    lines = ["| 文件 | 类型/大小 | 作用 |", "|---|---:|---|"]
    for rel in paths:
        fp = ROOT / rel
        size = fp.stat().st_size
        size_s = f"{size/1024:.1f} KB" if size < 1024 * 1024 else f"{size/1024/1024:.2f} MB"
        lines.append(f"| `{rel}` | {size_s} | {describe(rel)} |")
    return lines


def main() -> None:
    files = collect_files()
    dirs = collect_dirs()
    # include generated files themselves if not present yet
    for extra in ("docs/project_file_index.md", "scripts/generate_file_index.py"):
        if extra not in files and (ROOT / extra).exists():
            files.append(extra)
    files = sorted(set(files))
    dirs = sorted(set(dirs))
    by_dir: dict[str, list[str]] = defaultdict(list)
    for rel in files:
        parent = str(Path(rel).parent).replace("\\", "/")
        by_dir[parent].append(rel)

    lines: list[str] = []
    lines.append("# 项目文件索引（逐目录/逐文件说明）")
    lines.append("")
    lines.append(
        "> 本文由 `scripts/generate_file_index.py` 自动生成，记录当前仓库中"
        f" **{len(files)} 个文件、{len(dirs)} 个目录** 的位置与用途。"
    )
    lines.append("> 目录整理日期：2026-12-17；报告/图表/数据口径见 `README.md` 和 `results/*/README.md`。")
    lines.append("")
    lines.append("## 0. 使用说明")
    lines.append("")
    lines.append("- 当前主线复现、报告、PPT 只使用 `results/`、`hardware/`、`docs/` 中带阶段 README 的当前版本；")
    lines.append("- `archive/` 只保存被替代的历史资产，不作为最终结果引用；")
    lines.append("- 本文件出现 `docs/figures/` 时，仅因为 WPS 仍占用原始方案副本，关闭 WPS 后该目录会被清理；")
    lines.append("- 表内“作用”列说明每个文件是什么；生成命令/复现命令见 `README.md` 和对应阶段 README。")
    lines.append("")
    lines.append("## 1. 根目录")
    lines.append("")
    lines.append("| 入口 | 作用 |")
    lines.append("|---|---|")
    lines.append("| `README.md` | 项目总入口、阶段结果、运行命令、报告索引 |")
    lines.append("| `LICENSE` | MIT License |")
    lines.append("| `.gitignore` | Git 忽略规则 |")
    lines.append("| `docs/` | 全部报告、阶段说明、模板、原始方案和归档说明 |")
    lines.append("| `models/` | Python 物理模型 |")
    lines.append("| `controllers/` | PID/LQR/力矩分配/伺服控制器 |")
    lines.append("| `simulation/` | 波浪、运行器、控制/故障/创新/调试算法 |")
    lines.append("| `modelica/` | MWORKS/Sysplorer Modelica 包 |")
    lines.append("| `results/` | 当前有效分阶段结果（数据/表/图/README） |")
    lines.append("| `hardware/` | 机械/电气/三维硬件交付包 |")
    lines.append("| `scripts/` | 复现、生成、对比、索引脚本 |")
    lines.append("| `tests/` | 51 项自动化测试 |")
    lines.append("| `visualization/` | Python 绘图模块 |")
    lines.append("| `archive/` | 被替代的历史资产（不参与主线复现） |")
    lines.append("")
    lines.append("## 2. 全目录清单（先看每个文件夹是做什么的）")
    lines.append("")
    lines.append("| 目录 | 作用 |")
    lines.append("|---|---|")
    for d in dirs:
        lines.append(f"| `{d}/` | {dir_desc(d)} |")
    lines.append("")
    lines.append("## 3. 逐文件清单")
    lines.append("")
    lines.append("> 每个文件按所在目录分组；“类型/大小”为当前文件大小，用于判断是否为完整数据/图/文档。")
    lines.append("")
    top_order = ["docs", "models", "controllers", "simulation", "modelica", "results", "hardware", "scripts", "tests", "visualization", "archive"]
    for top in top_order:
        lines.append(f"### 3.{top_order.index(top)+1} `{top}/`")
        lines.append("")
        lines.append(dir_desc(top))
        lines.append("")
        subdirs = [d for d in dirs if d == top]
        # direct files
        direct = by_dir.get(top, [])
        if direct:
            lines.extend(render_table(direct))
            lines.append("")
        # child directories recursively, sorted, at each folder with relative heading
        children = [d for d in dirs if d.startswith(top + "/")]
        for d in children:
            rel_depth = d.count("/")
            lines.append(f"#### `{d}/`")
            lines.append("")
            lines.append(dir_desc(d))
            lines.append("")
            fs = by_dir.get(d, [])
            if fs:
                lines.extend(render_table(fs))
                lines.append("")
    lines.append("## 4. 维护约定")
    lines.append("")
    lines.append("- 新增/移动文件后执行 `python scripts/generate_file_index.py` 更新索引；")
    lines.append("- 当前阶段结果放 `results/<stage>/`，每阶段保留 `README.md`、`data/`、`figures/`、`tables/`（按需）；")
    lines.append("- 替代方案放入 `archive/` 并在 `archive/README.md` 写清替代关系；")
    lines.append("- 报告/PPT 使用 `results/` 整理版和 `hardware/3d/` 当前模型，不引用 `archive/` 旧资产。")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"*自动生成：{len(files)} 个文件，{len(dirs)} 个目录。*")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(files)} files, {len(dirs)} dirs)")


if __name__ == "__main__":
    main()
