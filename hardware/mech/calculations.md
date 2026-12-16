# 机械设计计算表（由 scripts/mechanical_design.py 生成）

## 飞轮
- material: 40Cr
- disc_od_mm: 300.0
- disc_thickness_mm: 40.0
- hub_od_mm: 80.0
- hub_id_mm: 40.0
- hub_length_mm: 80.0
- mass_kg: 24.56
- inertia_kg_m2: 0.2521
- speed_rpm: 3000.0
- omega_rad_s: 314.2
- h_N_m_s: 79.2
- energy_kJ: 12.4
- rim_speed_m_s: 47.1
- hoop_stress_MPa: 17.4

## 电机
- flywheel: {'rated_power_kW': 2.0, 'rated_torque_Nm_at_3000rpm': 6.37, 'required_torque_Nm': 3.96, 'margin': 1.61, 'required_power_kW': 1.24, 'ramp_time_s': 20.0}
- outer_gimbal: {'servo_W': 750.0, 'ratio': 50.0, 'output_rated_Nm': 95.5, 'required_Nm': 79.4, 'margin': 1.2, 'output_rated_rpm': 60.0, 'output_rated_rad_s': 6.28}
- inner_gimbal: {'servo_W': 400.0, 'ratio': 50.0, 'output_rated_Nm': 50.9, 'required_Nm': 39.7, 'margin': 1.28, 'output_rated_rpm': 60.0, 'output_rated_rad_s': 6.28}

## 校核
- shaft_shear_MPa: 0.315
- bearing_static_load_N: 300.0
- bearing_L10_h: 1010905.0
- guard_note: 2 mm 304 + 4 mm PC window; 110% overspeed containment test before operation
- BOM 总质量: 134.8 kg
