# DGCMG-Ship-Roll-Stabilization

双框架控制力矩陀螺（DGCMG）船舶减摇研究项目。

本目录按《双框架 CMG 船舶减摇完整研究方案》第 4.2 节的项目目录结构建立。

## 目录说明

```text
DGCMG-Ship-Roll-Stabilization/
├── docs/                 研究方案、理论推导、数学模型、实验计划、图表与报告
│   ├── figures/
│   └── reports/
├── models/               船体、飞轮、框架、DGCMG 及耦合系统模型
├── controllers/          PID、LQR、MPC、奇异 avoidance 控制器
├── simulation/           波浪激励、仿真运行器、参数配置
├── visualization/        响应曲线、框架运动、性能分析；blender/ 为 3D 演示
├── modelica/             MWORKS Sysplorer 2026b Modelica 模型
│   ├── components/
│   └── tests/
├── matlab/               MATLAB R2026b / Simulink 模型与分析
│   ├── controllers/
│   ├── models/
│   └── analysis/
├── experiments/          基线、闭环、实验台实验记录
│   ├── baseline/
│   ├── controlled/
│   └── hardware/
├── data/                 原始与处理后的数据
│   ├── raw/
│   └── processed/
├── results/              仿真结果与图表
│   ├── figures/
│   └── tables/
├── hardware/             硬件设计
│   ├── cad/              AutoCAD 二维装配图与零件图
│   ├── pcb/              KiCad / 电子设计
│   ├── bom/
│   └── firmware/         Keil MDK-ARM / RT-Thread Studio
├── scripts/              文档转换、绘图等脚本
└── tests/                测试
```

## 说明

- 当前为目录骨架，后续按研究进度逐步补充模型、代码、数据和文档。
- `modelica/`、`matlab/`、`hardware/cad/` 等子目录用于区分不同工具链的产出。

## License

本项目采用 MIT License，详见 [LICENSE](LICENSE)。
