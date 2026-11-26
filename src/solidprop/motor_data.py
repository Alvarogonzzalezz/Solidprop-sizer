"""Load measured/manufacturer thrust curves and compute performance indicators.

Supports the RASP ``.eng`` format used by ThrustCurve.org and OpenRocket.
Indicators follow the usual solid-motor definitions:

    total impulse  I_t   = integral of F dt                [N s]
    burn time      t_b   = time at which thrust returns to zero [s]
    average thrust F_avg = I_t / t_b                       [N]
    delivered Isp        = I_t / (m_prop * g0)             [s]
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from solidprop.nozzle import G0


@dataclass(frozen=True)
class ThrustCurve:
    """A thrust-time curve plus the motor metadata from the .eng header."""

    name: str
    diameter_mm: float
    length_mm: float
    m_prop: float  # propellant mass [kg]
    m_total: float  # loaded motor mass [kg]
    time: np.ndarray  # [s], starts at 0
    thrust: np.ndarray  # [N]


@dataclass(frozen=True)
class MotorIndicators:
    total_impulse: float  # [N s]
    burn_time: float  # [s]
    avg_thrust: float  # [N]
    peak_thrust: float  # [N]
    time_to_peak: float  # [s]
    isp_delivered: float  # [s]


def load_eng(path: str | Path) -> ThrustCurve:
    """Parse a RASP .eng file (first motor in the file)."""
    header = None
    rows: list[tuple[float, float]] = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        parts = line.split()
        if header is None:
            header = parts
            continue
        if len(parts) != 2:
            break  # next motor in the file
        rows.append((float(parts[0]), float(parts[1])))
    if header is None or not rows:
        raise ValueError(f"No motor data found in {path}")

    # header: name diameter length delays m_prop m_total manufacturer
    t = np.array([0.0] + [r[0] for r in rows])
    f = np.array([0.0] + [r[1] for r in rows])
    return ThrustCurve(
        name=header[0], diameter_mm=float(header[1]), length_mm=float(header[2]),
        m_prop=float(header[4]), m_total=float(header[5]), time=t, thrust=f,
    )


def compute_indicators(curve: ThrustCurve) -> MotorIndicators:
    """Integrate the thrust curve (trapezoidal rule) and derive key indicators."""
    i_t = float(np.trapezoid(curve.thrust, curve.time))
    t_b = float(curve.time[-1])
    k = int(np.argmax(curve.thrust))
    return MotorIndicators(
        total_impulse=i_t,
        burn_time=t_b,
        avg_thrust=i_t / t_b,
        peak_thrust=float(curve.thrust[k]),
        time_to_peak=float(curve.time[k]),
        isp_delivered=i_t / (curve.m_prop * G0),
    )