# DGCMG-Ship-Roll-Stabilization

双框架控制力矩陀螺（DGCMG）船舶减摇应用可行性研究。

本目录按《双框架 CMG 船舶减摇完整研究方案》第 4.2 节的项目目录结构建立。

## 目录说明

```text
DGCMG-Ship-Roll-Stabilization/
├── docs/                         文档入口（详细文件说明见 docs/project_file_index.md）
│   ├── simulation_experiment_report.md/.docx  全项目仿真分析报告（按大赛模板）
│   ├── final_verification_report.md/.docx      最终验证报告
│   ├── innovation_study.md/.docx               创新研究专题报告
│   ├── basic_control.md / coupled_system_model.md / electrical_system.md /
│   │   fault_tolerant_control.md / mechanical_design.md  阶段设计与结果说明
│   ├── cmg_model/                              CMG 建模过程与 MWORKS 互校说明
│   ├── reference/                              用户提供的原始研究方案
│   └── templates/                              大赛报告模板
├── models/                       船体、飞轮、框架、DGCMG 及耦合系统模型
├── controllers/                  PID、LQR、MPC、奇异规避与力矩分配控制器
├── simulation/                   波浪激励、仿真运行器、控制/故障/创新算法
├── visualization/                响应曲线、框架运动、性能分析绘图
├── modelica/                     MWORKS Sysplorer 2026b Modelica 包
├── results/                      当前有效的分阶段结果（数据/表/图/README）
│   ├── ship_roll_baseline/       横摇基准（含 raw_run 原始输出与整理版）
│   ├── cmg_model/                CMG 本体 Python 验证
│   ├── coupled_ship_cmg/         船-CMG 耦合
│   ├── coupled_control/          基础控制 PID/LQR
│   ├── fault_tolerant/           故障诊断与容错
│   ├── innovation_study/         创新参数与 MPC 研究
│   ├── modelica_validation_*/    各阶段 MWORKS 互校
│   ├── electrical_system/ / mechanical_design/  电气/机械计算图
│   └── simulation_analysis/      全项目汇总图与实验矩阵
├── hardware/                     硬件设计交付
│   ├── cad/                      AutoCAD 二维装配图与零件图（DWG/DXF/PDF/PNG/SVG）
│   ├── bom/                      机械 BOM（CSV/XLSX）
│   ├── mech/                     机械计算、选型与设计汇总
│   ├── electrical/               电控 BOM、IO、功率、保护、接线与 6 张原理图
│   ├── 3d/                       当前 Blender 三维模型、渲染图与视频
│   └── README.md                 硬件交付总入口
├── scripts/                      复现实验、CAD/Blender/图表/对比脚本
├── tests/                        自动化测试（pytest/unittest）
└── archive/                      已被替代但保留溯源的历史资产
    ├── legacy_cad/               旧版 180 mm 深外框装配图与三视图
    ├── legacy_ship_roll/         旧横摇脚本的 processed/results 原始输出
    └── early_blender_demo/       旧版 Blender 演示场景与 MP4
```

顶层详细索引见 [`docs/project_file_index.md`](docs/project_file_index.md)（Word 版：[`docs/project_file_index.docx`](docs/project_file_index.docx)）；历史资产为何保留见 [`archive/README.md`](archive/README.md)。

## 说明

- 项目按研究进度逐步补充模型、代码、数据和文档。
- `modelica/`、`hardware/cad/`、`hardware/electrical/` 等子目录用于区分不同工具链的产出；MATLAB/Simulink 未纳入当前实现。

## 船舶横摇仿真（第一版）

### 模型

单自由度线性横摇方程：

```text
(I_roll + A_roll) * phi'' + B_roll * phi' + C_roll * phi = M_wave(t)
```

