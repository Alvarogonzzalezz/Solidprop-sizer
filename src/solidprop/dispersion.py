"""Monte Carlo dispersion of flight performance.

Real motors and rockets never match their nominal values: total impulse varies
from motor to motor, mass depends on how the rocket was built, C_d is uncertain.
Here we perturb those inputs and look at the spread of the results.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from solidprop.flight import RocketSpec, simulate_ascent
from solidprop.motor_data import ThrustCurve


@dataclass(frozen=True)
class DispersionSpec:
    """1-sigma relative dispersions of the inputs (Gaussian, in fractions)."""

    impulse: float = 0.03  # motor-to-motor total impulse scatter
    mass: float = 0.03  # rocket dry-mass uncertainty
    cd: float = 0.15  # drag coefficient uncertainty


@dataclass(frozen=True)
class DispersionResult:
    apogee: np.ndarray
    max_velocity: np.ndarray
    inputs: dict  # sampled inputs, for sensitivity plots

    def summary(self, values: np.ndarray) -> dict:
        return {
            "mean": float(values.mean()),
            "std": float(values.std(ddof=1)),
            "p5": float(np.percentile(values, 5)),
            "p95": float(np.percentile(values, 95)),
        }


def run_monte_carlo(
    curve: ThrustCurve,
    rocket: RocketSpec,
    spec: DispersionSpec = DispersionSpec(),
    n: int = 200,
    seed: int | None = 42,
    dt: float = 0.01,
) -> DispersionResult:
    """Run ``n`` perturbed flights and collect apogee and peak velocity."""
    if n < 2:
        raise ValueError("n must be >= 2")
    rng = np.random.default_rng(seed)
    k_i = 1.0 + spec.impulse * rng.standard_normal(n)
    k_m = 1.0 + spec.mass * rng.standard_normal(n)
    k_c = np.clip(1.0 + spec.cd * rng.standard_normal(n), 0.05, None)

    apo = np.empty(n)
    vmax = np.empty(n)
    for i in range(n):
        r = replace(rocket, m_dry=rocket.m_dry * k_m[i], cd=rocket.cd * k_c[i])
        res = simulate_ascent(curve, r, thrust_scale=k_i[i], dt=dt)
        apo[i], vmax[i] = res.apogee, res.max_velocity
    return DispersionResult(apo, vmax, {"impulse": k_i, "mass": k_m, "cd": k_c})


def sensitivity(result: DispersionResult) -> dict[str, dict[str, float]]:
    """Which input drives the apogee scatter?

    Returns, for each sampled input, its linear correlation with the apogee and its
    approximate share of the apogee variance (r^2 normalised to 100 %). The shares are
    exact only for independent inputs and a roughly linear response, which holds for
    the small dispersions used here; treat them as a ranking, not as exact numbers.
    """
    r = {}
    for name, values in result.inputs.items():
        if np.std(values) == 0.0 or np.std(result.apogee) == 0.0:
            r[name] = 0.0
        else:
            r[name] = float(np.corrcoef(values, result.apogee)[0, 1])
    total = sum(v * v for v in r.values())
    return {name: {"correlation": v, "variance_share": (v * v / total if total > 0 else 0.0)}
            for name, v in r.items()}
