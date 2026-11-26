"""1-DOF vertical ascent simulation driven by a measured thrust curve.

Model (deliberately simple and explainable):
    * Vertical flight, constant gravity, ISA troposphere air density.
    * Propellant mass burns in proportion to the impulse delivered so far.
    * Quadratic drag with constant C_d referenced to the body cross-section.
    * The rocket stays on the pad until thrust exceeds its weight.
    * The simulation ends at apogee (recovery is not modelled).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from solidprop.motor_data import ThrustCurve

G = 9.80665  # [m/s^2]


def air_density(h: float) -> float:
    """ISA density in the troposphere [kg/m^3] at altitude h [m]."""
    h = max(h, 0.0)
    return 1.225 * (1.0 - 2.25577e-5 * h) ** 4.25588


@dataclass(frozen=True)
class RocketSpec:
    m_dry: float  # rocket mass WITHOUT the motor [kg]
    diameter: float  # body diameter [m]
    cd: float  # drag coefficient [-]
    rail_length: float = 1.0  # launch rail length [m]


@dataclass(frozen=True)
class FlightResult:
    time: np.ndarray
    altitude: np.ndarray
    velocity: np.ndarray
    acceleration: np.ndarray
    mass: np.ndarray
    apogee: float
    t_apogee: float
    max_velocity: float
    max_accel_g: float  # max |a| / g
    burnout_time: float
    burnout_altitude: float
    rail_exit_velocity: float  # NaN if the rocket never leaves the rail
    thrust_to_weight: float  # at ignition peak thrust / loaded weight


def simulate_ascent(
    curve: ThrustCurve,
    rocket: RocketSpec,
    thrust_scale: float = 1.0,
    dt: float = 0.005,
    t_max: float = 120.0,
) -> FlightResult:
    """Integrate the vertical ascent until apogee (semi-implicit Euler)."""
    if rocket.m_dry <= 0 or rocket.diameter <= 0 or rocket.cd < 0:
        raise ValueError("m_dry and diameter must be > 0, cd >= 0")

    area = np.pi * (rocket.diameter / 2.0) ** 2
    t_b = float(curve.time[-1])
    m_case = curve.m_total - curve.m_prop  # motor mass without propellant
    total_impulse = float(np.trapezoid(curve.thrust, curve.time)) * thrust_scale

    # Thrust and delivered-impulse tables on the simulation time grid
    t_grid = np.arange(0.0, t_b + dt, dt)
    f_grid = np.interp(t_grid, curve.time, curve.thrust, right=0.0) * thrust_scale
    i_cum = np.concatenate(([0.0], np.cumsum(0.5 * (f_grid[1:] + f_grid[:-1]) * dt)))
    prop_left = curve.m_prop * np.clip(1.0 - i_cum / total_impulse, 0.0, 1.0)

    ts, hs, vs, as_, ms = [], [], [], [], []
    h = v = 0.0
    t = 0.0
    on_pad = True
    rail_v = float("nan")
    n = len(t_grid)

    while t < t_max:
        k = min(int(round(t / dt)), n - 1)
        thrust = f_grid[k] if t <= t_b else 0.0
        mass = rocket.m_dry + m_case + (prop_left[k] if t <= t_b else 0.0)
        weight = mass * G
        drag = 0.5 * air_density(h) * rocket.cd * area * v * abs(v)

        if on_pad and thrust <= weight:
            a = 0.0  # still sitting on the pad
        else:
            on_pad = False
            a = (thrust - drag) / mass - G

        ts.append(t); hs.append(h); vs.append(v); as_.append(a); ms.append(mass)

        v += a * dt
        h += v * dt
        if np.isnan(rail_v) and h >= rocket.rail_length:
            rail_v = v
        t += dt
        if not on_pad and v <= 0.0 and t > t_b:
            ts.append(t); hs.append(h); vs.append(v); as_.append(-G); ms.append(mass)
            break
        if h < 0.0:  # never lifted / fell back
            h = 0.0
            break

    time = np.array(ts); alt = np.array(hs); vel = np.array(vs)
    acc = np.array(as_); mas = np.array(ms)
    k_apo = int(np.argmax(alt))
    k_b = min(int(round(t_b / dt)), len(alt) - 1)
    peak_f = float(curve.thrust.max()) * thrust_scale
    return FlightResult(
        time=time, altitude=alt, velocity=vel, acceleration=acc, mass=mas,
        apogee=float(alt[k_apo]), t_apogee=float(time[k_apo]),
        max_velocity=float(vel.max()), max_accel_g=float(np.abs(acc).max() / G),
        burnout_time=t_b, burnout_altitude=float(alt[k_b]),
        rail_exit_velocity=rail_v,
        thrust_to_weight=peak_f / ((rocket.m_dry + curve.m_total) * G),
    )
