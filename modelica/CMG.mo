package CMG "Double-gimbal control moment gyroscope model for MWORKS Sysplorer"
  constant Real PI = 3.14159265358979323846;

  package Components "Reusable DGCMG components"
    record Parameters "DGCMG parameters (SI units)"
      // 飞轮：方案 A，目标角动量 h=750 N.m.s；CAD 3000 r/min 作为待修正项保留
      parameter Real m_fw = 22.8 "Flywheel mass [kg]";
      parameter Real R_fw = 0.15 "Flywheel outer radius [m]";
      parameter Real t_fw = 0.04 "Flywheel axial thickness [m]";
      parameter Real h_target = 750.0 "Target spin angular momentum [N.m.s]";
      parameter Real rpm_cad = 3000.0 "CAD reference speed [r/min]";
      final parameter Real J_s = 0.5 * m_fw * R_fw ^ 2 "Spin inertia [kg.m^2]";
      final parameter Real J_t = 0.25 * m_fw * R_fw ^ 2 + m_fw * t_fw ^ 2 / 12.0
        "Transverse inertia [kg.m^2]";
      final parameter Real omega_spin = h_target / J_s "Equivalent spin rate [rad/s]";
      final parameter Real rpm = omega_spin * 60.0 / (2.0 * PI) "Equivalent speed [r/min]";
      final parameter Real h_cad = J_s * rpm_cad * 2.0 * PI / 60.0
        "Momentum at CAD 3000 r/min [N.m.s]";
      final parameter Real h_rim_cad = m_fw * R_fw ^ 2 * rpm_cad * 2.0 * PI / 60.0
        "Momentum at 3000 r/min if all mass on rim [N.m.s]";

      // 框架惯量：按 CAD 外形和质量粗估，拿到 CAD 质量属性后应替换
      parameter Real I_o[3, 3] = {{0.060, 0.0, 0.0}, {0.0, 0.120, 0.0}, {0.0, 0.0, 0.100}}
        "Outer-frame inertia about its own COM [kg.m^2]";
      parameter Real I_i[3, 3] = {{0.040, 0.0, 0.0}, {0.0, 0.050, 0.0}, {0.0, 0.0, 0.050}}
        "Inner-frame inertia about its own COM [kg.m^2]";

      // 机械限位；软限位仅用于本阶段数值检查，不是 CAD 指标
      parameter Real alpha_min = -60.0 * PI / 180.0 "Outer gimbal lower limit [rad]";
      parameter Real alpha_max = 60.0 * PI / 180.0 "Outer gimbal upper limit [rad]";
      parameter Real beta_min = -90.0 * PI / 180.0 "Inner gimbal lower limit [rad]";
      parameter Real beta_max = 90.0 * PI / 180.0 "Inner gimbal upper limit [rad]";
      parameter Real beta_soft_limit = 85.0 * PI / 180.0
        "Analysis-only soft limit near singularity [rad]";
    end Parameters;

    function cross3 "Cross product of two 3-vectors"
      input Real a[3];
      input Real b[3];
      output Real c[3];
    algorithm
      c := {a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1]};
    end cross3;

    function skew "Skew-symmetric matrix of a 3-vector"
      input Real v[3];
      output Real S[3, 3];
    algorithm
      S := {{0.0, -v[3], v[2]}, {v[3], 0.0, -v[1]}, {-v[2], v[1], 0.0}};
    end skew;

    function rot_z "Rotation about z"
      input Real a;
      output Real R[3, 3];
    algorithm
      R := {{cos(a), -sin(a), 0.0}, {sin(a), cos(a), 0.0}, {0.0, 0.0, 1.0}};
    end rot_z;

    function rot_x "Rotation about x"
      input Real b;
      output Real R[3, 3];
    algorithm
      R := {{1.0, 0.0, 0.0}, {0.0, cos(b), -sin(b)}, {0.0, sin(b), cos(b)}};
    end rot_x;

    model CMGBody "CMG kinematics, angular momentum and reaction torque"
      parameter CMG.Components.Parameters p = CMG.Components.Parameters() "DGCMG parameters";
      input Real alpha "Outer gimbal angle [rad]";
      input Real beta "Inner gimbal angle [rad]";
      input Real alpha_dot "Outer gimbal rate [rad/s]";
      input Real beta_dot "Inner gimbal rate [rad/s]";
      input Real alpha_ddot "Outer gimbal acceleration [rad/s^2]";
      input Real beta_ddot "Inner gimbal acceleration [rad/s^2]";
      input Real omega_b[3] "Body angular rate in B frame [rad/s]";
      input Real omega_b_dot[3] "Body angular acceleration in B frame [rad/s^2]";
      input Real omega_spin "Flywheel spin rate [rad/s]";
      input Real omega_spin_dot "Flywheel spin acceleration [rad/s^2]";
      output Real H[3] "Total CMG angular momentum in B frame [N.m.s]";
      output Real H_red[3] "Reduced spin angular momentum in B frame [N.m.s]";
      output Real tau_red[3] "Reaction torque, reduced model [N.m]";
      output Real tau_full[3] "Reaction torque, full model [N.m]";
      output Real tau_map[3, 2] "Reduced torque map A(alpha,beta) [N.m.s]";
      output Real singular_values[2] "Singular values of A [N.m.s]";
      output Real rank_value "Numerical rank of A";
      output Real roll_authority "A[1,1] [N.m.s]";
      output Real h_eff "J_s * omega_spin [N.m.s]";
      output Real speed_rpm "Equivalent speed [r/min]";
      output Real h_cad "Momentum at CAD 3000 r/min [N.m.s]";
      output Real alpha_deg "Outer angle [deg]";
      output Real beta_deg "Inner angle [deg]";
    protected
      constant Real e_x[3] = {1.0, 0.0, 0.0};
      constant Real e_y[3] = {0.0, 1.0, 0.0};
      constant Real e_z[3] = {0.0, 0.0, 1.0};
      Real R_BO[3, 3];
      Real R_OI[3, 3];
      Real R_BI[3, 3];
      Real x_O[3];
      Real s_B[3];
      Real M_o[3, 3];
      Real M_i[3, 3];
      Real M_r[3, 3];
      Real w_o[3];
      Real w_i[3];
      Real w_s[3];
      Real s_ez[3, 3];
      Real s_xo[3, 3];
      Real dM_o[3, 3];
      Real dM_i[3, 3];
      Real dM_r[3, 3];
      Real d_xo[3];
      Real d_s[3];
      Real w_o_dot[3];
      Real w_i_dot[3];
      Real w_s_dot[3];
      Real dH[3];
    equation
      // 坐标变换与轴
      R_BO = rot_z(alpha);
      R_OI = rot_x(beta);
      R_BI = R_BO * R_OI;
      x_O = R_BO * e_x;
      s_B = R_BI * e_y;

      // 惯量张量（B 系）
      M_o = R_BO * p.I_o * transpose(R_BO);
      M_i = R_BI * p.I_i * transpose(R_BI);
      M_r = R_BI * {{p.J_t, 0.0, 0.0}, {0.0, p.J_s, 0.0}, {0.0, 0.0, p.J_t}} * transpose(R_BI);

      // 角速度
      w_o = omega_b + alpha_dot * e_z;
      w_i = w_o + beta_dot * x_O;
      w_s = w_i + omega_spin * s_B;

      // 角动量
      h_eff = p.J_s * omega_spin;
      H_red = h_eff * s_B;
      H = M_o * w_o + M_i * w_i + M_r * w_s;

      // 控制用力矩映射与简化反作用力矩
      tau_map[:, 1] = -h_eff * cross3(e_z, s_B);
      tau_map[:, 2] = -h_eff * cross3(x_O, s_B);
      tau_red = tau_map * {alpha_dot, beta_dot} - cross3(omega_b, H_red);

      // 完整模型的角动量解析导数
      s_ez = skew(e_z);
      s_xo = skew(x_O);
      dM_o = alpha_dot * (s_ez * M_o - M_o * s_ez);
      dM_i = alpha_dot * (s_ez * M_i - M_i * s_ez) + beta_dot * (s_xo * M_i - M_i * s_xo);
      dM_r = alpha_dot * (s_ez * M_r - M_r * s_ez) + beta_dot * (s_xo * M_r - M_r * s_xo);
      d_xo = alpha_dot * cross3(e_z, x_O);
      d_s = alpha_dot * cross3(e_z, s_B) + beta_dot * cross3(x_O, s_B);

      w_o_dot = omega_b_dot + alpha_ddot * e_z;
      w_i_dot = w_o_dot + beta_ddot * x_O + beta_dot * d_xo;
      w_s_dot = w_i_dot + omega_spin_dot * s_B + omega_spin * d_s;

      dH = dM_o * w_o + M_o * w_o_dot
         + dM_i * w_i + M_i * w_i_dot
         + dM_r * w_s + M_r * w_s_dot;
      tau_full = -(dH + cross3(omega_b, H));

      // 奇异性与限位检查量
      singular_values = {h_eff, h_eff * abs(cos(beta))};
      rank_value = if abs(cos(beta)) < 1.0e-9 then 1 else 2;
      roll_authority = tau_map[1, 1];
      speed_rpm = p.rpm;
      h_cad = p.h_cad;
      alpha_deg = alpha * 180.0 / PI;
      beta_deg = beta * 180.0 / PI;
    end CMGBody;
  end Components;

  package Tests "Simulation test benches"
    model ManeuverTest "Smooth 0->45->0 alpha and 0->30->0 beta maneuver"
      parameter CMG.Components.Parameters p = CMG.Components.Parameters() "DGCMG parameters";
      parameter Real duration = 8.0 "Maneuver duration [s]";
      parameter Real alpha_max_deg = 45.0 "Outer max angle [deg]";
      parameter Real beta_max_deg = 30.0 "Inner max angle [deg]";
      parameter Real omega = 2.0 * PI / duration "Env frequency [rad/s]";
      Real alpha;
      Real beta;
      Real alpha_dot;
      Real beta_dot;
      Real alpha_ddot;
      Real beta_ddot;
      CMG.Components.CMGBody body(
        p = p,
        alpha = alpha,
        beta = beta,
        alpha_dot = alpha_dot,
        beta_dot = beta_dot,
        alpha_ddot = alpha_ddot,
        beta_ddot = beta_ddot,
        omega_b = {0.0, 0.0, 0.0},
        omega_b_dot = {0.0, 0.0, 0.0},
        omega_spin = p.omega_spin,
        omega_spin_dot = 0.0);
    equation
      alpha = alpha_max_deg * PI / 180.0 * 0.5 * (1.0 - cos(omega * time));
      beta = beta_max_deg * PI / 180.0 * 0.5 * (1.0 - cos(omega * time));
      alpha_dot = alpha_max_deg * PI / 180.0 * 0.5 * omega * sin(omega * time);
      beta_dot = beta_max_deg * PI / 180.0 * 0.5 * omega * sin(omega * time);
      alpha_ddot = alpha_max_deg * PI / 180.0 * 0.5 * omega ^ 2 * cos(omega * time);
      beta_ddot = beta_max_deg * PI / 180.0 * 0.5 * omega ^ 2 * cos(omega * time);
      annotation(experiment(
        StartTime = 0,
        StopTime = 8,
        Tolerance = 1e-8,
        Interval = 0.005,
        NumberOfIntervals = 1600));
    end ManeuverTest;

    model ZeroPoseTest "Zero-pose static sanity check"
      parameter CMG.Components.Parameters p = CMG.Components.Parameters() "DGCMG parameters";
      CMG.Components.CMGBody body(
        p = p,
        alpha = 0.0,
        beta = 0.0,
        alpha_dot = 0.0,
        beta_dot = 0.0,
        alpha_ddot = 0.0,
        beta_ddot = 0.0,
        omega_b = {0.0, 0.0, 0.0},
        omega_b_dot = {0.0, 0.0, 0.0},
        omega_spin = p.omega_spin,
        omega_spin_dot = 0.0);
      annotation(experiment(
        StartTime = 0,
        StopTime = 1,
        Tolerance = 1e-8,
        Interval = 0.01,
        NumberOfIntervals = 100));
    end ZeroPoseTest;

    model SingularitySweep "Beta 0->90 deg sweep at constant rate"
      parameter CMG.Components.Parameters p = CMG.Components.Parameters() "DGCMG parameters";
      parameter Real duration = 10.0 "Sweep duration [s]";
      Real beta;
      Real beta_dot;
      CMG.Components.CMGBody body(
        p = p,
        alpha = 0.0,
        beta = beta,
        alpha_dot = 0.0,
        beta_dot = beta_dot,
        alpha_ddot = 0.0,
        beta_ddot = 0.0,
        omega_b = {0.0, 0.0, 0.0},
        omega_b_dot = {0.0, 0.0, 0.0},
        omega_spin = p.omega_spin,
        omega_spin_dot = 0.0);
    equation
      beta = (PI / 2.0) * time / duration;
      beta_dot = (PI / 2.0) / duration;
      annotation(experiment(
        StartTime = 0,
        StopTime = 10,
        Tolerance = 1e-8,
        Interval = 0.01,
        NumberOfIntervals = 1000));
    end SingularitySweep;
  end Tests;
end CMG;
