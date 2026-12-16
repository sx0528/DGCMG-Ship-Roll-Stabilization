# MWORKS / Sysplorer 船舶横摇与 CMG 仿真模型

本目录提供与 Python 版一致的**线性单自由度船舶横摇模型**和**双框架 CMG 本体模型**，适用于 MWORKS.Sysplorer 2026b。

## 文件

```text
modelica/ShipRoll.mo      完整的 Modelica 包（单文件，无 MSL 依赖）
modelica/CMG.mo           双框架 CMG 本体 Modelica 包（单文件，无 MSL 依赖）
modelica/CoupledShipCMG.mo 船体横摇—CMG 耦合测试台（依赖 ShipRoll、CMG）
modelica/README.md        本说明
```

> 项目骨架中的 `modelica/components/` 与 `modelica/tests/` 暂保留为空目录；当前模型集中在一个 `ShipRoll.mo` 中，方便在 Sysplorer 中一次加载。后续如需拆分，可按 `ShipRoll.Components` 与 `ShipRoll.Tests` 拆成目录包。

## 模型结构

`ShipRoll` 包包含：

```text
ShipRoll
├── Components
│   ├── RollParameters       船体参数记录，自动计算 I_eff、C_roll、B_roll、T_n
│   ├── RollBody             单自由度横摇方程
│   └── RegularWaveMoment    规则波波面升高与有效波倾角力矩
└── Tests
    ├── FreeDecayTest        自由衰减：初始横摇 5°，60 s
    ├── RegularWaveTest      规则波：H=2 m，T=8 s，120 s
    └── RegularWaveResonantTest  近共振：H=2 m，T≈T_n，240 s
```

模型方程与 Python 版完全相同：

```text
I_eff * der(omega) + B_roll * omega + C_roll * phi = M_wave
der(phi) = omega
```

其中：

```text
I_roll = m * k_xx^2
I_eff  = I_roll * (1 + addedInertiaRatio)
C_roll = m * g * GM
B_roll = 2 * zeta * sqrt(C_roll * I_eff)
T_n    = 2 * pi / sqrt(C_roll / I_eff)
```

规则波波形和波浪力矩：

```text
eta   = (H/2) * sin(omega * t + phase)
alpha = -(H/2) * k * cos(omega * t + phase)
M     = C_roll * r * alpha
k     = omega^2 / g
```

默认参数：

```text
m = 1.2e6 kg
GM = 1.0 m
k_xx = 5.3 m
addedInertiaRatio = 0.2
zeta = 0.05
T_n = 11.6469 s
```

## 在 Sysplorer 中运行

1. 打开 Sysplorer 2026b。
2. 用“打开文件/打开模型”打开 `modelica/ShipRoll.mo`，将包加载到当前模型中。
3. 在模型浏览器中展开 `ShipRoll → Tests`。
4. 双击 `FreeDecayTest`、`RegularWaveTest` 或 `RegularWaveResonantTest`。
5. 点击工具栏中的“仿真/运行”按钮。三个模型的 `experiment` 注解已给出停止时间和输出步长：

| 模型 | 停止时间 | 输出步长 |
|---|---:|---:|
| `FreeDecayTest` | 60 s | 0.05 s |
| `RegularWaveTest` | 120 s | 0.05 s |
| `RegularWaveResonantTest` | 240 s | 0.05 s |

如果 Sysplorer 没有自动读取实验注解，请在仿真设置中手动填写停止时间和步长；求解器用默认的 DASSL/变步长即可，Tolerance 可设 `1e-8`。

## 结果变量

仿真后绘制以下变量：

| 变量 | 含义 | 单位 |
|---|---|---|
| `body.phi_deg` | 横摇角 | deg |
| `body.omega_deg` | 横摇角速度 | deg/s |
| `body.phi` | 横摇角 | rad |
| `body.omega` | 横摇角速度 | rad/s |
| `wave.eta` | 波面升高 | m |
| `wave.alpha` | 波面斜率 | rad |
| `wave.M` | 波浪力矩 | N·m |

自由衰减模型没有 `wave` 组件，`body.M_wave = 0`。

## 预期结果（与 Python 版对照）

| 模型 | 最大横摇角 | 末段最大横摇角 |
|---|---:|---:|
| `FreeDecayTest`，初始 5° | 5.00° | 1.67° |
| `RegularWaveTest`，H=2 m，T=8 s | 4.11° | 2.61° |
| `RegularWaveResonantTest`，T≈11.647 s | 12.73° | 12.73° |

末段统计取仿真后 40% 时间窗。Python 版默认使用 `solve_ivp(RK45)`，Sysplorer 默认使用 DASSL；两者对线性模型的结果应在数值误差范围内一致。若结果差异明显，先检查 `M_wave` 符号、`r`、`T` 以及是否使用了同一组 `p` 参数。

## 如何修改参数

- 修改 `FreeDecayTest` 的 `phi0_deg` 可改初始横摇角。
- 修改 `RegularWaveTest` 的 `H`、`T`、`phase`、`r` 可改规则波工况。
- 修改 `p` 的 `m`、`GM`、`k_xx`、`addedInertiaRatio`、`zeta` 可改船体参数，例如：

