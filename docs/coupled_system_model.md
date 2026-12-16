# 船体横摇—双框架 CMG 系统耦合模型（Python 基准，阶段 2）

## 1. 建模目标与边界

本阶段把已有的：

- 单自由度船体横摇模型（`models/ship_roll.py`、`simulation/parameters.py`）；
- 双框架 CMG 本体模型（`models/dgcmg.py`，飞轮角动量 `h = 750 N·m·s`，外框 `α`、内框 `β`）；

接到同一个状态空间里，交付可运行的联合仿真程序，并完成**符号、能量关系和闭环行为**的自检。

本阶段采用控制导向的四状态模型：船体只做横摇，飞轮自转角速度恒定，框架角速度作为控制输入。框架惯量、飞轮转速波动和船体其他自由度作为后续扩展项；第 4 节给出保留这些项时的完整形式。

## 2. 坐标、状态与控制输入

坐标系：`B` 系随船，`x` 沿船纵轴（横摇轴），`y` 指向左舷，`z` 向上；外框绕 `B` 的 `z` 轴转 `α`，内框绕外框 `x` 轴转 `β`，飞轮自转轴沿内框 `y` 轴。

状态向量：

\[
x = [\phi,\; p,\; \alpha,\; \beta]^T
\]

其中 `φ` 为横摇角 [rad]，`p = φ̇` 为横摇角速度 [rad/s]，`α`、`β` 为框架角 [rad]。

控制输入：

\[
u = [\dot\alpha,\; \dot\beta]^T
\]

二者都由控制器给出，控制器内部再带位置伺服和速率限幅。

## 3. 四状态耦合方程

飞轮主导角动量：

\[
H_B = h\,s_B(\alpha,\beta), \qquad h = J_s\Omega_s
\]

内框 `y` 轴在 `B` 系中的方向：

\[
s_B = R_z(\alpha)R_x(\beta)e_y
\]

CMG 对船体的反作用力矩（转子主导模型）：

\[
\tau_B = -\left.\frac{dH_B}{dt}\right|_I
= -h\left(\dot\alpha\,e_z\times s_B + \dot\beta\,x_O\times s_B\right)
\]

当船体只有横摇角速度 `ω_B = [p, 0, 0]ᵀ` 时，`ω_B × H_B` 的 `x` 分量为零，因此横摇通道为：

\[
\tau_x = h\left(\cos\alpha\cos\beta\,\dot\alpha
 - \sin\alpha\sin\beta\,\dot\beta\right)
\]

完整四状态方程：

\[
\begin{aligned}
\dot\phi &= p \\
\dot p &= \frac{M_{\text{wave}}(t) - B p - C\phi + \tau_x}{I_{\text{eff}}} \\
\dot\alpha &= \dot\alpha_{\text{cmd}} \\
\dot\beta &= \dot\beta_{\text{cmd}}
\end{aligned}
\]

其中：

- `I_eff = (1 + added_inertia_ratio) m k_xx²`；
- `C = m g GM`；
- `B = 2 ζ sqrt(I_eff C)`；
- 船体参数：`m = 1.2×10⁶ kg`，`GM = 1.0 m`，`k_xx = 5.3 m`，附加惯量比 `0.2`，`ζ = 0.05`；
- `I_eff = 4.04496×10⁷ kg·m²`，`C = 1.1772×10⁷ N·m/rad`，`B = 2.182138×10⁶ N·m·s/rad`，`T_n = 11.64694 s`。

### 3.1 符号核对

在零姿态 `α = β = 0`：

\[
A(0,0) = h\begin{bmatrix}1 & 0\\ 0 & 0\\ 0 & -1\end{bmatrix}
\]

- `α̇ > 0` 产生 `+x` 横摇力矩，`α̇ < 0` 产生 `-x` 力矩；
- `β̇` 在零姿态不产生横摇力矩；
- `α ≠ 0, β ≠ 0` 时，`β̇` 通过 `-h sinα sinβ` 产生横摇耦合；
- 横摇控制权限随 `|cosα cosβ|` 衰减，`β = ±90°` 时第二个奇异值为零；
- `models/coupled_system.py:cmg_roll_torque` 与 `DualFrameCMG.torque_reduced(...)[0]` 在随机姿态/角速度下逐点相等（12 位小数），见 `tests/test_coupled_system.py`。

负反馈方向：`φ > 0` 时控制器令 `α_des < 0`，外框伺服驱动 `α̇ < 0`，产生负的恢复力矩，因此 PD 符号为“负反馈”。

## 4. 能量关系

取船体横摇机械能：

\[
E = \frac12 I_{\text{eff}} p^2 + \frac12 C\phi^2
\]

沿状态轨迹求导：

\[
\dot E = I_{\text{eff}}p\dot p + C\phi p
= -B p^2 + \left(M_{\text{wave}} + \tau_x\right)p
\]

即：

