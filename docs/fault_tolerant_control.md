# 故障诊断、容错运行与性能测试说明

## 1. 目标与边界

本阶段在已有的“台架等效船 + 单台 DGCMG + 角位置内环 + 横摇 PID”闭环上，加入三类可观测故障：

1. 外框卡滞（α 在故障时刻冻结）；
2. 横摇角传感器冻结（控制器读到常数）；
3. 飞轮角动量下降（有效 h 降为 0.55 倍）。

内框卡滞作为启动自检故障单独纳入：故障在 0.2 s 注入，监测器在 0.56 s 确认，系统保持外框可用并继续横摇控制。

本阶段的目标不是证明“单台 CMG 能在 1200 t 实船上独立减摇”，而是验证：

- 故障可被残差/阈值监测发现；
- 检测后将控制重构到剩余可用执行器，而不是继续把饱和指令送给故障通道；
- 性能测试给出与“无 FTT（故障后仍用原控制）”同工况的定量对比；
- 对没有实际收益的场景如实报告，不夸大容错效果。

## 2. 被控对象与控制器

台架等效船参数与 `simulation/coupled_system.py` 的 `scaled_ship_parameters()` 一致：质量 1200 kg、GM 1.0 m、固有周期 11.647 s，I_eff、C、B 均按 1/1000 缩放。CMG 台架角动量为 `h0 = 79.2 N·m·s`（与机械阶段 3000 r/min 飞轮和 `J_s = 0.2521 kg·m²` 对应）。

控制器沿用 `controllers/ship_roll_pid.py` 的 `ShipRollPIDController`：

- 外框角速度通道：PID 输出期望横摇力矩 τ_des，经 `h0` 换算为 α̇_des；
- 外框角度限位 ±60°、速率限幅 ±2 rad/s；
- 内框在健康工况保持 0°，用于不引入额外耦合。

## 3. 故障模型与诊断

### 3.1 故障注入

| 故障 | 注入方式 |
|---|---|
| 外框卡滞 | α 在 t_f 后保持冻结，α̇=0 |
| 横摇角传感器冻结 | t_f 后控制器读到冻结值，真实 φ 仍由动力学积分 |
| 飞轮角动量下降 | t_f 后 h 变为 0.55 h0（h_est 向 43.56 收敛） |
| 内框卡滞 | t_f 后 β 冻结；启动自检在 0.56 s 前确认 |

故障注入时间：外框 6.0 s、传感器 6.0 s、飞轮 6.0 s；内框 0.2 s。仿真 60 s，后 40% 时间段（36–60 s）用于稳态 RMS 统计。

### 3.2 残差与阈值

`simulation/fault_tolerant.py` 中的监测器使用：

- 框架指令角速度与实测角速度之差：卡滞判据；
- 横摇角传感器与陀螺积分估计之差：传感器冻结判据；
- 飞轮 h 估计值 vs 标称值：角动量下降判据。

阈值为工程整定值，不是唯一可证明最优值：

```text
outer_stuck_threshold = 0.20 rad/s
inner_stuck_threshold = 0.20 rad/s
sensor_residual_threshold = 0.008 rad/s
flywheel_ratio_threshold = 0.78
confirm_time = 0.35 s
```

监测器含 0.35 s 去抖确认，因此检测时刻晚于故障注入时刻，符合“阈值 + 确认”的工程逻辑。

## 4. 容错控制逻辑

`FaultTolerantConfig` 中：

- `outer_stuck -> inner gimbal`：冻结 α 指令，将 β 以限速方式转到 82°，再用内框作为横摇力矩通道；
- `roll_sensor_frozen`：切入陀螺积分估计（washout 时间常数 20 s）；
- `flywheel_degraded`：将 h 估计从 79.2 调整为 43.56，同时按同一力矩分配重新计算角速度；
- `inner_stuck`：启动自检确认后，内框保持在容错位置，外框继续工作；
- `safe_hold`：无可用横摇执行器或供电/通信级故障时进入保持。

### 4.1 控制分配

台架能力：

- 外框速率限制 ±2 rad/s，角度 ±60°，可输出最大约 158 N·m；
- 内框速率限制 ±2 rad/s，角度 ±60°，可输出最大约 158 N·m；
- 当 α 接近 0 时，β̇ 的横摇投影 ∝ sin α，因此外框卡死后必须先把 β 转到较大角度，才能获得有效的内框横摇力矩。

### 4.2 重要限制

- 实验是**单台 CMG**，不是多台冗余。外框卡滞后改用内框仍受 h=79.2 N·m·s 限制，因此稳态抑制收益只有约 2%–3%，不能与全尺寸多 CMG 方案混为一谈。
- 传感器冻结后，陀螺积分估计会缓慢漂移；当前仅验证短时 60 s 工况，未做长时漂移标定。
- 飞轮角动量下降 45% 时，外框速度指令极易碰限速，容错重构没有带来可测收益；本报告的结论是“检测成功、保持可控”，不是“性能恢复”。
- 控制器为连续时间 PID，未做离散实现、PWM/驱动器死区、CAN 延迟、传感器噪声量化与 EMC 影响。

## 5. 性能测试结果

