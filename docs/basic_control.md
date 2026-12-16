# 基础减摇控制器：PID、LQR、力矩分配与控制约束

本文件对应研究方案第 10—12 周“基础控制算法”阶段，所有结果先在 Python
中建模、闭环验证和能量校核，再在 MWORKS/Sysplorer 中使用同一工况和同一组
控制器参数互校。

## 1. 被控对象与状态方程

采用单自由度横摇模型，横摇轴为船体 x 轴，CMG 外框轴为 z 轴、内框轴为
x 轴。基础控制阶段保持内框角 $\beta=0$，主减摇通道为外框角速度 $\dot\alpha$。

$$I_{\rm eff}\ddot\phi + B\dot\phi + C\phi = M_{\rm wave}(t) + \tau_{\rm cmg}$$

其中 $\tau_{\rm cmg}$ 由已通过验证的 CMG 简化力矩映射给出：

$$\tau_{\rm cmg}=h\left(\cos\alpha\cos\beta\,\dot\alpha-\sin\alpha\sin\beta\,\dot\beta\right)$$

状态量为

$$\mathbf{x}=[\phi,\dot\phi,\alpha,\beta]^T,\qquad
\dot{\mathbf{x}}=[\dot\phi,\ddot\phi,\dot\alpha,\dot\beta]^T$$

为了严格校核能量关系，仿真器增加第六个状态“累计机械功” $W$：

$$\dot W = -B\dot\phi^2 + \tau_{\rm cmg}\dot\phi + M_{\rm wave}\dot\phi$$

从而每个时刻都满足

$$\Delta E = E(t)-E(0) = W(t),\qquad
E=\frac12I_{\rm eff}\dot\phi^2+\frac12C\phi^2$$

CSV 中的 `energy_balance_residual_J` 即 $\Delta E-W$。这一写法避免了饱和切换
附近用梯形法后处理积分造成的假性能量误差。

船体参数（`simulation/parameters.py`）：$m=1.2\times10^6$ kg、$GM=1.0$ m、
$k_{xx}=5.3$ m、附连惯量系数 0.2、$\zeta=0.05$，得到
$I_{\rm eff}=4.04496\times10^7$ kg·m²、$B=2.1821\times10^6$ N·m·s/rad、
$C=1.1772\times10^7$ N·m/rad、$T_n=11.6469$ s。缩比船按
$m=1200$ kg、其余 $GM,k_{xx},\zeta$ 不变，得到 $I_{\rm eff}=4.04496\times10^4$
kg·m²、$B=2182.1$、$C=11772$，固有周期不变。

CMG 参数（`models/dgcmg.py` / `modelica/CMG.mo`）：$h=750$ N·m·s、
$J_s=0.2565$ kg·m²、$\Omega=2923.98$ rad/s（27921.9 r/min），框架/转子惯量与
质量参数见 `models/flywheel.py`、`models/gimbal.py`、`models/dgcmg.py`。
全尺寸和缩比船使用同一台 750 N·m·s CMG。

## 2. PID 控制器

实现：`controllers/pid.py`，`PIDController`。

$$\tau_{\rm des}=-(k_p\phi+k_i\int\phi\,dt+k_d\dot\phi)$$

参数：$k_p=2.0\times10^5$、$k_i=1.0\times10^4$、$k_d=4.0\times10^5$。

抗积分饱和：由分配器返回 `torque_limited`；当实际力矩与期望力矩不一致时
冻结积分，即 $\dot I_\phi=0$，否则 $\dot I_\phi=\phi$。这避免执行器限幅期间
积分继续累积。

## 3. LQR 控制器

实现：`controllers/lqr.py`，`LQRController`。线性化对象取

$$\dot{\mathbf{x}}=A\mathbf{x}+B\tau,\quad
A=\begin{bmatrix}0&1\\-C/I&-B/I\end{bmatrix},\quad
B=\begin{bmatrix}0\\1/I\end{bmatrix}$$

在 Python 中调用 `scipy.linalg.solve_continuous_are` 求解连续 Riccati 方程，
$\tau_{\rm des}=-K\mathbf{x}$。权重为

$$Q=\operatorname{diag}(100,1),\qquad R=10^{-7}$$

得到的增益：

| 船体 | $K_\phi$ (N·m/rad) | $K_{\dot\phi}$ (N·m·s/rad) |
|---|---:|---:|
| 全尺寸 1200 t | 42.473590 | 789.467928 |
| 缩比 1.2 t 等效（惯性/复原刚度 ×1e-3） | 21970.850858 | 40152.079505 |

全尺寸与缩比船增益不同，是因为 LQR 权重固定时控制能量与状态代价的相对
尺度随惯性变化；这与“同一组 PID 参数”不矛盾。MWORKS 模型直接写入这组
预计算增益，不在 GUI 中重新求 Riccati 方程。

