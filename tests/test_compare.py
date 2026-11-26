"""Tests for curve comparison and the propellant-mass sanity guard."""
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from solidprop.compare import (check_fit, compare_motors, impulse_sigma_from_range,
                               override_propellant_mass, spread_stats, summarize,
                               to_dataframe)
from solidprop.flight import RocketSpec
from solidprop.motor_data import load_eng

DATA = Path(__file__).parent / "data" / "klima_d9_sample.eng"


def _curve_with_wrong_header_mass():
    """Same curve as the sample, but with a 9 g header mass (a real file had this error)."""
    return replace(load_eng(DATA), m_prop=0.009)


def test_wrong_header_mass_gives_absurd_isp_without_override():
    s = summarize({"bad": _curve_with_wrong_header_mass()})[0]
    assert s.isp_delivered > 200.0  # silly value for a hobby motor


def test_override_fixes_isp_and_flags_the_mismatch():
    s = summarize({"bad": _curve_with_wrong_header_mass()}, m_prop_certified=0.016)[0]
    assert s.header_mismatch
    assert math.isclose(s.isp_delivered, 127.0, rel_tol=0.05)
    assert s.m_prop_used == 0.016


def test_consistent_header_is_not_flagged():
    s = summarize({"ok": load_eng(DATA)}, m_prop_certified=0.016)[0]
    assert not s.header_mismatch


def test_override_rejects_impossible_mass():
    with pytest.raises(ValueError):
        override_propellant_mass(load_eng(DATA), 0.5)


def test_spread_with_two_curves_reports_range_but_no_std():
    st = spread_stats([20.0, 20.6])
    assert st["n"] == 2 and st["std"] is None
    assert math.isclose(st["range_pct"], 0.6 / 20.3 * 100, rel_tol=1e-9)


def test_spread_with_three_or_more_reports_std():
    st = spread_stats([19.8, 20.0, 20.6])
    assert math.isclose(st["std"], float(np.std([19.8, 20.0, 20.6], ddof=1)))


def test_dataframe_has_one_row_per_curve():
    df = to_dataframe(summarize({"a": load_eng(DATA), "b": load_eng(DATA)}))
    assert len(df) == 2 and "Total impulse [N s]" in df.columns


def test_impulse_sigma_is_half_range_over_mean():
    a = load_eng(DATA)
    b = replace(a, thrust=a.thrust * 1.03)
    sig = impulse_sigma_from_range(summarize({"a": a, "b": b}))
    assert math.isclose(sig, 0.03 / 2.0 / 1.015, rel_tol=1e-6)


def test_impulse_sigma_needs_two_curves():
    with pytest.raises(ValueError):
        impulse_sigma_from_range(summarize({"a": load_eng(DATA)}))


def test_stronger_motor_gives_higher_apogee():
    a = load_eng(DATA)
    strong = replace(a, thrust=a.thrust * 2.0)
    df = compare_motors({"weak": a, "strong": strong}, RocketSpec(0.10, 0.0416, 0.5))
    assert df.loc[1, "Apogee [m]"] > df.loc[0, "Apogee [m]"]
    assert len(df) == 2


def test_motor_comparison_too_heavy_rocket_does_not_lift_off():
    df = compare_motors({"d9": load_eng(DATA)}, RocketSpec(5.0, 0.0416, 0.5))
    assert df.loc[0, "Apogee [m]"] == 0.0
    assert df.loc[0, "Rail exit [m/s]"] is None or np.isnan(df.loc[0, "Rail exit [m/s]"])


def test_fit_ok_for_matching_motor():
    c = replace(load_eng(DATA), diameter_mm=18.0, length_mm=70.0)
    assert check_fit(c, 18.0, 100.0) == "OK"


def test_fit_rejects_wider_or_longer_motor():
    c = replace(load_eng(DATA), diameter_mm=24.0, length_mm=70.0)
    assert check_fit(c, 18.0, 100.0) == "Too wide"
    c2 = replace(load_eng(DATA), diameter_mm=18.0, length_mm=120.0)
    assert check_fit(c2, 18.0, 100.0) == "Too long"
    c3 = replace(load_eng(DATA), diameter_mm=29.0, length_mm=120.0)
    assert check_fit(c3, 18.0, 100.0) == "Too wide and long"


def test_fit_flags_adapter_for_much_narrower_motor():
    c = replace(load_eng(DATA), diameter_mm=13.0, length_mm=50.0)
    assert check_fit(c, 18.0, 100.0) == "Needs adapter"


def test_motor_comparison_does_not_fly_motors_that_do_not_fit():
    ok = replace(load_eng(DATA), diameter_mm=18.0, length_mm=70.0)
    big = replace(ok, diameter_mm=29.0, thrust=ok.thrust * 5)
    df = compare_motors({"ok": ok, "big": big}, RocketSpec(0.10, 0.0416, 0.5),
                        mount_diameter_mm=18.0, mount_length_mm=100.0)
    assert df.loc[0, "Fit"] == "OK" and df.loc[0, "Apogee [m]"] > 0
    assert df.loc[1, "Fit"] == "Too wide" and np.isnan(df.loc[1, "Apogee [m]"])
