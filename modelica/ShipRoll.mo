package ShipRoll "Linear single-degree-of-freedom ship roll model for MWORKS Sysplorer"
  constant Real PI = 3.14159265358979323846;

  package Components "Reusable roll and wave components"
    record RollParameters "Ship roll parameters (SI units)"
      parameter Real m = 1.2e6 "Ship mass [kg]";
      parameter Real g = 9.81 "Gravity acceleration [m/s^2]";
      parameter Real GM = 1.0 "Metacentric height [m]";
      parameter Real k_xx = 5.3 "Roll radius of gyration [m]";
      parameter Real addedInertiaRatio = 0.2 "Added roll inertia / hull roll inertia";
      parameter Real zeta = 0.05 "Linear equivalent damping ratio";
      final parameter Real I_roll = m * k_xx ^ 2 "Hull roll inertia [kg.m^2]";
      final parameter Real I_eff = I_roll * (1.0 + addedInertiaRatio) "Total effective roll inertia [kg.m^2]";
      final parameter Real C_roll = m * g * GM "Hydrostatic restoring stiffness [N.m/rad]";
      final parameter Real B_roll = 2.0 * zeta * sqrt(C_roll * I_eff) "Linear damping coefficient [N.m.s/rad]";
      final parameter Real omega_n = sqrt(C_roll / I_eff) "Undamped natural frequency [rad/s]";
      final parameter Real T_n = 2.0 * PI / omega_n "Undamped natural period [s]";
    end RollParameters;

    model RollBody "Single-DOF linear roll equation"
      parameter ShipRoll.Components.RollParameters p = ShipRoll.Components.RollParameters()
        "Ship roll parameters";
      parameter Real phi0 = 0.0 "Initial roll angle [rad]";
      parameter Real omega0 = 0.0 "Initial roll angular velocity [rad/s]";
      input Real M_wave "Wave excitation moment [N.m]";
      output Real phi "Roll angle [rad]";
      output Real omega "Roll angular velocity [rad/s]";
      output Real phi_deg "Roll angle [deg]";
      output Real omega_deg "Roll angular velocity [deg/s]";
    equation
      p.I_eff * der(omega) + p.B_roll * omega + p.C_roll * phi = M_wave;
      der(phi) = omega;
      phi_deg = phi * 180.0 / PI;
      omega_deg = omega * 180.0 / PI;
    initial equation
      phi = phi0;
      omega = omega0;
    end RollBody;

    model RegularWaveMoment "Regular wave elevation and effective wave-slope moment"
      parameter ShipRoll.Components.RollParameters p = ShipRoll.Components.RollParameters()
        "Ship roll parameters";
      parameter Real H = 2.0 "Wave height [m]";
      parameter Real T = 8.0 "Wave period [s]";
      parameter Real phase = 0.0 "Wave phase [rad]";
      parameter Real r = 0.75 "Effective wave slope reduction factor";
      output Real M "Wave roll moment [N.m]";
      output Real eta "Wave elevation [m]";
      output Real alpha "Wave surface slope [rad]";
    protected
      parameter Real A = H / 2.0 "Wave amplitude [m]";
      parameter Real omega_w = 2.0 * PI / T "Wave angular frequency [rad/s]";
      parameter Real k = omega_w ^ 2 / p.g "Deep-water wave number [rad/m]";
    equation
      eta = A * sin(omega_w * time + phase);
      alpha = -A * k * cos(omega_w * time + phase);
      M = p.C_roll * r * alpha;
    end RegularWaveMoment;
  end Components;

  package Tests "Simulation test benches"
    model FreeDecayTest "Free decay with initial roll angle"
      parameter ShipRoll.Components.RollParameters p = ShipRoll.Components.RollParameters()
        "Ship roll parameters";
      parameter Real phi0_deg = 5.0 "Initial roll angle [deg]";
      parameter Real omega0_deg_s = 0.0 "Initial roll angular velocity [deg/s]";
      ShipRoll.Components.RollBody body(
        p = p,
        phi0 = phi0_deg * PI / 180.0,
        omega0 = omega0_deg_s * PI / 180.0);
    equation
      body.M_wave = 0.0;
      annotation(experiment(
        StartTime = 0,
        StopTime = 60,
        Tolerance = 1e-8,
        Interval = 0.05,
        NumberOfIntervals = 1200));
    end FreeDecayTest;

    model RegularWaveTest "Regular-wave roll response"
      parameter ShipRoll.Components.RollParameters p = ShipRoll.Components.RollParameters()
        "Ship roll parameters";
      parameter Real H = 2.0 "Wave height [m]";
      parameter Real T = 8.0 "Wave period [s]";
      parameter Real phase = 0.0 "Wave phase [rad]";
      parameter Real r = 0.75 "Effective wave slope reduction factor";
      parameter Real phi0_deg = 0.0 "Initial roll angle [deg]";
      ShipRoll.Components.RollBody body(
        p = p,
        phi0 = phi0_deg * PI / 180.0);
      ShipRoll.Components.RegularWaveMoment wave(
        p = p,
        H = H,
        T = T,
        phase = phase,
        r = r);
    equation
      body.M_wave = wave.M;
      annotation(experiment(
        StartTime = 0,
        StopTime = 120,
        Tolerance = 1e-8,
        Interval = 0.05,
        NumberOfIntervals = 2400));
    end RegularWaveTest;

    model RegularWaveResonantTest "Regular-wave roll response near resonance"
      parameter ShipRoll.Components.RollParameters p = ShipRoll.Components.RollParameters()
        "Ship roll parameters";
      parameter Real H = 2.0 "Wave height [m]";
      parameter Real T = p.T_n "Wave period equal to T_n [s]";
      parameter Real phase = 0.0 "Wave phase [rad]";
      parameter Real r = 0.75 "Effective wave slope reduction factor";
      parameter Real phi0_deg = 0.0 "Initial roll angle [deg]";
      ShipRoll.Components.RollBody body(
        p = p,
        phi0 = phi0_deg * PI / 180.0);
      ShipRoll.Components.RegularWaveMoment wave(
        p = p,
        H = H,
        T = T,
        phase = phase,
        r = r);
    equation
      body.M_wave = wave.M;
      annotation(experiment(
        StartTime = 0,
        StopTime = 240,
        Tolerance = 1e-8,
        Interval = 0.05,
        NumberOfIntervals = 4800));
    end RegularWaveResonantTest;
  end Tests;
end ShipRoll;