## 4. 力矩分配与约束

实现：`controllers/allocator.py`，`SingleCMGTorqueAllocator`。

在 $\beta$ 当前值下，若只驱动外框且内框保持回零，忽略内框运动耦合时：

$$\dot\alpha_{\rm raw}=\frac{\tau_{\rm des}}{h\cos\alpha\cos\beta}$$

完整执行顺序：

1. 计算 $\cos_{\rm eff}=\cos\alpha\cos\beta$；当 $|\cos_{\rm eff}|<10^{-6}$
   时置零，避免奇异位形数值爆炸。
2. 速率限幅 $\dot\alpha_{\rm pre}=\operatorname{sat}(\dot\alpha_{\rm raw},
   \pm2$ rad/s$)$。
3. 外框角度限位 $\alpha\in[-60^\circ,60^\circ]$：在边界且继续向外运动时
   $\dot\alpha=0$。
4. 内框按一阶回零 $\dot\beta_{\rm pre}=\operatorname{sat}(-\beta/\tau_\beta,
   \pm2$ rad/s$)$，并在 $\beta=\pm90^\circ$ 边界做同向保护。
5. 用实际 $\dot\alpha,\dot\beta$ 计算
   $\tau_{\rm cmg}=h(\cos\alpha\cos\beta\,\dot\alpha-\sin\alpha\sin\beta\,\dot\beta)$，
   返回饱和标志（速率限幅、角度限位、力矩受限、奇异）。

因此本阶段“力矩分配”指单台双框架 CMG 的两通道角速度分配；不是多台 CMG
之间的冗余分配。$h=750$ N·m·s 时，外框最大角速度 2 rad/s 对应理想最大
横摇力矩 1500 N·m。

## 5. 仿真工况与结果

实现：`simulation/control_runner.py`、`visualization/control_response.py`；
输出：`results/coupled_control/`。每个工况 $t\in[0,120]$ s、采样间隔 0.02 s，
规则波 $H=2$ m、$T=8$ s，自由衰减初始横摇 5°。

稳态指标取最后 40% 时间窗内的最大 $|\phi|$：

| 工况 | 控制器 | 全时段 max φ | 后 40% max φ | max τ_cmg | 分配饱和占比 | 能量相对残差 |
|---|---:|---:|---:|---:|---:|---:|
| 规则波，全尺寸 1200 t | 关闭 | 4.106° | 2.605° | 0 | 0 | 2.7e-13 |
| 规则波，全尺寸 1200 t | PID | 4.100° | 2.602° | 1500 N·m | 98.0% | 2.6e-13 |
| 规则波，全尺寸 1200 t | LQR | 4.105° | 2.605° | 38 N·m | 0% | 2.6e-13 |
| 规则波，缩比 1.2 t | 关闭 | 4.106° | 2.605° | 0 | 0 | 2.7e-13 |
| 规则波，缩比 1.2 t | PID | 0.141° | 0.127° | 581 N·m | 29.4% | 1.2e-9 |
| 规则波，缩比 1.2 t | LQR | 0.925° | 0.896° | 639 N·m | 29.4% | 1.5e-11 |
| 自由衰减，全尺寸 | 关闭 | 5.000° | 0.647° | 0 | 0 | 2.9e-14 |
| 自由衰减，全尺寸 | PID | 5.000° | 0.631° | 1500 N·m | 85.8% | 2.7e-14 |
| 自由衰减，全尺寸 | LQR | 5.000° | 0.647° | 34 N·m | 0% | 2.1e-14 |
| 自由衰减，缩比 | 关闭 | 5.000° | 0.647° | 0 | 0 | 2.6e-14 |
| 自由衰减，缩比 | PID | 5.000° | 0.001° | 1500 N·m | 5.5% | 2.3e-11 |
| 自由衰减，缩比 | LQR | 5.000° | <1e-12° | 1500 N·m | 4.1% | 6.3e-14 |

主要结论：

1. **单台 h=750 N·m·s 对 1200 t 全尺寸船权限不足**：规则波 PID 虽达到
   ±1500 N·m 饱和、外框 98% 时间力矩受限，稳态横摇只从 2.605° 降到
   2.602°；LQR 因增益较低几乎不动作。全尺寸自由衰减同样只能改善约 1.6%
   （PID）/ 0.1%（LQR）。这不是控制器参数没调好，而是执行器上限的物理约束。
2. **缩比等效船（惯性/复原刚度 ×1e-3）能体现控制律差异**：同样 750 N·m·s，
   PID 规则波稳态从 2.605° 降到 0.127°，LQR 降到 0.896°；自由衰减两者都
   迅速收敛。该缩比只降低惯性/复原刚度，$GM$、$k_{xx}$、$\zeta$ 不变，
   用于控制算法对比，不等同于几何相似船模。