- `I_roll = m * k_xx^2`：船体横摇转动惯量
- `A_roll = added_inertia_ratio * I_roll`：附加转动惯量
- `C_roll = m * g * GM`：静稳性恢复刚度
- `B_roll = 2 * zeta * sqrt(C_roll * (I_roll + A_roll))`：线性阻尼
- 默认参数：`m = 1200 t`、`GM = 1.0 m`、`k_xx = 5.3 m`、附加惯量比 `0.2`、`zeta = 0.05`，固有周期约 `11.65 s`

波浪扰动支持：

- 规则波：给定波高 `H`、周期 `T`
- 不规则波：JONSWAP 谱 + 随机相位叠加（`Hs`、`Tp`、`gamma`、随机种子）
- 波浪力矩采用有效波倾角模型：`M_wave = C_roll * r * alpha_eff`，`r` 由 `--slope-reduction` 设置

### 文件

```text
models/ship_roll.py                 横摇 ODE 右端项与 SciPy solve_ivp 封装
simulation/parameters.py            船体横摇参数与固有周期计算
simulation/wave_disturbance.py      规则波、JONSWAP 不规则波、波浪力矩
simulation/simulation_runner.py     命令行仿真入口
visualization/roll_response.py      横摇响应曲线绘制
```

### 运行

在项目根目录执行：

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization

# 自由衰减：初始横摇 5°，仿真 60 s
python -m simulation.simulation_runner --case free-decay --initial-roll 5 --t-end 60

# 规则波：H = 2 m，T = 8 s，仿真 120 s
python -m simulation.simulation_runner --case regular --wave-height 2 --wave-period 8 --t-end 120

# 不规则波：Hs = 2 m，Tp = 8 s，随机种子 42
python -m simulation.simulation_runner --case irregular --hs 2 --tp 8 --t-end 120 --seed 42

