# 台架 CMG 三维模型

按 `CMG-ME-001` 台架尺寸重建的 Blender 5.3 场景：

- 外框 440×320×368（深 320），内框 350×190×230，飞轮 φ300×40 实心盘（侧向间隙 5 mm）；
- 层次：`CTRL_OuterYaw_Z`（外框绕 Z）→ `CTRL_InnerRoll_X`（内框绕 X）→
  `CTRL_FlywheelSpin_Y`（飞轮绕 Y）；
- `CMG_dual_frame_demo.blend`：可编辑场景；
- `CMG_dual_frame_demo.glb`：带 8 s 关键帧动画的 glTF；
- `renders/CMG_pose_*.png`：1600×900 报告/PPT 用静帧。

重建：

```powershell
"D:\Blender\blender.exe" --background --factory-startup --python build_cmg_demo.py -- --glb
```

模型用于装配关系与运动演示，未包含防护罩、底板下方的外框电机和拖链细节；
加工尺寸、公差、材料和 BOM 以 `docs/mechanical_design.md`、`hardware/cad/`
和 `hardware/bom/` 为准。
