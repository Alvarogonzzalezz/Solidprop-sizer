# Requirements tree

Scope: `solidprop-sizer`, a pre-sizing and data-quality tool for small solid rocket motors.
Needs come from the work described in the target roles (solid motor data analysis,
dispersion, indicators and dashboards) and from the UCAair use case (Klima D9 motor,
BT-60 airframe). Requirement IDs are used in `vcrm.md`.

## Stakeholder needs

| ID | Need |
|---|---|
| N-1 | Trust the motor data that goes into a flight prediction |
| N-2 | Know how much a prediction can vary |
| N-3 | Choose between motors for a given rocket |
| N-4 | Use the tool without writing code |

## Requirements

```
N-1 Trust the motor data
 ├─ R-01 Read thrust curves in RASP (.eng) format
 ├─ R-02 Compute total impulse, burn time, average and peak thrust, delivered Isp
 │        and agree with published manufacturer values
 ├─ R-03 Detect and flag a header propellant mass inconsistent with the certified one
 └─ R-04 Quantify the spread between independent curves of the same motor
          (range always; standard deviation only with n >= 3)

N-2 Know the variability
 ├─ R-05 Predict vertical ascent (apogee, max velocity, max acceleration, rail exit speed)
 └─ R-06 Propagate impulse, mass and drag uncertainty with a reproducible Monte Carlo

N-3 Choose between motors
 ├─ R-07 Reject motors that do not fit the motor mount (diameter, length)
 └─ R-08 Rank the motors that fit by flight performance for the same rocket

N-4 No coding needed
 ├─ R-09 Provide an interactive web dashboard with the above functions
 └─ R-10 Export an automatic technical summary

Quality / confidence
 └─ R-11 Agree with OpenRocket for the same rocket and motor (target: apogee within 10 %,
          to be confirmed once the reference file is available)

Out of scope for phase 1 (planned)
 └─ R-12 Wind, stability and recovery trajectory
```

## Assumptions and limits

- Flight model is 1-DOF vertical: no wind, no stability, constant Cd, recovery not modelled.
- Two independent D9 curves are available; with n < 3 no standard deviation is reported.
- Duplicates of one test in different formats are not independent data.
