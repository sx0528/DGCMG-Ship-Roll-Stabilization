# 全项目仿真分析汇总

本目录是为《仿真实验报告》准备的全项目横向汇总，不产生新的物理模型，而是把既有阶段结果统一成可引用的图表和表格。

## 文件

- `figures/01_coupled_control_comparison.png`：全尺寸/1:1000 缩比规则波，CMG 关/PID/LQR 的尾段最大横摇；
- `figures/02_fault_tolerance_summary.png`：健康/外框卡滞/横摇传感器冻结/飞轮 h 下降 45% 的 FTT 尾段横摇；
- `figures/03_mwoks_validation_envelope.png`：横摇、CMG 本体、耦合、基础控制、故障容错、创新代表六阶段 MWORKS vs Python 最大偏差包络；
- `tables/simulation_experiment_matrix.csv`：阶段、模型、工况、原始数据、图表、结论和复现命令索引；
- `tables/mwoks_validation_summary.csv`：各阶段 MWORKS 互校最大误差（φ、框架角、力矩）。

## 重新生成

```powershell
python -m scripts.simulation_analysis
```

脚本只读取当前 `results/*/summary*.csv/json`，不修改原始仿真结果；重新运行时请保证 `results/` 下各阶段汇总文件存在。