# 共振工况：规则波周期取 T ≈ T_n，输出文件加 _resonant 后缀
python -m simulation.simulation_runner --case regular --wave-height 2 --wave-period 11.647 --t-end 240 --tag resonant
```

也可以直接运行脚本：

```powershell
python simulation/simulation_runner.py --case regular
```

查看全部参数：

```powershell
python -m simulation.simulation_runner --help
```

常用参数：`--gm`、`--damping-ratio`、`--k-xx`、`--added-inertia-ratio`、`--mass`、`--slope-reduction`、`--depth`（有限水深）、`--tag`（输出后缀）。

### 输出

每次运行生成：

```text
results/ship_roll_baseline/raw_run/roll_response_<case>.csv       时间、横摇角、角速度、波面升高、波浪力矩
results/ship_roll_baseline/raw_run/figures/roll_response_<case>.png  横摇响应曲线
results/ship_roll_baseline/raw_run/tables/roll_summary_<case>.json   参数、波浪工况与统计结果
```

曲线包含三栏（自由衰减为单栏）：横摇角、波面升高、波浪力矩。

### 默认算例结果

| 工况 | 主要输入 | 最大 \|横摇\| | 末段最大 \|横摇\| | 说明 |
|---|---|---:|---:|---|
| 自由衰减 | 初始 5°，60 s | 5.00° | 1.67° | 阻尼比 0.05 |
| 规则波 | H=2 m，T=8 s，120 s | 4.11° | 2.61° | 波浪周期偏离固有周期 |
| 不规则波 | Hs=2 m，Tp=8 s，seed=42 | 4.10° | 2.81° | JONSWAP 100 个分量 |
| 规则波共振 | H=2 m，T=11.647 s，240 s | 12.73° | 12.73° | 周期接近 T_n，响应显著放大 |

末段统计取仿真后 40% 时间窗。

### 报告/PPT 用导出

第一版 Python 仿真的四个工况已统一导出到 [`results/ship_roll_baseline/`](results/ship_roll_baseline/README.md)：

- `data/`：编号 01–04 的时域 CSV
- `figures/`：编号 01–04 的响应曲线，以及 `05_all_cases_summary.png` 汇总对比图
- `tables/`：各工况指标 JSON 与 `05_all_cases_summary.csv` 汇总表

重新运行并导出可执行 `python scripts/export_ship_roll_baseline.py --run`；仅整理现有结果则去掉 `--run`。

### 自检

```powershell
python -m unittest discover -s tests -v
```

包含 4 项横摇基础检查：固有周期公式、自由衰减振幅下降、规则波稳态幅值与解析解对比、JONSWAP 有义波高归一化。加上 CMG 本体、系统耦合、基础控制器、故障容错、创新与电气检查，当前 `tests/` 共 51 项。

### 局限

- 目前为线性单自由度模型，未包含大倾角恢复力非线性、甲板上浪、参数激励和横摇-垂荡耦合。
- 波浪力矩采用等效波倾角模型，`r` 为经验修正系数，后续可替换为 Froude-Krylov + 绕射/辐射水动力系数。
- 第一版尚未接入 DGCMG 控制力矩；系统耦合阶段见下文「船体横摇—CMG 系统耦合」。

## 双框架 CMG 本体模型（Python 基准，阶段 1）

阶段目标：先验证 CMG 本体的坐标系、角动量、输出力矩、奇异性和工作限位，
**暂不接船体横摇，也不做控制闭环**。代码与结果分别位于：

```text
models/flywheel.py               飞轮参数、J_s、J_t、角动量、转速
models/gimbal.py                 旋转矩阵、坐标轴、框架运动学
models/dgcmg.py                  双框架 CMG 角动量、力矩映射、反作用力矩、限位
models/cmg.py                    CMG 公开入口（兼容导出，实现位于 dgcmg.py）
tests/test_cmg.py                10 项 CMG 数值自检
scripts/run_cmg_validation.py    导出图、CSV、JSON、README
results/cmg_model/               本阶段报告/PPT 用结果
docs/cmg_model/CMG建模过程详解.md  本阶段建模过程说明
```

关键口径与结果：

- 飞轮采用方案 A：目标角动量 `h = 750 N·m·s`，按 CAD φ300×40 mm、22.8 kg
  估算 `J_s = 0.2565 kg·m²`，所需等效转速约 **27,922 r/min**；
- CAD 标注的 3000 r/min 只对应约 80.6 N·m·s（即使全部质量在轮缘也只有约
  161 N·m·s），属于待修正项；
- 外框 α 绕 z、内框 β 绕 x、飞轮自转轴沿内框 y；**横摇控制通道是 α**，
  β 主要提供偏航通道并缩放横摇能力；
- 力矩映射奇异值 `σ1 = h`、`σ2 = h|cosβ|`，β=±90° 时降为秩 1；
- 验证误差：完整模型有限差分最大 1.64e-7 N·m，简化模型 6.11e-8 N·m。

运行：

```powershell
python -m unittest discover -s tests -v
python scripts/run_cmg_validation.py
```

结果说明见 [`results/cmg_model/README.md`](results/cmg_model/README.md)，
建模过程见 [`docs/cmg_model/CMG建模过程详解.md`](docs/cmg_model/CMG建模过程详解.md)。
MWORKS/Sysplorer 版 CMG 模型已完成互校：`modelica/CMG.mo` 通过 0 错误、
0 警告检查，三个测试台与 Python 的最大相对误差约 `5.3e-12`，结果和 6 张对比图见
[`results/modelica_validation_cmg/README.md`](results/modelica_validation_cmg/README.md)，
建模与互校说明见 [`docs/cmg_model/MWORKS建模验证.md`](docs/cmg_model/MWORKS建模验证.md)。

## MWORKS CMG 互校（阶段 1 完成）

- 模型：`modelica/CMG.mo`（CMG 本体，含 `ManeuverTest`、`ZeroPoseTest`、`SingularitySweep`）；
- 原始结果：`results/modelica_validation_cmg/raw/*.msr`；
- 导出数据：`results/modelica_validation_cmg/data/*.csv`；
- 对比图表：`results/modelica_validation_cmg/figures/`；
- 误差汇总：`results/modelica_validation_cmg/tables/comparison_metrics.csv`。

复现命令：

```powershell
python scripts/export_mwoks_cmg.py
python scripts/compare_cmg_mwoks.py
```

## MWORKS 横摇仿真

与 Python 版同方程的 Modelica 包位于 `modelica/ShipRoll.mo`，包含：

- 自由衰减测试台 `FreeDecayTest`（初始横摇 5°，60 s）
- 规则波测试台 `RegularWaveTest`（H=2 m，T=8 s，120 s）
- 近共振测试台 `RegularWaveResonantTest`（H=2 m，T=T_n，240 s）

在 Sysplorer 2026b 中打开 `modelica/ShipRoll.mo`，展开 `ShipRoll → Tests` 即可运行。详细变量、预期结果和参数修改方式见 [`modelica/README.md`](modelica/README.md)。

当前 MWORKS 版提供自由衰减和规则波；JONSWAP 不规则波仍由 Python 版 `--case irregular` 提供，`RollBody` 的 `M_wave` 输入可直接接后续不规则波模块。

## 船体横摇—双框架 CMG 系统耦合（阶段 2 完成）

四状态耦合模型（`[φ, p, α, β]`）、控制器和联合仿真程序已交付：

```text
controllers/gimbal_pd.py           外框位置伺服 + 内框回零 + 速率/角度限幅
models/coupled_system.py           耦合 RHS、CMG 横摇力矩、能量项、缩比参数等
simulation/coupled_runner.py       8 个算例、CSV/JSON/300 dpi 图
visualization/coupled_response.py  报告/PPT 图表
tests/test_coupled_system.py       9 项耦合/符号/能量/限幅测试
results/coupled_ship_cmg/          结果图、数据、数据字典、README
docs/coupled_system_model.md       方程推导、符号/能量验证、结果与局限
modelica/CoupledShipCMG.mo         MWORKS 同工况互校测试台（4 个）
results/modelica_validation_coupled/  MWORKS 原始 .msr、CSV、对比图与误差
```

运行：

```powershell
python -m unittest discover -s tests -v
python simulation/coupled_runner.py
```

核心结果（默认单台 `h = 750 N·m·s`，规则波 `H = 2 m, T = 8 s`，120 s，后 40% 为后段）：

| 尺度 | CMG | 全时段最大 φ | 后段最大 φ | 说明 |
|---|---|---:|---:|---|
| 全尺寸 1200 t | 关 | 4.106° | 2.605° | 基准 |
| 全尺寸 1200 t | PD | 4.101° | 2.602° | 单台权限不足，仅约 0.1% 削减 |
| 1:1000 等效缩比 1.2 t | 关 | 4.106° | 2.605° | 基准 |
| 1:1000 等效缩比 1.2 t | PD | 1.128° | 0.805° | 后段削减约 69% |

全尺寸 1200 t 单台 CMG 权限不足是量级问题：规则波横摇力矩约 `5.55×10⁵ N·m`，CMG 限幅后最大约 `1500 N·m`。后续需选择增大 `h`、多台阵列或缩比实验台；不能用调增益掩盖。缩比算例是保持 `T_n` 不变的等效惯量缩放，不是几何相似船模。

详细结果、图注、数据字典见 [`results/coupled_ship_cmg/README.md`](results/coupled_ship_cmg/README.md)；MWORKS 互校见 [`results/modelica_validation_coupled/README.md`](results/modelica_validation_coupled/README.md)。

## 基础减摇控制器：PID / LQR（阶段 3 完成）

在系统耦合模型上完成基础控制算法：PID、LQR、单台双框架 CMG 的两通道力矩
分配、速率/角度限幅与抗积分饱和。对应研究方案第 10—12 周。

```text
controllers/pid.py                  带抗饱和的 PID 力矩控制器
controllers/lqr.py                  LQR 增益求解与状态反馈
controllers/allocator.py            单台 CMG 力矩分配、速率/角度/奇异约束
models/controlled_coupled.py         六状态受控耦合方程（含累计功）
simulation/control_runner.py         12 个工况、CSV/JSON/300 dpi 图
visualization/control_response.py    报告/PPT 图表
tests/test_controllers.py            11 项控制器/分配器/能量测试
results/coupled_control/             数据、汇总表、7 张图与 README
docs/basic_control.md                算法、约束、结果与局限
modelica/CoupledShipCMGControl.mo    8 个 MWORKS 互校测试台
results/modelica_validation_control/ MWORKS 原始结果、对比图与误差
```

运行：

```powershell
python -m pytest -q
python -m simulation.control_runner
python -m scripts.compare_control_mwoks
```

关键结果（规则波 H=2 m、T=8 s，后 40% 时间最大 φ）：

| 船体 | 关闭 | PID | LQR | 说明 |
|---|---:|---:|---:|---|
| 全尺寸 1200 t | 2.605° | 2.602° | 2.605° | 单台 750 N·m·s 权限不足，PID 98% 时间力矩受限 |
| 缩比 1.2 t 等效 | 2.605° | 0.127° | 0.896° | 外框约 29% 时间到达 ±60° 或速率限幅 |

全尺寸自由衰减后 40% max |φ|：关闭 0.647°、PID 0.631°、LQR 0.647°；缩比
自由衰减 PID/LQR 分别收敛到 0.001° 和 <0.001°。缩比算例只降低惯性/复原
刚度，保持 GM、k_xx、ζ 和固有周期不变，用于对比控制律，不是几何相似船模。
结论仍是：单台 h=750 N·m·s 对 1200 t 全尺寸船权限不足，下一阶段应做多台
CMG、更大角动量或缩比实验台的方案比较，而不是继续只调 PID/LQR 增益。

MWORKS 8 个测试台全部通过 0 错误检查并完成仿真；与 Python 的 max Δφ 为
1.7e-8～7.3e-6 rad，max Δτ 为 1.3e-3～0.575 N·m。细节见
[`docs/basic_control.md`](docs/basic_control.md)、
[`results/coupled_control/README.md`](results/coupled_control/README.md)、
[`results/modelica_validation_control/README.md`](results/modelica_validation_control/README.md)。

## Blender 三维动态演示

> 说明：下面“Blender 三维动态演示”是上一版 180 mm 深外框的演示模型；本阶段
> 机械设计已把外框改为 320 mm 深、内框改为 350×190×230，新的台架三维模型见
> `hardware/3d/`，图纸与 BOM 见 `hardware/cad/`、`hardware/bom/`。

旧版 180 mm 深外框演示（已被当前机械方案替代）保留在 [`archive/early_blender_demo/`](archive/early_blender_demo/)：

- `CMG_dual_frame_demo.blend`：可编辑场景（外框绕 Z 偏航 ±35°、内框绕 X 滚转 ±15°、飞轮绕 Y 自转）；
- `renders/CMG_dual_frame_demo.mp4`：1280×720、24 fps、8 s 演示；
- `renders/CMG_pose_*.png`：三张报告/PPT 用静态渲染；
- `build_cmg_demo.py`：用 Blender 5.3 一键重建；

详细尺寸、层级和重建命令见 [`archive/early_blender_demo/README.md`](archive/early_blender_demo/README.md)。

## 机械结构设计（阶段 4 完成）

按研究方案第 17—19 周完成飞轮、双框架、轴承支撑、电机选型、三维模型、
机械图纸和 BOM。完整说明见 [`docs/mechanical_design.md`](docs/mechanical_design.md)，
交付包入口见 [`hardware/README.md`](hardware/README.md)。

台架方案（与全尺寸控制目标分开）：

| 项目 | 数值 |
|---|---|
| 飞轮 | φ300×40 实心盘 + φ80/φ40×80 轮毂，40Cr，3000 r/min |
| 角动量 | `J=0.2521 kg·m²`，`h=79.2 N·m·s`（全尺寸控制目标为 750） |
| 外框 | 440×320×348，板厚 20，6061-T6，25.85 kg |
| 内框 | 350×190×230，板厚 20，6061-T6，7.40 kg |
| 总质量 | 约 134.8 kg（含电机、防护罩、紧固件） |
| 驱动 | 飞轮 2.0 kW 伺服；外框 750 W+50:1；内框 400 W+50:1 |
| 图纸 | 装配图 A1 + 飞轮/外框/内框/主轴零件图 A3 |
| BOM | 21 项，`hardware/bom/CMG_BOM_v1.xlsx` |

关键修正：原 φ300×40 盘若做到 `h=750` 需要约 27,922 r/min，外缘线速度约
438 m/s，不适合台架；本设计把台架额定转速定为 3000 r/min，并明确台架
`h=79.2` 与全尺寸仿真 `h=750` 的差异。外框深度由 180 mm 增至 320 mm，
保证内框 ±90° 回转不碰撞；内框侧板内面留出与 φ300 飞轮的 5 mm 侧向间隙，
深度改为 190 mm 以留出径向间隙。硬件闭环前
必须按 `h=79.2` 重算控制器/分配器，不能直接套用 ±1500 N·m 限幅。

图纸和 BOM 复现：

```powershell
python -m scripts.mechanical_design
python -m scripts.build_mech_cad
"D:\Blender\blender.exe" --background --factory-startup --python hardware\3d\build_cmg_demo.py -- --glb
```

## 电控系统（阶段 5 完成）

按研究方案第 20—21 周完成主控板、三路电机驱动、编码器、IMU、电源与保护方案。
**最终主控板原理图已在 KiCad 10.0.8 中完成**：`hardware/electrical/kicad/CMG_Controller.kicad_sch`（A0 单页、130 个网络、ERC 0 errors / 0 warnings），配套 `CMG_Controller.pdf`、`svg/`、`CMG_Controller.net`。已补晶振负载电容、反馈分压与 COMP、CAN 终端/ESD、连接器针位；PCB 前仍需绑定 9 个留空封装并布局布线。早期 6 张 A2 方案框图和 5 张 schemdraw 初稿仅作归档。完整说明见
[`docs/electrical_system.md`](docs/electrical_system.md)，交付包见
[`hardware/electrical/README.md`](hardware/electrical/README.md)。

| 项目 | 方案 |
|---|---|
| 主电源 | 48V/100A/4.8kW；负载 3517W/73.3A，利用率 73% |
| 驱动 | 飞轮 50A/2.0kW；外框 25A/750W+50:1；内框 15A/400W+50:1 |
| 主控 | STM32H743VIT6；2×FDCAN（TCAN334）、SPI1×4 编码器、SPI2 IMU、SWD/UART |
| 反馈 | 4×AS5047P（14 位，0.000383rad/计数）；ICM-42688-P 6 轴 IMU（1kHz） |
| 安全 | 双通道急停→K3 安全继电器→STO；K1 主接触器；K2+47Ω 预充 |
| 24V 辅助 | 48→24V/300W 隔离电源，供主控/风扇/继电器/K3 |
| 图纸 | **KiCad 最终主控板原理图（A0，ERC 0）**；6 张 A2 方案框图与 5 张 schemdraw 初稿归档 |
| 清单 | 67 行电气 BOM、功率/保护/IO/线缆表 |

复现：

```powershell
python -m scripts.electrical_design
python -m scripts.electrical_circuits
python -m scripts.electrical_circuits_more
python -m pytest tests/test_electrical.py -q
```

安全提醒：230V AC 与 48V/100A 属危险电压/大电流；装配、接地、漏保、急停和
STO 验证须由专业人员按当地规范完成。当前电路图是元器件级初稿，不是可直接投板的网表；进入 PCB 前须在 EDA 中补全封装、网表、ERC 和 DFM。

## 故障诊断、容错运行与最终验证（阶段 5）

基于台架 1.2 t 等效船 + 单台 `h=79.2 N·m·s` CMG，新增外框卡滞、横摇角传感器冻结、飞轮角动量下降 45% 与内框卡滞（启动自检）四类故障，以及“诊断—确认—重构”的容错逻辑。

```powershell
python -m simulation.fault_tolerant_runner
python -m pytest tests/test_fault_tolerant.py -q
python -m scripts.compare_fault_mwoks
```

- Python 诊断/重构、性能对比与图表：`results/fault_tolerant/`；
- MWORKS 故障模型与互校：`modelica/CMGFaultTolerant.mo`、`results/modelica_validation_fault/`；
- 设计说明：`docs/fault_tolerant_control.md`；
- 最终验证报告：`docs/final_verification_report.md`（同目录有 DOCX）。

关键界限：单台 CMG 的外框卡滞降级收益约 2.4% RMS；传感器冻结约 1.8%；飞轮 h 下降 45% 只能保持可控，不能宣称性能恢复。全尺寸 1200 t 实船单台 CMG 权限不足，已由耦合实验量化，不再把台架收益外推到实船。

## 创新研究（阶段 6）

在 1:1000 惯性/复原刚度缩比船 + h=750 N·m·s CMG 上完成波浪频率、飞轮参数、初始框架角、奇异性与 MPC/奇异性规避研究。

```powershell
python -m scripts.innovation_study
python -m scripts.compare_innovation_mwoks
python -m pytest tests/test_innovation.py -q
```

- Python 数据/图表：`results/innovation_study/`；图 5 张，含频率扫描、飞轮 h/Js、70 组初始角、49×73 奇异网格、控制器对比。
- MWORKS 互校：`modelica/CMGInnovationStudy.mo` 三个代表模型（T=12 s、h=500、β0=90° 固定内框），0 errors/0 warnings；对比见 `results/modelica_validation_innovation/`。
- 报告：`docs/innovation_study.md`（同目录 DOCX）。
- 关键数字：T=6 s PID 尾段最大 0.444°；T=8 s MPC 0.090° vs PID 0.127°；固定内框 β0=±90° 最差 3.16°，奇异规避最差 0.155°。
- 限制：T=6 s 时 MPC 因 96.6% 时间饱和反而 0.915°；控制结论只适用于缩比船，单台 h=750 对 1200 t 实船权限不足。

## 全项目仿真分析报告（按大赛模板）

按“智能装备数字化建模大赛仿真分析报告模板”组织全项目报告，覆盖作品概述、研究背景、技术路线、设计内容、仿真分析、总结、机械结构、电气系统、故障容错、创新研究、MWORKS 互校与目录交付清单：

- 报告：`docs/simulation_experiment_report.md`（同目录 `DOCX`，含 10 张关键附图）
- 汇总数据与实验矩阵：`results/simulation_analysis/`
- 汇总图：`results/simulation_analysis/figures/`（控制器/尺度对比、故障容错汇总、MWORKS 误差包络）
- 原始分阶段数据：`results/ship_roll_baseline/`、`results/cmg_model/`、`results/coupled_ship_cmg/`、`results/coupled_control/`、`results/fault_tolerant/`、`results/innovation_study/`
- MWORKS 互校：`results/modelica_validation_*/`

```powershell
python -m scripts.simulation_analysis
python -m pytest -q
```

口径提醒：台架 h≈79.2 N·m·s 与 1:1000 控制缩比船的 h=750 N·m·s 不混用；全尺寸 1200 t 单台 CMG 权限不足是量级结论；故障工况的 MWORKS 峰值偏差来自事件时刻/开关差异，报告中已单独披露。`experiments/`、`matlab/`、`hardware/pcb/`、`hardware/firmware/` 当前不在项目中，如后续开展相应工作再新建，不计入本次交付。

## License

本项目采用 MIT License，详见 [LICENSE](LICENSE)。
