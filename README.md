# solidprop-sizer

Pre-sizing and data-quality toolkit for small solid rocket motors, with an interactive
Streamlit dashboard. It reads measured thrust curves, checks them, predicts flight
performance and propagates the uncertainty to the apogee. No coding is needed to use it.

> Status: work in progress (Nov 2026 – present). Built around the Klima D9 motor used by
> the UCAair rocketry team.

![Klima D9 thrust curve and indicators](demo_klima_d9.png)

## What it does

| Dashboard tab | Purpose |
|---|---|
| **Motor** | Total impulse, burn time, average/peak thrust and delivered Isp from a RASP `.eng` thrust curve |
| **Curve comparison** | Overlay several curves of the same motor, quantify the spread between them and flag inconsistent files |
| **Motor comparison** | Fly the same rocket with different motors and rank them (apogee, max speed, acceleration, rail exit speed) |
| **Flight** | 1-DOF vertical ascent: apogee, max velocity, max acceleration, thrust-to-weight, rail exit speed |
| **Dispersion** | Monte Carlo on impulse, mass and Cd; uses the impulse spread measured between real curves; shows which input drives the apogee scatter |
| **Nozzle design** | Ideal isentropic nozzle sizing (Isp, thrust, mass flow, exit Mach) |
| **Report** | Automatic Markdown technical summary |

![Isp versus expansion ratio](demo_isp_vs_expansion.png)

## A data-quality finding

A community thrust-curve file for the Klima D9 lists 9 g of propellant in its header, while
the certified motor carries 16 g. Using the header value gives a delivered Isp of about
233 s, which is not physical for this motor class; with 16 g it is about 131 s. The tool
detects this mismatch, flags the file and lets the user override the propellant mass.

## Honest limitations

- The flight model is 1-DOF vertical: no wind, no stability analysis, no recovery, constant Cd.
  Use it to rank motors and size margins, not to predict the absolute altitude of a real flight.
- Only two independent D9 curves are used so far (manufacturer 2014 and a 2026 community
  measurement). With fewer than 3 curves the tool reports a range, not a standard deviation,
  and the impulse sigma derived from it is a rough estimate.
- Duplicates of the same test in different formats (RASP/RockSim) are not independent data.
- The flight model has not yet been compared with OpenRocket. That comparison is planned.
- Motor indicators reproduce the published manufacturer values (impulse, burn time, average
  thrust, Isp; within about 1 %). The curve and the published values come from the same source,
  so this checks the calculation, not the motor.
- The 3.0 % impulse spread between the two D9 curves also includes differences in sampling and in
  how each file ends (the 2026 curve ends at 2 N, not 0 N), so it is not a pure motor-to-motor scatter.

## Run it

    python -m venv .venv
    .venv\Scripts\activate        # Windows
    pip install -r requirements.txt
    pip install -e .
    streamlit run app/streamlit_app.py

Run the tests (needs `pip install pytest`):

    pytest

## Layout

- `src/solidprop/motor_data.py` – RASP `.eng` loader and motor indicators
- `src/solidprop/compare.py` – curve comparison, propellant-mass guard, spread statistics, motor ranking
- `src/solidprop/flight.py` – 1-DOF ascent model (ISA atmosphere, quadratic drag)
- `src/solidprop/dispersion.py` – Monte Carlo dispersion
- `src/solidprop/nozzle.py` – isentropic nozzle model
- `src/solidprop/report.py` – Markdown report
- `app/streamlit_app.py` – dashboard
- `data/` – real thrust curves (Klima D9: manufacturer 2014, community 2026)
- `tests/` – unit tests
- `docs/` – requirements tree, trade-off matrix, VCRM (in progress)

## Roadmap

- Comparison against OpenRocket for the same rocket and motor
- Stability, wind and recovery trajectory (phase 2)
- Surrogate model for fast design-space exploration
- Measured thrust from a 3D-printed load-cell test bench

## Development note

Developed with AI assistance (Claude) as a learning project; the engineering choices,
validation against published data and the data-quality checks were reviewed by the author.