\[
P_{\text{damping}} = -B p^2,\qquad
P_{\text{CMG}} = \tau_x p,\qquad
P_{\text{wave}} = M_{\text{wave}} p
\]

数值积分后验证：

\[
E(t_f)-E(t_0)
= \int_{t_0}^{t_f}\left(P_{\text{damping}}+P_{\text{CMG}}+P_{\text{wave}}\right)dt
\]

- 自由衰减、CMG 关闭：`E` 应单调下降，且 `ΔE = ∫ -B p² dt`；
- 自由衰减、PD 打开：CMG 在初始瞬态可能向船体注入少量能量，但随后从船体抽取更多能量；上式仍成立；
- 规则波：应把 `P_wave` 一并计入，不能只看船体能量变化。

本次结果的能量相对残差见 `results/coupled_ship_cmg/README.md`，量级为 `1e-8 ~ 7e-4`，主要来自速率/角度限幅折点处的数值积分误差。

## 5. 控制器

控制器位于 `controllers/gimbal_pd.py`，采用“横摇 PD + 外框位置伺服 + 内框回零”：

\[
\alpha_{\text{des}} = \operatorname{sat}\left(
-\frac{\tau_\alpha}{h}\left(k_p\phi + k_d p\right),\;
[\alpha_{\min}, \alpha_{\max}]
\right)
\]

\[
\dot\alpha_{\text{cmd}} = \operatorname{sat}\left(
\frac{\alpha_{\text{des}}-\alpha}{\tau_\alpha},\;
[-\dot\alpha_{\max}, \dot\alpha_{\max}]
\right)
\]

\[
\dot\beta_{\text{cmd}} = \operatorname{sat}\left(
\frac{-\beta}{\tau_\beta},\;
[-\dot\beta_{\max}, \dot\beta_{\max}]
\right)
\]

默认参数：

- `k_p = 2.0×10⁵ N·m/rad`；
- `k_d = 4.0×10⁵ N·m·s/rad`；
- `τ_α = τ_β = 0.1 s`；
- `α_range = ±60°`，`β_range = ±90°`（控制器让 `β_des = 0`，保持最大横摇权限）；
- 速率限幅 `±2 rad/s`（约 `±114.6 deg/s`），对应最大 CMG 力矩 `h × 2 = 1500 N·m`。

说明：外框采用位置伺服而不是直接把 `α̇` 当作 PD 输出，是为了避免外框角随横摇周期性摆动而漂移到机械限位；`τ_α` 同时决定内环带宽。

## 6. 算例与结果

程序默认运行 8 个算例：自由衰减/规则波 × 全尺寸/缩比 × CMG 关闭/PD 打开。规则波为 `H=2 m, T=8 s, r=0.75`，仿真 120 s，取后 40%（`t ≥ 72 s`）作为后段指标。

### 6.1 全尺寸船（1200 t）

| 工况 | 全时段最大 φ | 后段最大 φ | 最大 CMG 力矩 | 结论 |
|---|---:|---:|---:|---|
| 自由衰减，CMG 关闭 | 5.000° | 0.647° | 0 | 基准 |
| 自由衰减，PD 控制 | 5.000° | 0.638° | 1500 N·m | 几乎无改善 |
| 规则波，CMG 关闭 | 4.106° | 2.605° | 0 | 基准 |
| 规则波，PD 控制 | 4.101° | 2.602° | 1499.3 N·m | 仅约 0.1% 削减 |

原因是量级差：规则波横摇力矩幅值约 `5.55×10⁵ N·m`，船体复原刚度 `C ≈ 1.18×10⁷ N·m/rad`；而单台 `h=750 N·m·s` 的 CMG 在 2 rad/s 限幅下最大只有 `1500 N·m`。对 1200 t 船，单台 CMG 的权限不足，必须增大 `h`、采用多台 CMG 阵列或先做缩比实验台。这是本阶段最重要的工程结论，程序没有用调参掩盖它。

### 6.2 1000× 低惯量/复原刚度等效缩比船

把 `mass` 乘以 `1e-3`（`I_eff`、`C`、`B` 同步乘 `1e-3`，`GM/k_xx/ζ/T_n` 不变），得到 1.2 t 的等效横摇模型；这不是几何相似船，而是用来检验控制律和耦合代码的等效缩比算例。

| 工况 | 全时段最大 φ | 后段最大 φ | 最大 CMG 力矩 | 后段削减 |
|---|---:|---:|---:|---:|
| 规则波，CMG 关闭 | 4.106° | 2.605° | 0 | 基准 |
| 规则波，PD 控制 | 1.128° | 0.805° | 437.2 N·m | 约 69.1% |
| 自由衰减，CMG 关闭 | 5.000° | 0.647° | 0 | 基准 |
| 自由衰减，PD 控制 | 5.000° | 0.000113° | 1500 N·m | 几乎完全衰减 |

因此：

