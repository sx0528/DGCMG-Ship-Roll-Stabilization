"""Tests for fault diagnosis, isolation and fault-tolerant reconfiguration."""
from __future__ import annotations

import math

import numpy as np

from simulation.fault_tolerant import (
    MODE_DEGRADED,
    MODE_INNER_ALIGN,
    MODE_INNER_ROLL,
    MODE_NORMAL,
    MODE_SENSOR_BYPASS,
    FaultSpec,
    FaultTolerantConfig,
    simulate_fault_tolerant,
)


def test_healthy_run_has_no_false_alarm():
    result = simulate_fault_tolerant(
        FaultSpec(), FaultTolerantConfig(t_end=20.0, use_ftt=True)
    )
    assert result.success
    assert not any(result.detected.values())
    assert result.detection_time["primary"] is None
    assert set(np.unique(result.mode)).issubset({MODE_NORMAL})
    assert np.isfinite(result.phi).all()
    assert np.max(np.abs(np.degrees(result.phi))) < 5.0


def test_outer_stuck_is_detected_and_reconfigured_to_inner_gimbal():
    fault = FaultSpec("outer_stuck", 6.0)
    baseline = simulate_fault_tolerant(
        fault, FaultTolerantConfig(t_end=45.0, use_ftt=False)
    )
    ftt = simulate_fault_tolerant(
        fault, FaultTolerantConfig(t_end=45.0, use_ftt=True)
    )
    assert ftt.detected["outer_stuck"]
    det = ftt.detection_time["outer_stuck"]
    assert det is not None
    assert 0.0 <= det - 6.0 <= 4.0
    assert MODE_INNER_ALIGN in set(ftt.mode)
    assert MODE_INNER_ROLL in set(ftt.mode)
    assert np.max(np.abs(ftt.tau_cmg)) > 1.0
    assert ftt.summary()["tail_rms_phi_deg"] <= baseline.summary()["tail_rms_phi_deg"]
    # Inner gimbal is driven to the useful region rather than left at zero.
    assert np.max(np.abs(np.degrees(ftt.beta))) > 45.0


def test_frozen_roll_sensor_is_detected_and_switches_to_gyro_damping():
    fault = FaultSpec("roll_sensor_frozen", 6.0)
    baseline = simulate_fault_tolerant(
        fault, FaultTolerantConfig(t_end=40.0, use_ftt=False)
    )
    ftt = simulate_fault_tolerant(
        fault, FaultTolerantConfig(t_end=40.0, use_ftt=True)
    )
    assert ftt.detected["roll_sensor_frozen"]
    det = ftt.detection_time["roll_sensor_frozen"]
    assert det is not None and det - 6.0 <= 1.5
    assert MODE_SENSOR_BYPASS in set(ftt.mode)
    assert np.max(np.abs(np.degrees(ftt.phi))) < 5.0
    assert ftt.summary()["tail_rms_phi_deg"] < baseline.summary()["tail_rms_phi_deg"]


def test_flywheel_degradation_is_identified_and_derated():
    fault = FaultSpec("flywheel_degraded", 6.0, 0.55)
    ftt = simulate_fault_tolerant(
        fault, FaultTolerantConfig(t_end=35.0, use_ftt=True)
    )
    assert ftt.detected["flywheel_degraded"]
    det = ftt.detection_time["flywheel_degraded"]
    assert det is not None and 6.0 < det < 12.0
    assert abs(ftt.summary()["h_est_final"] - 79.2 * 0.55) < 0.5
    assert MODE_DEGRADED in set(ftt.mode)
    # With a single bench CMG the outer rate is already saturated under the
    # nominal wave; derating cannot restore the nominal 95.5 N m torque.
    assert ftt.summary()["tail_rms_phi_deg"] < 2.5


def test_inner_stuck_is_detected_by_startup_self_test():
    fault = FaultSpec("inner_stuck", 0.2)
    ftt = simulate_fault_tolerant(
        fault, FaultTolerantConfig(t_end=12.0, use_ftt=True)
    )
    assert ftt.detected["inner_stuck"]
    det = ftt.detection_time["inner_stuck"]
    assert det is not None and 0.2 < det < 1.2
    # The outer gimbal remains available, so roll control continues.
    assert MODE_NORMAL in set(ftt.mode)
    assert np.max(np.abs(ftt.tau_cmg)) > 10.0


def test_summary_metrics_are_finite_and_consistent():
    result = simulate_fault_tolerant(
        FaultSpec(), FaultTolerantConfig(t_end=20.0, use_ftt=True)
    )
    summary = result.summary()
    for key in (
        "max_abs_phi_deg",
        "tail_rms_phi_deg",
        "max_abs_tau_cmg_nm",
        "energy_balance_residual_J",
    ):
        assert math.isfinite(float(summary[key]))
    assert summary["max_abs_phi_deg"] >= summary["tail_max_abs_phi_deg"] - 1e-9
    assert result.config.use_ftt
