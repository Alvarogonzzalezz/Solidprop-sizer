"""Quasi-1D isentropic chamber/nozzle model for rocket motor pre-sizing.

Assumptions (standard textbook, cf. Sutton & Biblarz, *Rocket Propulsion Elements*):
    * Calorically perfect gas, constant gamma and specific gas constant R.
    * Steady, isentropic, one-dimensional flow; chamber stagnation conditions.
    * Choked throat, fully supersonic divergent section.
    * No losses (no divergence, friction or two-phase corrections): these are
      handled later as empirical efficiencies in the ML calibration layer.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

G0 = 9.80665  # standard gravity [m/s^2]
P_ATM = 101_325.0  # sea-level ambient pressure [Pa]


@dataclass(frozen=True)
class NozzleInputs:
    """Design point of the chamber/nozzle pair (SI units)."""

    p_c: float  # chamber stagnation pressure [Pa]
    t_c: float  # chamber stagnation temperature [K]
    gamma: float  # specific heat ratio [-]
    r_gas: float  # specific gas constant of the combustion products [J/(kg K)]
    a_t: float  # throat area [m^2]
    eps: float  # expansion ratio A_e / A_t [-]
    p_a: float = P_ATM  # ambient pressure [Pa]

    def __post_init__(self) -> None:
        if self.gamma <= 1.0:
            raise ValueError("gamma must be > 1")
        if self.eps < 1.0:
            raise ValueError("expansion ratio must be >= 1")
        if min(self.p_c, self.t_c, self.r_gas, self.a_t) <= 0:
            raise ValueError("p_c, t_c, r_gas and a_t must be positive")


@dataclass(frozen=True)
class NozzlePerformance:
    """Ideal performance figures at the design point."""

    mach_e: float  # exit Mach number [-]
    p_e: float  # exit static pressure [Pa]
    t_e: float  # exit static temperature [K]
    v_e: float  # exit velocity [m/s]
    c_star: float  # characteristic velocity [m/s]
    c_f: float  # thrust coefficient [-]
    mdot: float  # mass flow rate [kg/s]
    thrust: float  # thrust [N]
    isp: float  # specific impulse [s]


def area_ratio(mach: float, gamma: float) -> float:
    """Isentropic area-Mach relation A/A*."""
    g = gamma
    term = (2.0 / (g + 1.0)) * (1.0 + 0.5 * (g - 1.0) * mach**2)
    return (1.0 / mach) * term ** ((g + 1.0) / (2.0 * (g - 1.0)))


def exit_mach(eps: float, gamma: float) -> float:
    """Supersonic root of the area-Mach relation for a given A/A*."""
    if eps == 1.0:
        return 1.0
    return brentq(lambda m: area_ratio(m, gamma) - eps, 1.0 + 1e-9, 50.0)


def vandenkerckhove(gamma: float) -> float:
    """Vandenkerckhove function Gamma(gamma), appears in c* and C_F."""
    return np.sqrt(gamma) * (2.0 / (gamma + 1.0)) ** ((gamma + 1.0) / (2.0 * (gamma - 1.0)))


def pressure_ratio(mach: float, gamma: float) -> float:
    """Isentropic static-to-stagnation pressure ratio p/p_c."""
    return (1.0 + 0.5 * (gamma - 1.0) * mach**2) ** (-gamma / (gamma - 1.0))


def evaluate(inp: NozzleInputs) -> NozzlePerformance:
    """Compute ideal nozzle performance for the given design point."""
    g = inp.gamma
    m_e = exit_mach(inp.eps, g)
    pr_e = pressure_ratio(m_e, g)
    p_e = pr_e * inp.p_c
    t_e = inp.t_c / (1.0 + 0.5 * (g - 1.0) * m_e**2)
    v_e = m_e * np.sqrt(g * inp.r_gas * t_e)

    big_gamma = vandenkerckhove(g)
    c_star = np.sqrt(inp.r_gas * inp.t_c) / big_gamma
    c_f = big_gamma * np.sqrt(2.0 * g / (g - 1.0) * (1.0 - pr_e ** ((g - 1.0) / g))) \
        + (p_e - inp.p_a) / inp.p_c * inp.eps

    mdot = inp.p_c * inp.a_t / c_star
    thrust = c_f * inp.p_c * inp.a_t
    isp = c_f * c_star / G0
    return NozzlePerformance(m_e, p_e, t_e, v_e, c_star, c_f, mdot, thrust, isp)
