package CMGFaultTolerant "Bench CMG fault diagnosis / fault-tolerant roll control models"
  package Tests "MWORKS Sysplorer validation benches"

    model BenchFault
      parameter ShipRoll.Components.RollParameters ship(m = 1200.0);
      parameter CMG.Components.Parameters c(h_target = 79.2);
      parameter Integer fault_type = 0 "0 healthy, 1 outer stuck, 2 roll sensor frozen, 3 flywheel degraded, 4 inner stuck";
      parameter Boolean use_ftt = true "Enable fault-tolerant reconfiguration";
      parameter Real kp = 2.0e5 "PID proportional gain [N.m/rad]";
      parameter Real ki = 1.0e4 "PID integral gain [N.m/(rad.s)]";
      parameter Real kd = 4.0e5 "PID derivative gain [N.m.s/rad]";
      parameter Real tau_beta = 0.1 "Inner gimbal return time constant [s]";
      parameter Real outer_rate_limit = 95.5 / 79.2 "Outer gimbal rate limit [rad/s]";
      parameter Real inner_rate_limit = 50.9 / 79.2 "Inner gimbal rate limit [rad/s]";
      parameter Real fault_time = 6.0 "Fault injection time [s]";
      parameter Real detect_outer = 8.355 "Outer fault confirmation time [s]";
      parameter Real detect_sensor = 6.35 "Sensor fault confirmation time [s]";
      parameter Real detect_flywheel = 8.355 "Flywheel fault confirmation time [s]";

      Real phi(start = 0.0, fixed = true) "Roll angle [rad]";
      Real omega(start = 0.0, fixed = true) "Roll rate [rad/s]";
      Real alpha(start = 0.0, fixed = true) "Outer gimbal angle [rad]";
      Real beta(start = 0.0, fixed = true) "Inner gimbal angle [rad]";
      Real int_phi(start = 0.0, fixed = true) "PID integral [rad.s]";
      Real phi_est(start = 0.0, fixed = true) "Gyro washout roll estimate [rad]";
      discrete Real phi_frozen(start = 0.0) "Frozen roll measurement [rad]";
      Real h_actual "Actual flywheel angular momentum [N.m.s]";
      Real h_ctrl "Angular momentum used by the controller [N.m.s]";
      Real tau_des "Desired roll torque [N.m]";
      Real tau_cmg "CMG roll torque applied to the ship [N.m]";
      Real alpha_dot_cmd "Outer rate command [rad/s]";
      Real alpha_dot_pre "Outer rate before limiting [rad/s]";
      Real alpha_dot_act "Actual outer rate [rad/s]";
      Real beta_dot_cmd "Inner rate command [rad/s]";
      Real beta_dot_pre "Inner rate before limiting [rad/s]";
      Real beta_dot_act "Actual inner rate [rad/s]";
      Real phi_meas "Measured roll angle [rad]";
      Real phi_ctrl "Roll angle used by the controller [rad]";
      Real cos_eff "cos(alpha)*cos(beta)";
      Boolean outer_stuck "Outer gimbal frozen";
      Boolean inner_stuck "Inner gimbal frozen";
      Boolean angle_limited_alpha;
      Boolean angle_limited_beta;

      CMG.Components.CMGBody cmg(
        p = c,
        alpha = alpha,
        beta = beta,
        alpha_dot = alpha_dot_act,
        beta_dot = beta_dot_act,
        alpha_ddot = 0.0,
        beta_ddot = 0.0,
        omega_b = {omega, 0.0, 0.0},
        omega_b_dot = {0.0, 0.0, 0.0},
        omega_spin = h_actual / c.J_s,
        omega_spin_dot = 0.0);
      ShipRoll.Components.RegularWaveMoment wave(
        p = ship,
        H = 2.0,
        T = 8.0,
        phase = 0.0,
        r = 0.75);

    equation
      outer_stuck = fault_type == 1 and time >= fault_time;
      inner_stuck = fault_type == 4 and time >= 0.2;
      h_actual = c.h_target * (if fault_type == 3 and time >= fault_time then 0.55 else 1.0);
      h_ctrl = if fault_type == 3 and use_ftt and time >= detect_flywheel then 0.55 * c.h_target else c.h_target;

      when time >= fault_time then
        phi_frozen = pre(phi);
      end when;
      phi_meas = if fault_type == 2 and time >= fault_time then phi_frozen else phi;
      phi_ctrl = if fault_type == 2 and use_ftt and time >= detect_sensor then phi_est else phi_meas;
      der(phi_est) = if fault_type == 2 and use_ftt and time >= detect_sensor then omega - phi_est / 20.0 else omega;

      cos_eff = cos(alpha) * cos(beta);
      tau_des = -(kp * phi_ctrl + ki * int_phi + kd * omega);

      alpha_dot_pre =
        if fault_type == 1 and use_ftt and time >= detect_outer then 0.0
        else if abs(cos_eff) > 1.0e-6 then tau_des / (h_ctrl * cos_eff)
        else 0.0;
      alpha_dot_cmd = max(-outer_rate_limit, min(outer_rate_limit, alpha_dot_pre));
      alpha_dot_act = if outer_stuck then 0.0 else alpha_dot_cmd;
      angle_limited_alpha = ((alpha >= c.alpha_max - 1.0e-9 and alpha_dot_act > 0.0) or
                             (alpha <= c.alpha_min + 1.0e-9 and alpha_dot_act < 0.0));
      der(alpha) = if angle_limited_alpha then 0.0 else alpha_dot_act;

      beta_dot_pre =
        if fault_type == 1 and use_ftt and time >= detect_outer then
          (if time < detect_outer + 2.25 or beta < 35.0 * CMG.PI / 180.0 then inner_rate_limit
           else if abs(sin(alpha) * sin(beta)) > 0.30 then
             -tau_des / (h_ctrl * sin(alpha) * sin(beta))
           else 0.0)
        else -beta / tau_beta;
      beta_dot_cmd = max(-inner_rate_limit, min(inner_rate_limit, beta_dot_pre));
      beta_dot_act = if inner_stuck then 0.0 else beta_dot_cmd;
      angle_limited_beta = ((beta >= c.beta_max - 1.0e-9 and beta_dot_act > 0.0) or
                            (beta <= c.beta_min + 1.0e-9 and beta_dot_act < 0.0));
      der(beta) = if angle_limited_beta then 0.0 else beta_dot_act;

      tau_cmg = cmg.tau_red[1];
      der(phi) = omega;
      der(omega) = (wave.M + tau_cmg - ship.B_roll * omega - ship.C_roll * phi) / ship.I_eff;
      der(int_phi) = if abs(tau_cmg - tau_des) > 1.0e-9 * max(1.0, abs(tau_des)) then 0.0 else phi_ctrl;

      annotation(experiment(StartTime = 0, StopTime = 60, Tolerance = 1e-7, Interval = 0.02, NumberOfIntervals = 3000));
    end BenchFault;

    model Healthy "Healthy bench, no fault"
      extends BenchFault(fault_type = 0, use_ftt = true);
    end Healthy;

    model OuterStuckBase "Outer gimbal stuck at 6 s, no FTT"
      extends BenchFault(fault_type = 1, use_ftt = false);
    end OuterStuckBase;

    model OuterStuckFTT "Outer gimbal stuck at 6 s, FTT to inner gimbal"
      extends BenchFault(fault_type = 1, use_ftt = true);
    end OuterStuckFTT;

    model SensorFrozenBase "Roll-angle sensor frozen at 6 s, no FTT"
      extends BenchFault(fault_type = 2, use_ftt = false);
    end SensorFrozenBase;

    model SensorFrozenFTT "Roll-angle sensor frozen at 6 s, gyro washout bypass"
      extends BenchFault(fault_type = 2, use_ftt = true);
    end SensorFrozenFTT;

    model FlywheelDegradedBase "Flywheel h drops to 55% at 6 s, no FTT"
      extends BenchFault(fault_type = 3, use_ftt = false);
    end FlywheelDegradedBase;

    model FlywheelDegradedFTT "Flywheel h drops to 55% at 6 s, FTT with h estimate"
      extends BenchFault(fault_type = 3, use_ftt = true);
    end FlywheelDegradedFTT;

    model InnerStuckFTT "Inner gimbal stuck at 0.2 s, outer gimbal remains active"
      extends BenchFault(fault_type = 4, use_ftt = true);
    end InnerStuckFTT;

  end Tests;
end CMGFaultTolerant;
