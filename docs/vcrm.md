# Verification Cross-Reference Matrix (VCRM)

Methods: **T** test (automated), **A** analysis, **I** inspection, **D** demonstration.
Status: Verified, Partial, Planned. Status reflects what exists today, not what is intended.

| Req | Requirement (short) | Method | Evidence | Status |
|---|---|---|---|---|
| R-01 | Read RASP .eng | T | `tests/test_motor_data.py::test_header_is_parsed` | Verified |
| R-02 | Motor indicators match published values | T, A | `test_total_impulse_close_to_certified_20_ns`, `test_burn_time_and_peak`, `test_delivered_isp_close_to_published_127_s` | Verified for the Klima D9 only |
| R-03 | Flag inconsistent header mass | T | `tests/test_compare.py::test_wrong_header_mass_gives_absurd_isp_without_override`, `test_override_fixes_isp_and_flags_the_mismatch`, `test_consistent_header_is_not_flagged` | Verified |
| R-04 | Spread between curves, std only if n >= 3 | T | `test_spread_with_two_curves_reports_range_but_no_std`, `test_spread_with_three_or_more_reports_std` | Verified; only 2 real curves exist |
| R-05 | 1-DOF ascent prediction | T | `tests/test_flight.py::test_drag_free_apogee_matches_ballistic_formula`, `test_heavier_rocket_flies_lower`, `test_more_drag_flies_lower`, `test_rocket_too_heavy_never_lifts_off`, `test_apogee_is_converged_in_time_step` (apogee changes < 1 % when the time step is divided by 5) | Verified against theory, not against a real flight |
| R-06 | Reproducible Monte Carlo | T | `test_monte_carlo_is_reproducible_and_has_spread`, `test_sensitivity_signs_and_shares`, `test_sensitivity_zero_dispersion_input_has_zero_share` | Verified |
| R-07 | Reject motors that do not fit | T, D | `tests/test_compare.py::test_fit_rejects_wider_or_longer_motor`, `test_motor_comparison_does_not_fly_motors_that_do_not_fit`; demonstrated in the dashboard with an Estes D12 (24 mm) in an 18 mm mount | Verified |
| R-08 | Rank motors for the same rocket | T, D | `test_stronger_motor_gives_higher_apogee`; dashboard demonstration with D9, C6, B6 | Verified |
| R-09 | Interactive dashboard | D, I | Deployed Streamlit app; all tabs exercised by the author | Partial: not tested by other users |
| R-10 | Automatic technical summary | T | `test_report_contains_key_sections` | Verified |
| R-11 | Agreement with OpenRocket | A | Comparison for the same rocket and motor | Planned (reference file pending) |
| R-12 | Wind, stability, recovery | A, T | Phase 2 | Planned |

Nozzle sizing model (not tied to a stakeholder need above, supports the propulsion
background of the tool): `tests/test_nozzle.py` checks the area-Mach relation, a textbook
Mach number, the thrust equation, Isp consistency and rejection of invalid inputs.
