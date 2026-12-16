within ;
package CoupledShipCMGControl "Controlled roll-CMG validation benches (PID/LQR + constrained allocation)"

  model FullRegPID "1200 t ship, regular wave H=2 m T=8 s, PID"
    parameter ShipRoll.Components.RollParameters ship = ShipRoll.Components.RollParameters();
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5 "Proportional gain [N.m/rad]";
    parameter Real ki = 1.0e4 "Integral gain [N.m/(rad.s)]";
    parameter Real kd = 4.0e5 "Derivative gain [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 0.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);
    ShipRoll.Components.RegularWaveMoment wave(
      p = ship,
      H = 2.0,
      T = 8.0,
      phase = 0.0,
      r = 0.75);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(kp * phi + ki * int_phi + kd * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (wave.M + tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = if abs(tau_cmg - tau_des) > 1.0e-9 * max(1.0, abs(tau_des)) then 0.0 else phi;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end FullRegPID;

  model FullRegLQR "1200 t ship, regular wave H=2 m T=8 s, LQR"
    parameter ShipRoll.Components.RollParameters ship = ShipRoll.Components.RollParameters();
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real k_phi = 42.47358970413561 "LQR gain on roll angle [N.m/rad]";
    parameter Real k_omega = 789.4679276606477 "LQR gain on roll rate [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 0.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);
    ShipRoll.Components.RegularWaveMoment wave(
      p = ship,
      H = 2.0,
      T = 8.0,
      phase = 0.0,
      r = 0.75);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(k_phi * phi + k_omega * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (wave.M + tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = 0.0;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end FullRegLQR;

  model ScaledRegPID "1:1000 inertia-scaled ship, regular wave H=2 m T=8 s, PID"
    parameter ShipRoll.Components.RollParameters ship(m = 1200.0);
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5 "Proportional gain [N.m/rad]";
    parameter Real ki = 1.0e4 "Integral gain [N.m/(rad.s)]";
    parameter Real kd = 4.0e5 "Derivative gain [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 0.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);
    ShipRoll.Components.RegularWaveMoment wave(
      p = ship,
      H = 2.0,
      T = 8.0,
      phase = 0.0,
      r = 0.75);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(kp * phi + ki * int_phi + kd * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (wave.M + tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = if abs(tau_cmg - tau_des) > 1.0e-9 * max(1.0, abs(tau_des)) then 0.0 else phi;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end ScaledRegPID;

  model ScaledRegLQR "1:1000 inertia-scaled ship, regular wave H=2 m T=8 s, LQR"
    parameter ShipRoll.Components.RollParameters ship(m = 1200.0);
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real k_phi = 21970.850857625148 "LQR gain on roll angle [N.m/rad]";
    parameter Real k_omega = 40152.07950535078 "LQR gain on roll rate [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 0.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);
    ShipRoll.Components.RegularWaveMoment wave(
      p = ship,
      H = 2.0,
      T = 8.0,
      phase = 0.0,
      r = 0.75);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(k_phi * phi + k_omega * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (wave.M + tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = 0.0;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end ScaledRegLQR;

  model FullFreePID "1200 t ship, free decay 5 deg, PID"
    parameter ShipRoll.Components.RollParameters ship = ShipRoll.Components.RollParameters();
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5 "Proportional gain [N.m/rad]";
    parameter Real ki = 1.0e4 "Integral gain [N.m/(rad.s)]";
    parameter Real kd = 4.0e5 "Derivative gain [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 5.0 * ShipRoll.PI / 180.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(kp * phi + ki * int_phi + kd * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = if abs(tau_cmg - tau_des) > 1.0e-9 * max(1.0, abs(tau_des)) then 0.0 else phi;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end FullFreePID;

  model FullFreeLQR "1200 t ship, free decay 5 deg, LQR"
    parameter ShipRoll.Components.RollParameters ship = ShipRoll.Components.RollParameters();
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real k_phi = 42.47358970413561 "LQR gain on roll angle [N.m/rad]";
    parameter Real k_omega = 789.4679276606477 "LQR gain on roll rate [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 5.0 * ShipRoll.PI / 180.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(k_phi * phi + k_omega * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = 0.0;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end FullFreeLQR;

  model ScaledFreePID "1:1000 inertia-scaled ship, free decay 5 deg, PID"
    parameter ShipRoll.Components.RollParameters ship(m = 1200.0);
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5 "Proportional gain [N.m/rad]";
    parameter Real ki = 1.0e4 "Integral gain [N.m/(rad.s)]";
    parameter Real kd = 4.0e5 "Derivative gain [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 5.0 * ShipRoll.PI / 180.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(kp * phi + ki * int_phi + kd * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = if abs(tau_cmg - tau_des) > 1.0e-9 * max(1.0, abs(tau_des)) then 0.0 else phi;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end ScaledFreePID;

  model ScaledFreeLQR "1:1000 inertia-scaled ship, free decay 5 deg, LQR"
    parameter ShipRoll.Components.RollParameters ship(m = 1200.0);
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real k_phi = 21970.850857625148 "LQR gain on roll angle [N.m/rad]";
    parameter Real k_omega = 40152.07950535078 "LQR gain on roll rate [N.m.s/rad]";
    parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 5.0 * ShipRoll.PI / 180.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real int_phi(start = 0.0, fixed = true) "PID roll-angle integral [rad.s]";
    Real tau_des "Desired roll torque [N.m]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";
    Real alpha_dot "Constrained outer gimbal rate [rad/s]";
    Real beta_dot "Constrained inner gimbal rate [rad/s]";
    Real raw_alpha_dot "Unconstrained outer rate request [rad/s]";
    Real alpha_dot_pre "Rate-limited outer rate [rad/s]";
    Real beta_dot_pre "Rate-limited inner rate [rad/s]";
    Real cos_eff "cos(alpha)*cos(beta)";
    Boolean angle_limited "Outer gimbal at a travel limit";
    Boolean beta_angle_limited "Inner gimbal at a travel limit";

    CMG.Components.CMGBody cmg(
      p = c,
      alpha = alpha,
      beta = beta,
      alpha_dot = alpha_dot,
      beta_dot = beta_dot,
      alpha_ddot = 0.0,
      beta_ddot = 0.0,
      omega_b = {omega, 0.0, 0.0},
      omega_b_dot = {0.0, 0.0, 0.0},
      omega_spin = c.omega_spin,
      omega_spin_dot = 0.0);

  equation
    cos_eff = cos(alpha) * cos(beta);
    tau_des = -(k_phi * phi + k_omega * omega);
    raw_alpha_dot = if abs(cos_eff) > 1.0e-6 then tau_des / (c.h_target * cos_eff) else 0.0;
    alpha_dot_pre = max(-rate_limit, min(rate_limit, raw_alpha_dot));
    angle_limited = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_pre > 0.0) or (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_pre < 0.0));
    alpha_dot = if angle_limited then 0.0 else alpha_dot_pre;
    beta_dot_pre = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    beta_angle_limited = ((beta >= c.beta_max - 1.0e-9 and beta_dot_pre > 0.0) or (beta <= c.beta_min + 1.0e-9 and beta_dot_pre < 0.0));
    beta_dot = if beta_angle_limited then 0.0 else beta_dot_pre;
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;
    der(int_phi) = 0.0;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end ScaledFreeLQR;

end CoupledShipCMGControl;