- 耦合模型和反馈符号是工作的；
- 同样的 CMG 在低惯量等效船上可以明显减摇；
- 全尺寸失效的根因是**权限量级**，不是控制器符号或接口错误。

## 7. 完整形式与后续扩展

若要在后续阶段保留框架惯量、飞轮横向惯量、框架角加速度和船体基座角速度，可回到 `DualFrameCMG.reaction_torque` 的完整形式：

\[
H_B = M_o\omega_O + M_i\omega_I + M_r\omega_s
\]

\[
\omega_O = \omega_B + \dot\alpha e_z,\qquad
\omega_I = \omega_O + \dot\beta x_O,\qquad
\omega_s = \omega_I + \Omega s_B
\]

\[
\tau_B = -\left.\frac{dH_B}{dt}\right|_B - \omega_B\times H_B
\]

船体三自由度形式为：

\[
J_{\text{ship}}\dot\omega_B + \omega_B\times J_{\text{ship}}\omega_B
= \tau_{\text{wave}} + \tau_B
\]

本阶段已在前一阶段验证：本机框架惯量（外框约 `0.06~0.12`、内框约 `0.04~0.05 kg·m²`）对力矩的贡献远小于转子主导项，因此四状态模型足以作为控制器设计基准。后续做 MWORKS 耦合时，会在同一 `H=2 m, T=8 s` 工况下用相同控制参数互校。

## 8. 复现

```powershell
python -m unittest discover -s tests -v
python simulation/coupled_runner.py
```

输出目录：`results/coupled_ship_cmg/`。

- `data/*.csv`：8 个算例的完整时间序列；
- `summary.csv` / `summary.json`：指标汇总；
- `figures/*.png`：300 dpi 报告/PPT 图；
- `README.md`：数据字典、图注和结果说明。

## 9. MWORKS/Sysplorer 同工况互校

Python 验证通过后，新建 `modelica/CoupledShipCMG.mo`，把同一组四状态方程和控制器放进 Sysplorer：

- 4 个测试台：`FullScaleRegularWave`、`ScaledRegularWave`、`FullScaleFreeDecay`、`ScaledFreeDecay`；
- 船体方程直接使用 `RollParameters.I_eff/B_roll/C_roll`，波浪使用 `RegularWaveMoment`；
- CMG 使用 `CMG.Components.CMGBody`，输入 `alpha/beta/alpha_dot/beta_dot`、`omega_b={omega,0,0}`，取 `cmg.tau_red[1]`；
- 控制器与 Python 完全同参数：`kp=2e5`、`kd=4e5`、`tau_alpha=tau_beta=0.1`、限幅 `±2 rad/s`；
- Sysplorer 模型检查：**0 个错误、0 个警告**，181 个变量/181 个方程。

MWORKS 结果与 Python 基准的时域误差（数据见 `results/modelica_validation_coupled/summary.json`）：

| 算例 | max \|Δφ\| | RMS Δτ | max \|Δτ\| | 说明 |
|---|---:|---:|---:|---|
| 全尺寸规则波 | 1.00×10⁻⁵ rad | 4.66 N·m | 75.5 N·m | 限幅折点事件时序造成瞬时 α/τ 差 |
| 缩比规则波 | 3.37×10⁻⁶ rad | 0.34 N·m | 20.7 N·m | 20 s 后 max \|Δτ\| < 0.1 N·m |
| 全尺寸自由衰减 | 7.62×10⁻⁶ rad | 2.74 N·m | 85.4 N·m | 饱和段存在相位差 |
| 缩比自由衰减 | 1.87×10⁻⁵ rad | 2.78 N·m | 97.6 N·m | 20 s 后 max \|Δτ\| ≈ 0.001 N·m |

横摇角在四个算例中均吻合到 `10⁻⁵ rad`（约 `0.001°`）量级；α/τ 的瞬时最大差集中在速率限幅切换处（Python 固定步长与 Sysplorer DASSL 变步长事件定位差异），RMS 很小。速度/角度/力矩的正负号和稳态行为一致，说明耦合接口、符号和控制器在两套实现中一致。

原始 `.msr`、导出 CSV、对比图和误差汇总位于 `results/modelica_validation_coupled/`。

## 10. 当前局限

1. 船体只保留横摇单自由度；横摇—艏摇—纵摇耦合尚未加入。
2. CMG 采用转子主导模型；框架惯量、轴承摩擦、电机带宽和飞轮转速波动未进入四状态方程。
3. 外框位置伺服时间常数、速率限幅为控制器设计参数，不是 CAD/电机选型给出的实测指标；后续需按电机数据替换。
4. 缩比算例是保持 `T_n` 不变的等效惯量缩放，不是几何相似船模。
5. 全尺寸 1200 t 单台 CMG 权限不足，本阶段未擅自改 `h` 或堆数量；需要在方案层面决策（增大飞轮角动量 / 多台阵列 / 缩比实验台）。
