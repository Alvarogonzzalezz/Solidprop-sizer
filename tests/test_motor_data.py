"""Check the indicators against the manufacturer's certified Klima D9 values."""
import math
from pathlib import Path

from solidprop.motor_data import compute_indicators, load_eng

DATA = Path(__file__).parent / "data" / "klima_d9_sample.eng"


def test_header_is_parsed():
    c = load_eng(DATA)
    assert c.name == "D9"
    assert math.isclose(c.m_prop, 0.0161)
    assert c.time[0] == 0.0 and c.thrust[0] == 0.0


def test_total_impulse_close_to_certified_20_ns():
    ind = compute_indicators(load_eng(DATA))
    assert math.isclose(ind.total_impulse, 20.0, rel_tol=0.01)  # certified: 20.0 Ns


def test_burn_time_and_peak():
    ind = compute_indicators(load_eng(DATA))
    assert math.isclose(ind.burn_time, 2.24, abs_tol=0.05)
    assert math.isclose(ind.peak_thrust, 25.0)


def test_delivered_isp_close_to_published_127_s():
    ind = compute_indicators(load_eng(DATA))
    assert math.isclose(ind.isp_delivered, 127.0, rel_tol=0.01)