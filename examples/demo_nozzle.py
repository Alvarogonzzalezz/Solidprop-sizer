"""Demo: see what the nozzle model does, step by step."""
import matplotlib

matplotlib.use("Agg")  # no popup window; we save the figure to a file
import matplotlib.pyplot as plt
import numpy as np

from solidprop.nozzle import NozzleInputs, evaluate

# 1) One motor: inputs in, performance out ---------------------------------
motor = NozzleInputs(
    p_c=7e6,              # chamber pressure: 7 MPa (= 70 bar)
    t_c=3300.0,           # flame temperature: 3300 K
    gamma=1.2,            # how "stiff" the hot gas is (typical for solid propellant)
    r_gas=8314.46 / 22.0, # gas constant, for combustion gas of molar mass 22 g/mol
    a_t=1e-3,             # throat area: 10 cm^2
    eps=10.0,             # nozzle exit area = 10 x throat area
)
perf = evaluate(motor)

print("=== One motor ===")
print(f"Thrust:            {perf.thrust:10.0f} N")
print(f"Specific impulse:  {perf.isp:10.1f} s   (fuel efficiency)")
print(f"Mass flow:         {perf.mdot:10.2f} kg/s (propellant burned per second)")
print(f"Exhaust velocity:  {perf.v_e:10.0f} m/s")
print(f"c* (combustion quality): {perf.c_star:6.0f} m/s")
print(f"C_F (nozzle quality):    {perf.c_f:6.3f}")

# 2) What if the nozzle is bigger or smaller? ----------------------------
eps_values = np.linspace(2, 40, 60)
isp_values = [
    evaluate(NozzleInputs(motor.p_c, motor.t_c, motor.gamma, motor.r_gas,
                          motor.a_t, e)).isp
    for e in eps_values
]
best = eps_values[int(np.argmax(isp_values))]
print(f"\nBest expansion ratio at sea level: ~{best:.1f}")

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(eps_values, isp_values)
ax.axvline(best, linestyle="--")
ax.set_xlabel("Nozzle expansion ratio  Ae/At  [-]")
ax.set_ylabel("Specific impulse  Isp  [s]")
ax.set_title("Bigger nozzle = more Isp... until it stops helping")
ax.grid(True, alpha=0.3)
fig.tight_layout()
fig.savefig("demo_isp_vs_expansion.png", dpi=150)
print("Plot saved: demo_isp_vs_expansion.png")