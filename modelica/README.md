# MWORKS / Sysplorer 船舶横摇仿真模型

本目录提供与 Python 版一致的**线性单自由度船舶横摇模型**，适用于 MWORKS.Sysplorer 2026b。

## 文件

```text
modelica/ShipRoll.mo      完整的 Modelica 包（单文件，无 MSL 依赖）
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
- 当前为线性模型，不含大倾角恢复力非线性、横摇-垂荡耦合、甲板上浪和 DGCMG 控制力矩。
- 由于本机没有可用的无头 Modelica 编译器，模型需要在 Sysplorer GUI 中做一次“检查模型/仿真”确认；若加载时报错，把报错信息发给我即可修正。