```modelica
parameter ShipRoll.Components.RollParameters p(
  m = 1.2e6,
  GM = 1.0,
  k_xx = 5.3,
  addedInertiaRatio = 0.2,
  zeta = 0.05);
```

## 说明与限制

- 本包只依赖 Modelica 内置类型，不依赖 Modelica Standard Library；`M_wave` 使用普通 `input Real` 因果连接器。
- 目前 MWORKS 版提供**自由衰减**与**规则波**测试台；JONSWAP 不规则波仍由 Python 版 `simulation/simulation_runner.py --case irregular` 提供。`RollBody` 的 `M_wave` 是通用输入，后续可以接外部表格、信号源或自定义不规则波模块。
- 当前船体模型为线性模型，不含大倾角恢复力非线性、横摇-垂荡耦合、甲板上浪；船体-CMG 耦合已完成，见下文“系统耦合模型（阶段 2）”与“基础减摇控制器模型（阶段 3）”。
- 由于本机没有可用的无头 Modelica 编译器，模型需要在 Sysplorer GUI 中做一次“检查模型/仿真”确认；若加载时报错，把报错信息发给我即可修正。

## 双框架 CMG 本体模型

`modelica/CMG.mo` 与本项目 Python 版 `models/dgcmg.py` 使用同一坐标约定和参数：

- 外框 α 绕机体系 z 轴，横摇控制通道为 α；
- 内框 β 绕外框 x 轴，β=±90° 为力矩映射奇异位形；
- 飞轮自转轴沿内框 y 轴，采用方案 A：`h = 750 N·m·s`；
- `tau_red` 为转子主导简化模型，`tau_full` 含框架惯量。

包结构：

```text
CMG
├── Components
│   ├── Parameters        飞轮/框架参数与限位
│   └── CMGBody           运动学、角动量、反作用力矩、奇异值
└── Tests
    ├── ManeuverTest      α: 0→45°→0，β: 0→30°→0，8 s
    ├── ZeroPoseTest      α=β=0、零角速度静态检查，1 s
    └── SingularitySweep  α=0，β: 0→90°，10 s
```

### 运行步骤

1. 在 Sysplorer 中打开 `modelica/CMG.mo`，点击“检查”：
   - 已确认：**0 个错误、0 个警告**，175 个变量、175 个方程。
2. 展开 `CMG → Tests`，双击测试台，点击“仿真”：
   - `ManeuverTest`：StopTime=8 s，Interval=0.005 s；
   - `ZeroPoseTest`：StopTime=1 s，Interval=0.01 s；
   - `SingularitySweep`：StopTime=10 s，Interval=0.01 s。
3. 每次仿真结束后立即复制
   `C:\Users\lzxn\Documents\MWORKS\Simulation\<模型名>\Result.msr`
   到 `results/modelica_validation_cmg/raw/<模型名>_Result.msr`（下一次仿真会覆盖同名目录）。
4. 在项目根目录运行：

```powershell
python scripts/export_mwoks_cmg.py
python scripts/compare_cmg_mwoks.py
```

`export_mwoks_cmg.py` 会导出 `data/ManeuverTest.csv`、`ZeroPoseTest.csv`、`SingularitySweep.csv`；`compare_cmg_mwoks.py` 会生成 6 张对比图和误差汇总表。

### 预期结果

| 测试台 | 与 Python 的关键校验 |
|---|---|
| `ManeuverTest` | `τ_red`、`τ_full`、`H`、`H_red`、奇异值、`roll_authority` 的最大相对误差 ≤ 3e-12 |
| `ZeroPoseTest` | `τ_map = [[750,0],[0,0],[0,-750]]`，`H = [0,750,0]`，零力矩 |
| `SingularitySweep` | β=90° 时 `σ=[750,0]`、`rank=1`；其余结果与 Python 一致 |

详细结果见 [`../results/modelica_validation_cmg/README.md`](../results/modelica_validation_cmg/README.md)，
建模与互校说明见 [`../docs/cmg_model/MWORKS建模验证.md`](../docs/cmg_model/MWORKS建模验证.md)。

## 系统耦合模型（阶段 2）

`modelica/CoupledShipCMG.mo` 包含 4 个测试台，均使用与 Python 相同的四状态方程
`I_eff * der(omega) + B_roll*omega + C_roll*phi = M_wave + tau_cmg` 和同一套
外框位置伺服 PD 控制器：

| 测试台 | 工况 | StopTime |
|---|---|---|
| `FullScaleRegularWave` | 1200 t，H=2 m，T=8 s | 120 s |
| `ScaledRegularWave` | `m=1200 kg` 等效缩比，H=2 m，T=8 s | 120 s |
| `FullScaleFreeDecay` | 1200 t，初始横摇 5° | 60 s |
| `ScaledFreeDecay` | `m=1200 kg` 等效缩比，初始横摇 5° | 60 s |

