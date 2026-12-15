"""波浪扰动模型：规则波、JONSWAP 不规则波与波浪力矩。

波浪采用线性波理论。海面升高由若干谐波叠加：
    eta(t) = sum_i A_i * sin(omega_i * t + phase_i)

深水/有限水深频散关系：
    omega^2 = g * k * tanh(k * h)

横摇波浪力矩采用“有效波倾角”模型：
    M_wave(t) = C_roll * r * alpha_eff(t)
其中 C_roll = m g GM，r 为有效波倾角修正系数，
alpha_eff = -sum_i A_i k_i cos(omega_i t + phase_i) 为有效波面斜率。
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable

import numpy as np

from simulation.parameters import ShipRollParameters

G = 9.81


@dataclass(frozen=True)
class WaveComponent:
    """单个规则波分量。"""

    amplitude: float       # 波幅 [m]
    frequency: float       # 圆频率 [rad/s]
    phase: float           # 初相位 [rad]


def regular_wave(
    height: float,
    period: float,
    phase: float = 0.0,
) -> list[WaveComponent]:
    """生成规则波：波高 H、周期 T。"""
    if height <= 0:
        raise ValueError("height must be positive")
    if period <= 0:
        raise ValueError("period must be positive")
    omega = 2.0 * math.pi / period
    return [WaveComponent(amplitude=height / 2.0, frequency=omega, phase=phase)]


def jonswap_spectrum(
    frequency: np.ndarray | float,
    peak_frequency: float,
    significant_wave_height: float,
    gamma: float = 3.3,
) -> np.ndarray:
    """JONSWAP 波浪谱 S(f)，f 单位 Hz，结果单位 m^2/Hz。

    使用带形状参数 gamma 的标准形式；调用方通常还会把谱归一化，
    使 4*sqrt(m0) 等于目标有义波高 Hs。
    """
    f = np.asarray(frequency, dtype=float)
    if np.any(f <= 0):
        raise ValueError("frequency must be positive")
    fp = float(peak_frequency)
    hs = float(significant_wave_height)
    if fp <= 0 or hs <= 0:
        raise ValueError("peak_frequency and significant_wave_height must be positive")
    if gamma < 1.0:
        raise ValueError("gamma must be >= 1")

    sigma = np.where(f <= fp, 0.07, 0.09)
    r = np.exp(-((f - fp) ** 2) / (2.0 * sigma ** 2 * fp ** 2))
    spectrum = (
        (5.0 / 16.0)
        * hs ** 2
        * fp ** 4
        * f ** (-5.0)
        * np.exp(-1.25 * (fp / f) ** 4)
        * gamma ** r
    )
    return spectrum


def irregular_wave(
    significant_wave_height: float,
    peak_period: float,
    n_components: int = 100,
    seed: int = 42,
    gamma: float = 3.3,
    f_min_factor: float = 0.2,
    f_max_factor: float = 4.0,
) -> list[WaveComponent]:
    """生成 JONSWAP 不规则波分量（随机相位叠加）。

    将谱在 [f_min_factor*fp, f_max_factor*fp] 上离散为 n_components 个
    等宽频率带，并按 4*sqrt(m0)=Hs 归一化到目标有义波高。
    """
    if significant_wave_height <= 0:
        raise ValueError("significant_wave_height must be positive")
    if peak_period <= 0:
        raise ValueError("peak_period must be positive")
    if n_components < 1:
        raise ValueError("n_components must be >= 1")

    fp = 1.0 / float(peak_period)
    f_edges = np.linspace(f_min_factor * fp, f_max_factor * fp, n_components + 1)
    f_centers = 0.5 * (f_edges[:-1] + f_edges[1:])
    df = float(f_edges[1] - f_edges[0])

    spectrum = jonswap_spectrum(
        f_centers, fp, significant_wave_height, gamma=gamma
    )
    m0_raw = float(np.trapezoid(spectrum, f_centers))
    if m0_raw <= 0:
        raise RuntimeError("JONSWAP spectrum has zero variance in selected band")

    target_m0 = (significant_wave_height / 4.0) ** 2
    spectrum = spectrum * target_m0 / m0_raw
    amplitudes = np.sqrt(2.0 * spectrum * df)

    rng = np.random.default_rng(seed)
    phases = rng.uniform(0.0, 2.0 * math.pi, n_components)
    return [
        WaveComponent(float(a), float(2.0 * math.pi * f), float(p))
        for a, f, p in zip(amplitudes, f_centers, phases)
    ]


def wavenumber(omega: float, depth: float | None = None) -> float:
    """由频散关系求波数 k [rad/m]。depth=None 表示深水。"""
    omega = float(omega)
    if omega <= 0:
        return 0.0
    k0 = omega * omega / G
    if depth is None or not math.isfinite(depth):
        return k0
    if depth <= 0:
        raise ValueError("depth must be positive")

    # 有限水深：omega^2 = g k tanh(k h)，牛顿迭代
    k = k0
    for _ in range(50):
        th = math.tanh(k * depth)
        f = G * k * th - omega * omega
        df = G * th + G * k * depth * (1.0 - th * th)
        if df == 0:
            break
        k_new = k - f / df
        if abs(k_new - k) < 1e-12 * max(1.0, abs(k)):
            k = k_new
            break
        k = k_new
    return k


def wave_elevation(t: float, components: Iterable[WaveComponent]) -> float:
    """t 时刻海面升高 eta(t) [m]。"""
    return float(
        sum(c.amplitude * math.sin(c.frequency * t + c.phase) for c in components)
    )


def wave_slope(
    t: float,
    components: Iterable[WaveComponent],
    depth: float | None = None,
) -> float:
    """t 时刻波面斜率 alpha(t) [rad]（沿传播方向）。"""
    slope = 0.0
    for c in components:
        k = wavenumber(c.frequency, depth)
        slope -= c.amplitude * k * math.cos(c.frequency * t + c.phase)
    return float(slope)


def wave_excitation_moment(
    t: float,
    components: Iterable[WaveComponent],
    params: ShipRollParameters,
    slope_reduction: float = 0.75,
    depth: float | None = None,
) -> float:
    """波浪横摇激励力矩 M_wave(t) [N*m]（有效波倾角模型）。"""
    if not 0.0 < slope_reduction <= 1.0:
        raise ValueError("slope_reduction must be in (0, 1]")
    return float(
        params.restoring_coefficient
        * slope_reduction
        * wave_slope(t, components, depth)
    )


def wave_components_metrics(components: Iterable[WaveComponent]) -> dict[str, float]:
    """返回波浪分量的统计指标。"""
    comps = list(components)
    amplitudes = np.array([c.amplitude for c in comps], dtype=float)
    frequencies = np.array([c.frequency for c in comps], dtype=float)
    hs = 4.0 * float(np.sqrt(np.sum(amplitudes ** 2 / 2.0))) if len(comps) else 0.0
    return {
        "n_components": float(len(comps)),
        "significant_wave_height_m": hs,
        "max_amplitude_m": float(amplitudes.max()) if len(comps) else 0.0,
        "min_period_s": float(2.0 * math.pi / frequencies.max()) if len(comps) else 0.0,
        "max_period_s": float(2.0 * math.pi / frequencies.min()) if len(comps) else 0.0,
    }