数据：`results/fault_tolerant/summary.csv`；图：`results/fault_tolerant/figures/`。

| 场景 | 故障后稳态 RMS φ (°) | 全时段 max φ (°) | 检测时刻 (s) | 备注 |
|---|---:|---:|---:|---|
| 健康 `healthy_ftt` | 1.630 | 3.615 | — | 无误报，监控全为 NORMAL |
| 外框卡滞 `outer_stuck_base` | 1.771 | 3.939 | — | 故障后无 FTT |
| 外框卡滞 `outer_stuck_ftt` | 1.728 | 3.812 | 8.355 | 切内框，RMS 约降 2.4% |
| 横摇传感器冻结 base | 1.601 | 3.632 | — | 故障后无 FTT |
| 横摇传感器冻结 FTT | 1.572 | 3.640 | 6.350 | 切陀螺估计，RMS 约降 1.8% |
| 飞轮 h 下降 base | 1.693 | 3.761 | — | 故障后无 FTT |
| 飞轮 h 下降 FTT | 1.693 | 3.761 | 8.355 | 检测成功，性能无显著改善 |
| 内框卡滞（启动自检） | 1.630 | 3.615 | 0.560 | 外框继续工作，未误报 |

健康工况的检测标志均为 False；内框卡滞在 0.56 s 确认，外框继续输出横摇力矩。健康工况下 FTT 与无 FTT 的轨迹一致（未误触发）。

### 5.1 关键作图

- `figures/01_outer_stuck_compare.png`：外框卡滞的 φ/α/β/力矩；
- `figures/02_roll_sensor_frozen_compare.png`：传感器冻结对比；
- `figures/03_flywheel_degraded_compare.png`：飞轮 h 下降对比；
- `figures/04_healthy_residuals.png`：健康工况残差与无误报；
- `figures/05_performance_compare.png`：故障后稳态 RMS 与最大横摇角柱状对比；
- `figures/06_mode_timeline.png`：诊断与容错模式时间线；
- `figures/07_detection_time.png`：检测延迟。

### 5.2 MWORKS 互校

`modelica/CMGFaultTolerant.mo` 中有 8 个 60 s 台架模型（Healthy、外框/传感器/飞轮三类故障的无 FTT 与 FTT、内框卡滞）。在 Sysplorer 2026b 中模型检查结果为 0 错误、0 警告（200 个变量/200 个方程），运行后按 0.02 s 导出了 `results/modelica_validation_fault/`。与 Python 数据的最大偏差：

| 场景 | max丨Δφ丨(rad) | 换算 (deg) | max丨Δα丨(rad) | max丨Δτ_cmg丨(N·m) |
|---|---:|---:|---:|---:|
| Healthy | 0.00905 | 0.519 | 0.199 | 103.5 |
| OuterStuckBase | 0.00436 | 0.250 | 0.187 | 63.5 |
| OuterStuckFTT | 0.00540 | 0.309 | 0.187 | 68.6 |
| SensorFrozenBase | 0.00817 | 0.468 | 0.260 | 173.1 |
| SensorFrozenFTT | 0.01330 | 0.762 | 0.810 | 140.2 |
| FlywheelDegradedBase | 0.00654 | 0.375 | 0.187 | 63.5 |
| FlywheelDegradedFTT | 0.00658 | 0.377 | 0.187 | 63.5 |
| InnerStuckFTT | 0.00905 | 0.519 | 0.199 | 103.0 |

说明：MWORKS 侧使用连续时间事件驱动的 PID/积分器，Python 侧是 0.005 s 固定步长、带测量噪声和失谐抗饱和逻辑的离散实现；且 MWORKS 故障重构采用与 Python 相同的确认时刻（8.355 s/6.35 s）作为定时切换，而非在线阈值诊断。因此两者的横摇轨迹在 0.5°–0.76° 内一致，但框架角/力矩的瞬时切换波形并不逐点相同。**故障诊断阈值、检测延迟和 FTT 模式收益以 Python 试验为主；MWORKS 用于验证故障物理、连续时间闭环和重构后系统稳定性。**

## 6. 复现

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python -m simulation.fault_tolerant_runner
python -m pytest tests\test_fault_tolerant.py -q
```

输出：

```text
results/fault_tolerant/
├── data/                 # 各场景时域 CSV
├── figures/              # 7 张图
├── summary.csv           # 汇总指标
└── README.md             # 结果说明
```

## 7. 结论

1. 四类故障均能被监测器区分，健康工况无误报；检测延迟 0.35–2.36 s，取决于残差阈值和 0.35 s 去抖。
2. 外框卡滞后切入内框可降低稳态 RMS 约 2.4%，但受单台台架 h 限制，收益有限；这在预期之内。
3. 传感器冻结后切换陀螺积分估计对短时横摇 RMS 有小幅改善，但最大横摇角基本不变。
4. 飞轮角动量下降场景检测成功，但重构后性能没有可测改善；必须如实标注为“保持安全运行”而非“恢复性能”。
5. 单台 CMG 的容错能力不等同于多 CMG 冗余；下一步若要做全尺寸工程验证，需要多台 CMG 的力矩分配和故障重构，而不是把台架 2%–3% 的收益外推到 1200 t 实船。