3. 外框在缩比规则波中约 29% 时间到达 ±60° 限位或速率限幅；内框保持在 0
   附近（$\beta$ 最大约 $10^{-5}$ 量级），说明本阶段外框通道承担主要控制。
4. 能量残差在 1e-13～1e-9 量级，数值积分与能量状态一致；对比之下，若用
   后处理梯形法在饱和切换处会得到 10^-3 量级的假误差，不能作为模型失败
   的依据。

## 6. MWORKS/Sysplorer 同工况互校

Modelica 包：`modelica/CoupledShipCMGControl.mo`。包含 8 个测试台：

| 测试台 | 对象 | 工况 | 控制器 |
|---|---|---|---|
| `FullRegPID` | 1200 t | 规则波 H=2 m, T=8 s | PID |
| `FullRegLQR` | 1200 t | 规则波 | LQR |
| `ScaledRegPID` | 1.2 t 等效 | 规则波 | PID |
| `ScaledRegLQR` | 1.2 t 等效 | 规则波 | LQR |
| `FullFreePID` / `FullFreeLQR` | 1200 t | 自由衰减 5° | PID / LQR |
| `ScaledFreePID` / `ScaledFreeLQR` | 1.2 t 等效 | 自由衰减 5° | PID / LQR |

每个测试台使用 `CMG.Components.CMGBody` 的简化反作用力矩
`cmg.tau_red[1]`，但控制律与分配器按 Python 端逐项写入 Modelica；因此这次
互校同时验证 CMG 力矩映射、PID/LQR 控制律、限幅逻辑与耦合状态方程。

在 Sysplorer 2026b 中检查结果为 0 错误/0 警告（188 个变量与方程），
8 个测试台仿真完成并导出 `.msr`。导出/对比脚本：
`scripts/compare_control_mwoks.py`，结果在
`results/modelica_validation_control/`。最大绝对误差：

| 测试台 | max Δφ (rad) | max Δα (rad) | max Δτ_cmg (N·m) |
|---|---:|---:|---:|
| FullRegPID | 1.05e-6 | 4.62e-5 | 0.296 |
| FullRegLQR | 2.95e-6 | 3.10e-6 | 1.30e-3 |
| ScaledRegPID | 1.69e-8 | 3.13e-6 | 1.32e-2 |
| ScaledRegLQR | 7.66e-8 | 4.62e-6 | 3.15e-3 |
| FullFreePID | 1.76e-6 | 4.50e-4 | 0.575 |
| FullFreeLQR | 7.33e-6 | 7.93e-6 | 3.07e-3 |
| ScaledFreePID | 4.62e-7 | 2.77e-5 | 4.99e-2 |
| ScaledFreeLQR | 2.05e-7 | 1.39e-5 | 1.69e-3 |

误差主要出现在 PID 力矩饱和/角度限位的切换时刻（Modelica 事件处理与 Python
采样判定的毫秒级差异），相对控制量约为 10^-4 或以更小；LQR 没有积分和
PID 饱和事件，误差更小。8 个测试台足以证明材料中“PID、LQR、力矩分配、
控制约束”这一页的控制算法与仿真器链路一致。

## 7. 复现

```powershell
cd D:\DGCMG-Ship-Roll-Stabilization
python -m pytest -q                       # 全部 Python 测试
python -m simulation.control_runner       # 12 个 Python 工况、图表与汇总
python -m scripts.compare_control_mwoks   # 解析 Sysplorer 结果并对比
```

MWORKS 端：先打开 `modelica/ShipRoll.mo`、`modelica/CMG.mo`、
`modelica/CoupledShipCMGControl.mo`，检查 `CoupledShipCMGControl`，然后逐个
运行 8 个测试台；`.msr` 默认在
`C:\Users\lzxn\Documents\MWORKS\Simulation\<TestName>\Result.msr`，复制到
`results/modelica_validation_control/raw/<TestName>_Result.msr` 后运行对比脚本。

## 8. 局限与下一步

- 单台 h=750 N·m·s 对 1200 t 船仍不足；下一阶段需要“多台 CMG / 更大角动量 /
  降低框架速限或重新设计飞轮”的方案比较，而不是继续只调 PID/LQR 增益。
- 本阶段内框保持 $\beta=0$，没有使用内框通道；后续做完整双框架控制时需在
  分配器中同时求解 $\dot\alpha,\dot\beta$，并处理 $\cos\beta\to0$ 奇异位形。
- 控制器没有考虑传感器噪声、框架摩擦/间隙、结构柔性和船速变化；这些进入
  硬件在环阶段再评估。
- 缩比船为惯性/复原刚度缩放等效，不是 Froude 相似船模；报告里必须标明用途。
