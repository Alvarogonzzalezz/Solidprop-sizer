"""Sanity checks against closed-form limits and textbook values."""
import math

import pytest

from solidprop.nozzle import NozzleInputs, area_ratio, evaluate, exit_mach

BASE = dict(p_c=7e6, t_c=3300.0, gamma=1.2, r_gas=8314.46 / 22.0, a_t=1e-3)


def test_area_mach_roundtrip():
    m = exit_mach(10.0, 1.2)
    assert m > 1.0
    assert math.isclose(area_ratio(m, 1.2), 10.0, rel_tol=1e-9)


def test_textbook_mach_for_eps_2_gamma_1p4():
    # Anderson, Modern Compressible Flow, tables: A/A*=2 -> M ~ 2.197 (gamma=1.4)
    assert math.isclose(exit_mach(2.0, 1.4), 2.197, abs_tol=2e-3)


def test_thrust_equals_mdot_ve_plus_pressure_term():
    inp = NozzleInputs(eps=8.0, **BASE)
    perf = evaluate(inp)
    a_e = inp.a_t * inp.eps
    momentum = perf.mdot * perf.v_e + (perf.p_e - inp.p_a) * a_e
    assert math.isclose(perf.thrust, momentum, rel_tol=1e-9)


def test_isp_consistency():
    perf = evaluate(NozzleInputs(eps=8.0, **BASE))
    assert math.isclose(perf.isp, perf.thrust / (perf.mdot * 9.80665), rel_tol=1e-9)


def test_isp_in_realistic_range_for_composite_propellant():
    perf = evaluate(NozzleInputs(eps=10.0, **BASE))
    assert 230.0 < perf.isp < 320.0


@pytest.mark.parametrize("bad", [dict(gamma=1.0), dict(eps=0.5), dict(p_c=-1.0)])
def test_invalid_inputs_rejected(bad):
    with pytest.raises(ValueError):
        NozzleInputs(**{**BASE, "eps": 8.0, **bad})
