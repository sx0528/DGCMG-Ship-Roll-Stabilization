# 双框架 CMG 三维动态演示（Blender）

本目录是早期版双框架控制力矩陀螺（DGCMG）的 Blender 3D 演示（180 mm 深外框），已由 `hardware/3d/` 的当前机械方案替代，保留作历史动画与展示参考。
建模依据为 `archive/legacy_cad/CMG_双框架装配图_A1.dwg` 与 A1 装配图尺寸（单位换算为 m）。

## 交付文件

```text
archive/early_blender_demo/
├── CMG_dual_frame_demo.blend       可编辑 Blender 场景（含 8 s 动画）
├── CMG_dual_frame_demo.glb         带骨骼/节点动画的 GLB，可导入 PPT/网页/其他 3D 查看器
├── build_cmg_demo.py               一键重建脚本
├── renders/
│   ├── CMG_dual_frame_demo.mp4     1280×720、24 fps、8 s 演示视频
│   ├── CMG_pose_01_neutral.png     1600×900 中性位渲染
│   ├── CMG_pose_02_yaw_inner.png  外框偏航 + 内框滚转位渲染
│   └── CMG_pose_03_opposite.png   反向极限位渲染
└── README.md
```

## 场景内容

- **底座**：480×480×20 mm 底板 + 4 个安装螺栓 + 转台轴承/法兰。
- **外框**：440×180×368 mm 门式框架（上/下横梁 + 两侧立板），绕底座 Z 轴偏航。
- **内框**：两侧板、上下横梁、飞行轴承、内框耳轴、左侧端盖、右侧内框驱动电机；绕 X 轴滚转。
- **飞轮组件**：φ300×40 mm 飞轮盘、轮毂、主轴、6 个减重孔/标记孔、飞轮电机与编码器；绕 Y 轴自转。
- 材质采用铝合金、石墨色底座、青铜色飞轮与青色电机作为视觉区分；工作室灯光与深色地面用于报告级渲染。

## 动画参数

| 运动 | 轴 | 幅值/转速 | 说明 |
|---|---|---|---|
| 外框偏航 | Z | ±35° | 8 s 一个完整周期 |
| 内框滚转 | X | ±15° | 8 s 两个完整周期 |
| 飞轮自转 | Y | 2 r/s | 降速演示；真实额定约 3000 r/min，无法在 24 fps 下逐帧真实呈现 |

> 说明：三维演示中的内框侧板高度取 250 mm、内框摆幅限幅 ±15°，用于避免与上横梁在动画中干涉；
> 这是**可视化简化**，工程尺寸和设计范围仍以 A1 装配图 / 研究方案为准，不能将本动画当作运动学包络或加工依据。

## 重建与渲染

环境中 Blender 位于 `D:\Blender\blender.exe`（Blender 5.3.1）。在项目根目录执行：

```powershell
# 只生成 .blend + 三张 1600×900 渲染图
& 'D:\Blender\blender.exe' --background --factory-startup `
  --python visualization\blender\build_cmg_demo.py

# 生成 .blend + 渲染图 + GLB
& 'D:\Blender\blender.exe' --background --factory-startup `
  --python visualization\blender\build_cmg_demo.py -- --glb

# 生成 .blend + 渲染图 + GLB + MP4
& 'D:\Blender\blender.exe' --background --factory-startup `
  --python visualization\blender\build_cmg_demo.py -- --glb --video
```

## 场景层级（Blender 内）

```text
CTRL_OuterYaw_Z           外框偏航空物体（Z 轴）
└── CTRL_InnerRoll_X      内框滚转空物体（X 轴，位于 z=220 mm）
    └── CTRL_FlywheelSpin_Y  飞轮自转空物体（Y 轴，位于 z=220 mm）
```

所有零件通过 `parent_keep()` 保持世界坐标后挂到对应空物体下；在 Blender 里直接转动这三个空物体即可做二次动画。

## 设计数据来源

- 外框总宽 440 mm、总深 180 mm、总高 400 mm（含底座 20 mm）；底座 480×480×20 mm。
- 外框横梁截面 30×180 mm（下梁 z=32–62 mm，上梁 z=380–400 mm），立板 20×180 mm。
- 飞轮 φ300×40 mm，中心高 z=220 mm；主轴 φ40 mm，飞轮轴承 6008-2RS。
- 内框耳轴 φ40 mm、左端盖 φ90 mm、右侧内框驱动电机 φ120×32 mm。
- 飞轮电机 φ80×60 mm、编码器 φ50×20 mm。
