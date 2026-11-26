"""Compare several thrust curves of the same motor and quantify their spread.

Typical use: the same motor model has several data files (different sources or
test dates). This module computes the indicators of each one and the spread
between them. It also guards against a common data-quality problem: a file
whose header propellant mass is inconsistent with the certified value, which
would otherwise produce an absurd delivered Isp.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from solidprop.flight import RocketSpec, simulate_ascent
from solidprop.motor_data import ThrustCurve, compute_indicators


@dataclass(frozen=True)
class CurveSummary:
    label: str
    total_impulse: float  # [N s]
    burn_time: float  # [s]
    avg_thrust: float  # [N]
    peak_thrust: float  # [N]
    isp_delivered: float  # [s]
    m_prop_header: float  # propellant mass written in the file header [kg]
    m_prop_used: float  # propellant mass used in the calculation [kg]
    header_mismatch: bool  # True if header and certified mass differ by > tol


def override_propellant_mass(curve: ThrustCurve, m_prop: float) -> ThrustCurve:
    """Return a copy of the curve with a different propellant mass [kg]."""
    if m_prop <= 0 or m_prop >= curve.m_total:
        raise ValueError("m_prop must be > 0 and smaller than the total motor mass")
    return replace(curve, m_prop=m_prop)


def summarize(
    curves: dict[str, ThrustCurve],
    m_prop_certified: float | None = None,
    tol: float = 0.20,
) -> list[CurveSummary]:
    """Indicators for each curve.

    If ``m_prop_certified`` is given it replaces the header value in the Isp
    calculation, and files whose header differs by more than ``tol`` are flagged.
    """
    out = []
    for label, curve in curves.items():
        used = curve
        mismatch = False
        if m_prop_certified is not None:
            mismatch = abs(curve.m_prop - m_prop_certified) / m_prop_certified > tol
            used = override_propellant_mass(curve, m_prop_certified)
        ind = compute_indicators(used)
        out.append(CurveSummary(
            label=label, total_impulse=ind.total_impulse, burn_time=ind.burn_time,
            avg_thrust=ind.avg_thrust, peak_thrust=ind.peak_thrust,
            isp_delivered=ind.isp_delivered, m_prop_header=curve.m_prop,
            m_prop_used=used.m_prop, header_mismatch=mismatch,
        ))
    return out


def to_dataframe(summaries: list[CurveSummary]) -> pd.DataFrame:
    return pd.DataFrame({
        "Curve": [s.label for s in summaries],
        "Total impulse [N s]": [round(s.total_impulse, 2) for s in summaries],
        "Burn time [s]": [round(s.burn_time, 2) for s in summaries],
        "Avg thrust [N]": [round(s.avg_thrust, 2) for s in summaries],
        "Peak thrust [N]": [round(s.peak_thrust, 1) for s in summaries],
        "Isp [s]": [round(s.isp_delivered, 1) for s in summaries],
        "Header m_prop [g]": [round(s.m_prop_header * 1000, 1) for s in summaries],
        "Used m_prop [g]": [round(s.m_prop_used * 1000, 1) for s in summaries],
    })


def spread_stats(values: list[float]) -> dict:
    """Spread of one indicator across curves.

    The standard deviation is only reported for n >= 3: with two values it is
    not a meaningful statistical estimate, so only the range is given.
    """
    v = np.asarray(values, dtype=float)
    n = len(v)
    if n < 2:
        raise ValueError("need at least two curves to measure a spread")
    mean = float(v.mean())
    stats = {
        "n": n, "mean": mean, "min": float(v.min()), "max": float(v.max()),
        "range_pct": float((v.max() - v.min()) / mean * 100.0),
        "std": None, "cv_pct": None,
    }
    if n >= 3:
        stats["std"] = float(v.std(ddof=1))
        stats["cv_pct"] = stats["std"] / mean * 100.0
    return stats


def impulse_sigma_from_range(summaries: list[CurveSummary]) -> float:
    """Relative impulse scatter (fraction) estimated from the spread between curves.

    Uses half the range divided by the mean. With only 2 curves this is a rough
    estimate, not a statistical standard deviation: say so wherever it is shown.
    """
    vals = [s.total_impulse for s in summaries]
    if len(vals) < 2:
        raise ValueError("need at least two curves")
    return (max(vals) - min(vals)) / 2.0 / float(np.mean(vals))


def compare_motors(curves: dict[str, ThrustCurve], rocket: RocketSpec, dt: float = 0.005) -> pd.DataFrame:
    """Fly the same rocket with different motors and tabulate the results."""
    rows = []
    for label, curve in curves.items():
        ind = compute_indicators(curve)
        fl = simulate_ascent(curve, rocket, dt=dt)
        rows.append({
            "Motor": label,
            "Total impulse [N s]": round(ind.total_impulse, 2),
            "Avg thrust [N]": round(ind.avg_thrust, 2),
            "Apogee [m]": round(fl.apogee, 0),
            "Max velocity [m/s]": round(fl.max_velocity, 0),
            "Max accel [g]": round(fl.max_accel_g, 1),
            "Thrust/weight": round(fl.thrust_to_weight, 1),
            "Rail exit [m/s]": None if np.isnan(fl.rail_exit_velocity) else round(fl.rail_exit_velocity, 1),
        })
    return pd.DataFrame(rows)
