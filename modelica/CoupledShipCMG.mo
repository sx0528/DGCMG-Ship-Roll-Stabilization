within ;
package CoupledShipCMG "Ship roll + dual-gimbal CMG coupled validation benches"

  model FullScaleRegularWave "1200 t ship, H=2 m, T=8 s, CMG PD control"
    parameter ShipRoll.Components.RollParameters ship = ShipRoll.Components.RollParameters();
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5 "PD proportional gain [N.m/rad]";
    parameter Real kd = 4.0e5 "PD derivative gain [N.m.s/rad]";
    parameter Real tau_alpha = 0.1 "Outer gimbal servo time constant [s]";
    parameter Real tau_beta = 0.1 "Inner gimbal servo time constant [s]";
    parameter Real rate_limit = 2.0 "Gimbal rate limit [rad/s]";
    parameter Boolean use_cmg = true "Enable CMG torque";

    Real phi(start = 0.0, fixed = true) "Roll angle [rad]";
    Real omega(start = 0.0, fixed = true) "Roll angular velocity [rad/s]";
    Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
    Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
    Real alpha_des "Outer gimbal desired angle [rad]";
    Real alpha_dot "Outer gimbal rate [rad/s]";
    Real beta_dot "Inner gimbal rate [rad/s]";
    Real tau_cmg "CMG roll torque applied to ship [N.m]";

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
    alpha_des = max(c.alpha_min,
      min(c.alpha_max, -(tau_alpha / c.h_target) * (kp * phi + kd * omega)));
    alpha_dot = max(-rate_limit,
      min(rate_limit, (alpha_des - alpha) / tau_alpha));
    beta_dot = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (wave.M + tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end FullScaleRegularWave;

  model ScaledRegularWave "1:1000 inertia-scaled equivalent ship, H=2 m, T=8 s"
    parameter ShipRoll.Components.RollParameters ship(m = 1200.0);
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5;
    parameter Real kd = 4.0e5;
    parameter Real tau_alpha = 0.1;
    parameter Real tau_beta = 0.1;
    parameter Real rate_limit = 2.0;
    parameter Boolean use_cmg = true;

    Real phi(start = 0.0, fixed = true);
    Real omega(start = 0.0, fixed = true);
    Real alpha(start = 0.0, fixed = true);
    Real beta(start = 0.0, fixed = true);
    Real alpha_des;
    Real alpha_dot;
    Real beta_dot;
    Real tau_cmg;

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
    alpha_des = max(c.alpha_min,
      min(c.alpha_max, -(tau_alpha / c.h_target) * (kp * phi + kd * omega)));
    alpha_dot = max(-rate_limit,
      min(rate_limit, (alpha_des - alpha) / tau_alpha));
    beta_dot = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (wave.M + tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;

    annotation(experiment(
      StartTime = 0,
      StopTime = 120,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 6000));
  end ScaledRegularWave;

  model FullScaleFreeDecay "1200 t ship free decay, 5 deg initial roll"
    parameter ShipRoll.Components.RollParameters ship = ShipRoll.Components.RollParameters();
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5;
    parameter Real kd = 4.0e5;
    parameter Real tau_alpha = 0.1;
    parameter Real tau_beta = 0.1;
    parameter Real rate_limit = 2.0;
    parameter Boolean use_cmg = true;

    Real phi(start = 5.0 * ShipRoll.PI / 180.0, fixed = true);
    Real omega(start = 0.0, fixed = true);
    Real alpha(start = 0.0, fixed = true);
    Real beta(start = 0.0, fixed = true);
    Real alpha_des;
    Real alpha_dot;
    Real beta_dot;
    Real tau_cmg;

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
    alpha_des = max(c.alpha_min,
      min(c.alpha_max, -(tau_alpha / c.h_target) * (kp * phi + kd * omega)));
    alpha_dot = max(-rate_limit,
      min(rate_limit, (alpha_des - alpha) / tau_alpha));
    beta_dot = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;

    annotation(experiment(
      StartTime = 0,
      StopTime = 60,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 3000));
  end FullScaleFreeDecay;

  model ScaledFreeDecay "1:1000 inertia-scaled ship free decay, 5 deg initial roll"
    parameter ShipRoll.Components.RollParameters ship(m = 1200.0);
    parameter CMG.Components.Parameters c = CMG.Components.Parameters();
    parameter Real kp = 2.0e5;
    parameter Real kd = 4.0e5;
    parameter Real tau_alpha = 0.1;
    parameter Real tau_beta = 0.1;
    parameter Real rate_limit = 2.0;
    parameter Boolean use_cmg = true;

    Real phi(start = 5.0 * ShipRoll.PI / 180.0, fixed = true);
    Real omega(start = 0.0, fixed = true);
    Real alpha(start = 0.0, fixed = true);
    Real beta(start = 0.0, fixed = true);
    Real alpha_des;
    Real alpha_dot;
    Real beta_dot;
    Real tau_cmg;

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
    alpha_des = max(c.alpha_min,
      min(c.alpha_max, -(tau_alpha / c.h_target) * (kp * phi + kd * omega)));
    alpha_dot = max(-rate_limit,
      min(rate_limit, (alpha_des - alpha) / tau_alpha));
    beta_dot = max(-rate_limit, min(rate_limit, -beta / tau_beta));
    tau_cmg = if use_cmg then cmg.tau_red[1] else 0.0;
    der(phi) = omega;
    der(omega) = (tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
    der(alpha) = alpha_dot;
    der(beta) = beta_dot;

    annotation(experiment(
      StartTime = 0,
      StopTime = 60,
      Tolerance = 1e-7,
      Interval = 0.02,
      NumberOfIntervals = 3000));
  end ScaledFreeDecay;

end CoupledShipCMG;
