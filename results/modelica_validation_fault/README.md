# MWORKS 故障诊断/容错模型互校结果

## 内容

```text
raw/            Sysplorer 导出的 8 个 Result.msr（60 s，0.02 s 输出）
data/           脚本导出的 CSV
figures/        代表性场景的 MWORKS vs Python 对比图
comparison.csv  最大绝对误差汇总
```

模型：`modelica/CMGFaultTolerant.mo`；模型检查 0 错误 / 0 警告，200 变量 / 200 方程。

## 误差汇总

| 场景 | max丨Δφ丨(rad) | (deg) | max丨Δα丨(rad) | max丨Δτ_cmg丨(N·m) |
|---|---:|---:|---:|---:|
| Healthy | 0.00905 | 0.519 | 0.1985 | 103.5 |
| OuterStuckBase | 0.00436 | 0.250 | 0.1868 | 63.5 |
| OuterStuckFTT | 0.00540 | 0.309 | 0.1868 | 68.6 |
| SensorFrozenBase | 0.00817 | 0.468 | 0.2600 | 173.1 |
| SensorFrozenFTT | 0.01330 | 0.762 | 0.8102 | 140.2 |
| FlywheelDegradedBase | 0.00654 | 0.375 | 0.1868 | 63.5 |
| FlywheelDegradedFTT | 0.00658 | 0.377 | 0.1868 | 63.5 |
| InnerStuckFTT | 0.00905 | 0.519 | 0.1986 | 103.0 |

## 结论与限制

- 横摇角最大偏差 0.25°–0.76°，说明故障物理和连续时间闭环的量级、相位基本一致；
- MWORKS 连续时间 PID 的积分/抗饱和事件与 Python 离散实现不同，且 MWORKS 采用定时重构而非在线阈值诊断，所以框架角、力矩的瞬时切换不一致；
- 诊断与 FTT 性能结论以 Python 试验为准（见 `docs/fault_tolerant_control.md`），MWORKS 作为故障物理与闭环稳定性互校。