加载顺序：先打开 `ShipRoll.mo`、`CMG.mo`，再打开 `CoupledShipCMG.mo`。
模型检查已确认：**0 个错误、0 个警告，181 个变量/181 个方程**。

每个测试台运行后立即复制 `Result.msr` 到
`results/modelica_validation_coupled/raw/<模型名>_Result.msr`；Sysplorer 可能只保留最近两个结果目录。

导出与对比：

```powershell
python -m scripts.compare_coupled_mwoks
```

结果见 [`../results/modelica_validation_coupled/README.md`](../results/modelica_validation_coupled/README.md)。
注意：MWORKS 版使用 `CMGBody.tau_red[1]`，与 Python 的转子主导四状态模型同阶；
α/τ 的最大瞬时差集中在速率限幅切换处，φ 在四个算例中均吻合到 `1e-5 rad` 量级。

## 基础减摇控制器模型（阶段 3）

`modelica/CoupledShipCMGControl.mo` 是在 `CoupledShipCMG` 的同一套船体 +
CMG 耦合方程上增加 PID/LQR、力矩分配和约束的 8 个测试台。依赖
`ShipRoll.mo` 与 `CMG.mo`，加载顺序为：

1. `ShipRoll.mo`
2. `CMG.mo`
3. `CoupledShipCMGControl.mo`

包内模型：

| 模型 | 船体 | 工况 | 控制器 |
|---|---|---|---|
| `FullRegPID` | 1200 t | 规则波 H=2 m, T=8 s, 120 s | PID |
| `FullRegLQR` | 1200 t | 规则波, 120 s | LQR |
| `ScaledRegPID` | 1.2 t 等效 | 规则波, 120 s | PID |
| `ScaledRegLQR` | 1.2 t 等效 | 规则波, 120 s | LQR |
| `FullFreePID` / `FullFreeLQR` | 1200 t | 自由衰减 5°, 120 s | PID / LQR |
| `ScaledFreePID` / `ScaledFreeLQR` | 1.2 t 等效 | 自由衰减 5°, 120 s | PID / LQR |

模型检查：0 错误、0 警告，188 个变量/188 个方程。控制律与 Python 相同：

- PID：`tau_des = -(kp*phi + ki*int_phi + kd*omega)`，
  `kp=2e5, ki=1e4, kd=4e5`；实际力矩与期望不等时冻结积分；
- LQR：全尺寸 `k_phi=42.47358970413561, k_omega=789.4679276606477`，
  缩比 `k_phi=21970.850857625148, k_omega=40152.07950535078`；
- 分配器：`raw_alpha_dot = tau_des/(h*cos(alpha)*cos(beta))`，速率限幅
  ±2 rad/s，外框 ±60°、内框 ±90° 限位，内框按 `-beta/tau_beta` 回零；
- `tau_cmg` 使用 `CMG.Components.CMGBody.tau_red[1]`，与 Python 的简化力矩
  映射同式。

仿真结果在
`C:\Users\lzxn\Documents\MWORKS\Simulation\<测试台名>\Result.msr`，复制到
`results/modelica_validation_control/raw/<测试台名>_Result.msr` 后执行：

```powershell
python -m scripts.compare_control_mwoks
```

8 个测试台与 Python 的最大误差见
[`../results/modelica_validation_control/README.md`](../results/modelica_validation_control/README.md)；
算法说明见 [`../docs/basic_control.md`](../docs/basic_control.md)。

## 故障诊断与容错模型（阶段 4）

`modelica/CMGFaultTolerant.mo` 是台架 1.2 t 等效船 + `h=79.2 N·m·s` 单台 CMG 的故障/容错验证台，共 8 个 60 s 模型：

- `Healthy`；
- `OuterStuckBase` / `OuterStuckFTT`；
- `SensorFrozenBase` / `SensorFrozenFTT`；
- `FlywheelDegradedBase` / `FlywheelDegradedFTT`；
- `InnerStuckFTT`。

加载顺序：`ShipRoll.mo` → `CMG.mo` → `CMGFaultTolerant.mo`。模型检查已确认 **0 个错误、0 个警告，200 个变量/200 个方程**。Sysplorer 中需把每个模型的仿真终止时间设为 `60 s`、步数设为 `3000`（0.02 s 输出）；运行后立即把 `Result.msr` 复制到 `results/modelica_validation_fault/raw/<模型名>_Result.msr`。

对比命令：

```powershell
python -m scripts.compare_fault_mwoks
```

说明：MWORKS 侧使用连续时间事件驱动实现，故障重构时刻与 Python 的确认时刻一致（8.355 s / 6.35 s）；MWORKS 的 φ 轨迹与 Python 最大偏差 0.25°–0.76°，但框架角/力矩在限幅切换处不逐点一致。**诊断阈值、检测延迟与 FTT 收益以 Python 试验为主，MWORKS 用于故障物理、闭环稳定性和重构后响应的互校**。详细结果见 [`../docs/fault_tolerant_control.md`](../docs/fault_tolerant_control.md) 与 [`../results/modelica_validation_fault/README.md`](../results/modelica_validation_fault/README.md)。
