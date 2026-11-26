"""Sanity checks for the flight model and the Monte Carlo dispersion."""
import math
from pathlib import Path

import numpy as np

from solidprop.dispersion import DispersionSpec, run_monte_carlo
from solidprop.flight import G, RocketSpec, air_density, simulate_ascent
from solidprop.motor_data import load_eng

DATA = Path(__file__).parent / "data" / "klima_d9_sample.eng"
ROCKET = RocketSpec(m_dry=0.10, diameter=0.0416, cd=0.5)


def test_air_density_sea_level_and_decay():
    assert math.isclose(air_density(0.0), 1.225, rel_tol=1e-9)
    assert air_density(1000.0) < air_density(0.0)


def test_drag_free_apogee_matches_ballistic_formula():
    """With C_d = 0 the coast phase is pure ballistics: h = h_b + v_b^2 / 2g."""
    curve = load_eng(DATA)
    res = simulate_ascent(curve, RocketSpec(0.10, 0.0416, 0.0), dt=0.001)
    k = int(round(res.burnout_time / 0.001))
    expected = res.altitude[k] + res.velocity[k] ** 2 / (2 * G)
    assert math.isclose(res.apogee, expected, rel_tol=0.01)


def test_heavier_rocket_flies_lower():
    curve = load_eng(DATA)
    light = simulate_ascent(curve, RocketSpec(0.08, 0.0416, 0.5))
    heavy = simulate_ascent(curve, RocketSpec(0.14, 0.0416, 0.5))
    assert light.apogee > heavy.apogee


def test_more_drag_flies_lower():
    curve = load_eng(DATA)
    slim = simulate_ascent(curve, RocketSpec(0.10, 0.0416, 0.3))
    draggy = simulate_ascent(curve, RocketSpec(0.10, 0.0416, 0.9))
    assert slim.apogee > draggy.apogee


def test_rocket_too_heavy_never_lifts_off():
    curve = load_eng(DATA)
    res = simulate_ascent(curve, RocketSpec(5.0, 0.0416, 0.5))
    assert res.apogee == 0.0


def test_monte_carlo_is_reproducible_and_has_spread():
    curve = load_eng(DATA)
    a = run_monte_carlo(curve, ROCKET, DispersionSpec(), n=30, seed=1)
    b = run_monte_carlo(curve, ROCKET, DispersionSpec(), n=30, seed=1)
    assert np.allclose(a.apogee, b.apogee)
    assert a.apogee.std() > 0.0
    # More impulse -> higher apogee (positive correlation)
    assert np.corrcoef(a.inputs["impulse"], a.apogee)[0, 1] > 0.3


def test_report_contains_key_sections():
    from solidprop.motor_data import compute_indicators
    from solidprop.report import build_report

    curve = load_eng(DATA)
    flight = simulate_ascent(curve, ROCKET)
    text = build_report("D9", compute_indicators(curve), ROCKET, flight,
                        dispersion={"mean": 370.0, "std": 30.0, "p5": 320.0, "p95": 430.0},
                        openrocket_apogee=350.0)
    for needle in ["Technical summary", "Apogee", "OpenRocket", "Monte Carlo", "Limitations"]:
        assert needle in text


def test_sensitivity_signs_and_shares():
    from solidprop.dispersion import sensitivity
    curve = load_eng(DATA)
    res = run_monte_carlo(curve, ROCKET, DispersionSpec(), n=150, seed=3)
    sens = sensitivity(res)
    assert sens["impulse"]["correlation"] > 0.0   # more impulse, higher apogee
    assert sens["mass"]["correlation"] < 0.0      # heavier, lower apogee
    assert sens["cd"]["correlation"] < 0.0        # more drag, lower apogee
    assert math.isclose(sum(v["variance_share"] for v in sens.values()), 1.0, rel_tol=1e-9)


def test_sensitivity_zero_dispersion_input_has_zero_share():
    from solidprop.dispersion import sensitivity
    curve = load_eng(DATA)
    res = run_monte_carlo(curve, ROCKET, DispersionSpec(impulse=0.03, mass=0.0, cd=0.0), n=60, seed=5)
    sens = sensitivity(res)
    assert sens["mass"]["variance_share"] == 0.0 and sens["cd"]["variance_share"] == 0.0
    assert math.isclose(sens["impulse"]["variance_share"], 1.0, rel_tol=1e-9)


def test_apogee_is_converged_in_time_step():
    """Halving the integration step should barely change the apogee (< 1 %)."""
    curve = load_eng(DATA)
    coarse = simulate_ascent(curve, ROCKET, dt=0.005).apogee
    fine = simulate_ascent(curve, ROCKET, dt=0.001).apogee
    assert abs(coarse - fine) / fine < 0.01
