"""Automatic technical summary report (Markdown) for a motor + rocket analysis."""
from __future__ import annotations

from datetime import date

from solidprop.flight import FlightResult, RocketSpec
from solidprop.motor_data import MotorIndicators


def build_report(
    motor_name: str,
    indicators: MotorIndicators,
    rocket: RocketSpec,
    flight: FlightResult,
    dispersion: dict | None = None,
    openrocket_apogee: float | None = None,
) -> str:
    """Return a short technical report in Markdown."""
    lines = [
        f"# Technical summary - motor {motor_name}",
        f"*Generated {date.today().isoformat()} with solidprop-sizer*",
        "",
        "## 1. Motor indicators (from thrust curve)",
        f"- Total impulse: {indicators.total_impulse:.2f} N s",
        f"- Burn time: {indicators.burn_time:.2f} s",
        f"- Average thrust: {indicators.avg_thrust:.2f} N",
        f"- Peak thrust: {indicators.peak_thrust:.2f} N (at {indicators.time_to_peak:.2f} s)",
        f"- Delivered specific impulse: {indicators.isp_delivered:.1f} s",
        "",
        "## 2. Rocket (inputs)",
        f"- Dry mass (without motor): {rocket.m_dry * 1000:.0f} g",
        f"- Body diameter: {rocket.diameter * 1000:.1f} mm",
        f"- Drag coefficient: {rocket.cd:.2f}",
        f"- Launch rail length: {rocket.rail_length:.1f} m",
        "",
        "## 3. Flight prediction (1-DOF vertical model)",
        f"- Apogee: {flight.apogee:.0f} m at t = {flight.t_apogee:.1f} s",
        f"- Maximum velocity: {flight.max_velocity:.0f} m/s",
        f"- Maximum acceleration: {flight.max_accel_g:.1f} g",
        f"- Peak thrust-to-weight ratio at ignition: {flight.thrust_to_weight:.1f}",
        f"- Burnout: t = {flight.burnout_time:.2f} s, altitude {flight.burnout_altitude:.0f} m",
        f"- Rail exit velocity: {flight.rail_exit_velocity:.1f} m/s",
    ]
    if openrocket_apogee:
        diff = (flight.apogee - openrocket_apogee) / openrocket_apogee * 100
        lines += [
            "",
            "## 4. Comparison with OpenRocket",
            f"- OpenRocket apogee: {openrocket_apogee:.0f} m",
            f"- This model: {flight.apogee:.0f} m ({diff:+.1f} %)",
        ]
    if dispersion:
        lines += [
            "",
            "## 5. Dispersion (Monte Carlo)",
            f"- Apogee mean: {dispersion['mean']:.0f} m, std: {dispersion['std']:.0f} m",
            f"- 90 % interval: {dispersion['p5']:.0f} - {dispersion['p95']:.0f} m",
        ]
    lines += [
        "",
        "## Limitations",
        "- Vertical flight, no wind, constant C_d, no stability analysis, recovery not modelled.",
        "- Not a substitute for a full simulation or for flight-safety review.",
    ]
    return "\n".join(lines) + "\n"
