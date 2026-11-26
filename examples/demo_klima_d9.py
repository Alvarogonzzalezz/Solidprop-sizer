"""Demo: indicators and thrust curve of the Klima D9, vs. certified values."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from solidprop.motor_data import compute_indicators, load_eng

DATA = Path(__file__).resolve().parents[1] / "tests" / "data" / "klima_d9_sample.eng"

# Published values for the Klima D9 (ThrustCurve.org)
PUBLISHED = {"total_impulse": 20.0, "avg_thrust": 9.0, "peak_thrust": 25.0, "isp": 127.0}

curve = load_eng(DATA)
ind = compute_indicators(curve)

print(f"=== Klima {curve.name} ===")
print(f"{'Indicator':<22}{'Computed':>10}{'Published':>11}{'Diff':>8}")
rows = [
    ("Total impulse [N s]", ind.total_impulse, PUBLISHED["total_impulse"]),
    ("Average thrust [N]", ind.avg_thrust, PUBLISHED["avg_thrust"]),
    ("Peak thrust [N]", ind.peak_thrust, PUBLISHED["peak_thrust"]),
    ("Delivered Isp [s]", ind.isp_delivered, PUBLISHED["isp"]),
]
for name, mine, ref in rows:
    print(f"{name:<22}{mine:>10.2f}{ref:>11.2f}{(mine - ref) / ref * 100:>7.1f}%")
print(f"Burn time [s]: {ind.burn_time:.2f}   Time to peak [s]: {ind.time_to_peak:.2f}")

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(curve.time, curve.thrust, marker="o", markersize=3)
ax.axhline(ind.avg_thrust, linestyle="--", label=f"Average = {ind.avg_thrust:.1f} N")
ax.set_xlabel("Time [s]")
ax.set_ylabel("Thrust [N]")
ax.set_title(f"Klima {curve.name} thrust curve (manufacturer data)")
ax.legend()
ax.grid(True, alpha=0.3)
fig.tight_layout()
fig.savefig("demo_klima_d9.png", dpi=150)
print("Plot saved: demo_klima_d9.png")