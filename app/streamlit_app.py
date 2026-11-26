"""Interactive dashboard: motor analysis, flight prediction, dispersion, nozzle sizing.

Run with:  streamlit run app/streamlit_app.py
"""
import tempfile
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from solidprop.compare import (check_fit, compare_motors, impulse_sigma_from_range, override_propellant_mass,
                               spread_stats, summarize, to_dataframe)
from solidprop.dispersion import DispersionSpec, run_monte_carlo, sensitivity
from solidprop.flight import RocketSpec, simulate_ascent
from solidprop.motor_data import compute_indicators, load_eng
from solidprop.nozzle import NozzleInputs, evaluate
from solidprop.report import build_report

DEFAULT_MOTOR = Path(__file__).resolve().parents[1] / "tests" / "data" / "klima_d9_sample.eng"

st.set_page_config(page_title="solidprop-sizer", layout="wide")
st.title("Solid rocket motor pre-sizing dashboard")
st.caption("Motor indicators - flight prediction - dispersion - nozzle sizing - report")

# ---------------------------------------------------------------- sidebar --
with st.sidebar:
    st.header("1. Motor")
    source = st.radio("Thrust curve", ["Klima D9 (built-in)", "Upload .eng file"])
    upload = None
    if source == "Upload .eng file":
        upload = st.file_uploader("RASP .eng file (ThrustCurve.org / OpenRocket)", type=["eng"])

    m_prop_g = st.number_input("Propellant mass override [g] (0 = use file header)",
                               min_value=0.0, max_value=500.0, value=0.0, step=0.5)

    st.header("2. Rocket")
    m_dry_g = st.number_input("Mass without motor [g]", min_value=10.0, max_value=5000.0, value=100.0, step=5.0)
    diam_mm = st.number_input("Body diameter [mm]", min_value=10.0, max_value=300.0, value=41.6, step=0.5)
    mount_d = st.number_input("Motor mount inner diameter [mm]", min_value=5.0, max_value=150.0, value=18.0, step=0.5)
    mount_l = st.number_input("Motor mount max length [mm]", min_value=20.0, max_value=1000.0, value=100.0, step=5.0)
    cd = st.slider("Drag coefficient Cd", min_value=0.2, max_value=1.2, value=0.5, step=0.05)
    rail_m = st.number_input("Launch rail length [m]", min_value=0.3, max_value=5.0, value=1.0, step=0.1)
    or_apogee = st.number_input("OpenRocket apogee [m] (0 = skip)", min_value=0.0, max_value=20000.0, value=0.0, step=10.0)

    st.header("3. Dispersion (1 sigma)")
    s_imp = st.slider("Motor impulse [%]", min_value=0.0, max_value=10.0, value=3.0, step=0.5)
    s_mass = st.slider("Rocket mass [%]", min_value=0.0, max_value=10.0, value=3.0, step=0.5)
    s_cd = st.slider("Drag coefficient [%]", min_value=0.0, max_value=40.0, value=15.0, step=1.0)
    n_runs = st.slider("Monte Carlo runs", min_value=50, max_value=1000, value=200, step=50)

# ------------------------------------------------------------ load motor --
try:
    if upload is not None:
        with tempfile.NamedTemporaryFile(suffix=".eng", delete=False) as tmp:
            tmp.write(upload.getvalue())
        curve = load_eng(tmp.name)
    else:
        curve = load_eng(DEFAULT_MOTOR)
except Exception as exc:  # noqa: BLE001 - show any parsing problem to the user
    st.error(f"Could not read the motor file: {exc}")
    st.stop()

if m_prop_g > 0:
    try:
        curve = override_propellant_mass(curve, m_prop_g / 1000.0)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

indicators = compute_indicators(curve)
rocket = RocketSpec(m_dry=m_dry_g / 1000.0, diameter=diam_mm / 1000.0, cd=cd, rail_length=rail_m)
flight = simulate_ascent(curve, rocket)
spec = DispersionSpec(impulse=s_imp / 100.0, mass=s_mass / 100.0, cd=s_cd / 100.0)
mc = run_monte_carlo(curve, rocket, spec, n=n_runs)
mc_summary = mc.summary(mc.apogee)

fit_status = check_fit(curve, mount_d, mount_l)
if fit_status.startswith("Too"):
    st.error(f"{curve.name} ({curve.diameter_mm:.0f} x {curve.length_mm:.0f} mm) does not fit the motor mount "
             f"({mount_d:.1f} x {mount_l:.0f} mm): {fit_status.lower()}. Results below are not valid for this rocket.")
elif fit_status == "Needs adapter":
    st.warning("The motor is clearly narrower than the mount: an adapter is needed (its mass is not included).")

measured_sigma = None  # set in the "Curve comparison" tab when >= 2 curves are loaded

tab_motor, tab_compare, tab_motors, tab_flight, tab_disp, tab_nozzle, tab_report = st.tabs(
    ["Motor", "Curve comparison", "Motor comparison", "Flight", "Dispersion", "Nozzle design", "Report"]
)

# ------------------------------------------------------------------ motor --
with tab_motor:
    st.subheader(f"Motor {curve.name}")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total impulse", f"{indicators.total_impulse:.1f} N s")
    c2.metric("Burn time", f"{indicators.burn_time:.2f} s")
    c3.metric("Average thrust", f"{indicators.avg_thrust:.1f} N")
    c4.metric("Peak thrust", f"{indicators.peak_thrust:.1f} N")
    c5.metric("Delivered Isp", f"{indicators.isp_delivered:.0f} s")

    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.plot(curve.time, curve.thrust, marker="o", markersize=3)
    ax.axhline(indicators.avg_thrust, linestyle="--", label="Average thrust")
    ax.set_xlabel("Time [s]")
    ax.set_ylabel("Thrust [N]")
    ax.grid(True, alpha=0.3)
    ax.legend()
    st.pyplot(fig)
    st.caption("Total impulse is the area under the curve; Isp = impulse / (propellant mass x g0).")

# ----------------------------------------------------------------- flight --
with tab_flight:
    st.subheader("Predicted vertical flight")
    if flight.apogee <= 0.0:
        st.error("The rocket never lifts off: thrust is below its weight. Reduce the mass or use a bigger motor.")
    else:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Apogee", f"{flight.apogee:.0f} m")
        c2.metric("Max velocity", f"{flight.max_velocity:.0f} m/s")
        c3.metric("Max acceleration", f"{flight.max_accel_g:.1f} g")
        c4.metric("Thrust/weight (peak)", f"{flight.thrust_to_weight:.1f}")
        rail_v = flight.rail_exit_velocity
        c5.metric("Rail exit speed", "n/a" if np.isnan(rail_v) else f"{rail_v:.1f} m/s")

        if or_apogee > 0:
            diff = (flight.apogee - or_apogee) / or_apogee * 100
            st.info(f"OpenRocket apogee: {or_apogee:.0f} m. This model: {flight.apogee:.0f} m ({diff:+.1f} %).")

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
        ax1.plot(flight.time, flight.altitude)
        ax1.axvline(flight.burnout_time, linestyle="--", label="Burnout")
        ax1.set_xlabel("Time [s]")
        ax1.set_ylabel("Altitude [m]")
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        ax2.plot(flight.time, flight.velocity)
        ax2.axvline(flight.burnout_time, linestyle="--")
        ax2.set_xlabel("Time [s]")
        ax2.set_ylabel("Velocity [m/s]")
        ax2.grid(True, alpha=0.3)
        fig.tight_layout()
        st.pyplot(fig)
        st.caption(
            "1-DOF vertical model: no wind, constant Cd, no stability analysis. "
            "Check your competition rules for minimum thrust-to-weight and rail-exit speed."
        )

# ------------------------------------------------------------- dispersion --
with tab_disp:
    st.subheader(f"Monte Carlo dispersion ({n_runs} flights)")
    c1, c2, c3 = st.columns(3)
    c1.metric("Mean apogee", f"{mc_summary['mean']:.0f} m")
    c2.metric("Std deviation", f"{mc_summary['std']:.0f} m")
    c3.metric("90 % interval", f"{mc_summary['p5']:.0f} - {mc_summary['p95']:.0f} m")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
    ax1.hist(mc.apogee, bins=25)
    ax1.axvline(mc_summary["p5"], linestyle="--")
    ax1.axvline(mc_summary["p95"], linestyle="--")
    ax1.set_xlabel("Apogee [m]")
    ax1.set_ylabel("Number of flights")
    ax2.scatter((mc.inputs["impulse"] - 1) * 100, mc.apogee, s=8)
    ax2.set_xlabel("Impulse deviation [%]")
    ax2.set_ylabel("Apogee [m]")
    ax2.grid(True, alpha=0.3)
    fig.tight_layout()
    st.pyplot(fig)
    st.caption("Each dot is one simulated flight with randomly perturbed impulse, mass and Cd.")

# ----------------------------------------------------------------- nozzle --
with tab_nozzle:
    st.subheader("Ideal nozzle sizing (isentropic model)")
    st.caption("Theoretical tool. Default values describe a large composite-propellant motor, NOT the Klima D9 (a 20 N s hobby motor), so results are not comparable with the Motor tab.")
    a, b = st.columns(2)
    with a:
        p_bar = st.slider("Chamber pressure [bar]", min_value=5.0, max_value=150.0, value=70.0, step=1.0)
        t_c = st.slider("Chamber temperature [K]", min_value=1500.0, max_value=3800.0, value=3300.0, step=50.0)
        gamma = st.slider("Gamma [-]", min_value=1.10, max_value=1.40, value=1.20, step=0.01)
        mol_w = st.slider("Gas molar mass [g/mol]", min_value=10.0, max_value=40.0, value=22.0, step=0.5)
    with b:
        d_t_mm = st.slider("Throat diameter [mm]", min_value=2.0, max_value=100.0, value=35.0, step=0.5)
        eps = st.slider("Expansion ratio Ae/At [-]", min_value=1.5, max_value=60.0, value=10.0, step=0.5)
        vacuum = st.checkbox("Vacuum (ambient pressure = 0)", value=False)

    base = NozzleInputs(
        p_c=p_bar * 1e5, t_c=t_c, gamma=gamma, r_gas=8314.46 / mol_w,
        a_t=np.pi * (d_t_mm / 1000.0) ** 2 / 4.0, eps=eps, p_a=0.0 if vacuum else 101_325.0,
    )
    perf = evaluate(base)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Thrust", f"{perf.thrust:.0f} N")
    c2.metric("Isp", f"{perf.isp:.0f} s")
    c3.metric("Mass flow", f"{perf.mdot:.2f} kg/s")
    c4.metric("Exit Mach", f"{perf.mach_e:.2f}")

    eps_axis = np.linspace(2, 60, 80)
    isp_axis = [evaluate(replace(base, eps=float(e))).isp for e in eps_axis]
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.plot(eps_axis, isp_axis)
    ax.axvline(eps, linestyle="--", label="Your design")
    ax.set_xlabel("Expansion ratio Ae/At [-]")
    ax.set_ylabel("Isp [s]")
    ax.grid(True, alpha=0.3)
    ax.legend()
    st.pyplot(fig)

# ----------------------------------------------------------------- report --
with tab_report:
    st.subheader("Automatic technical summary")
    report_md = build_report(
        curve.name, indicators, rocket, flight, mc_summary,
        openrocket_apogee=or_apogee if or_apogee > 0 else None,
    )
    st.markdown(report_md)
    st.download_button("Download report (.md)", data=report_md,
                       file_name=f"report_{curve.name}.md", mime="text/markdown")

# ---------------------------------------------------------------- compare --
with tab_compare:
    st.subheader("Compare thrust curves of the same motor")
    st.caption(
        "Upload two or more .eng files of the same motor (different sources or test dates). "
        "Make sure they are independent measurements: the same test published in two "
        "formats is a duplicate, not two data points."
    )
    files = st.file_uploader("RASP .eng files", type=["eng"], accept_multiple_files=True,
                             key="compare_files")
    use_builtin = st.checkbox("Include the built-in Klima D9 sample", value=False)
    cert_g = st.number_input("Certified propellant mass [g] (0 = use each file's header)",
                             min_value=0.0, max_value=500.0, value=16.0, step=0.5)

    curves = {}
    if use_builtin:
        curves["Built-in sample"] = load_eng(DEFAULT_MOTOR)
    for f in files:
        try:
            with tempfile.NamedTemporaryFile(suffix=".eng", delete=False) as tmp:
                tmp.write(f.getvalue())
            curves[f.name] = load_eng(tmp.name)
        except Exception as exc:  # noqa: BLE001 - report the bad file, keep the rest
            st.warning(f"Could not read {f.name}: {exc}")

    if len(curves) < 2:
        st.info("Add at least two curves to compare.")
    else:
        try:
            sums = summarize(curves, m_prop_certified=cert_g / 1000.0 if cert_g > 0 else None)
        except ValueError as exc:
            st.error(str(exc))
            st.stop()
        st.dataframe(to_dataframe(sums), hide_index=True)
        measured_sigma = impulse_sigma_from_range(sums)

        flagged = [s.label for s in sums if s.header_mismatch]
        if flagged:
            st.warning(
                "Header propellant mass differs from the certified value in: "
                + ", ".join(flagged)
                + ". The certified mass was used for Isp; check the file before trusting it."
            )

        fig, ax = plt.subplots(figsize=(8, 3.5))
        for label, c in curves.items():
            ax.plot(c.time, c.thrust, marker="o", markersize=3, label=label)
        ax.set_xlabel("Time [s]")
        ax.set_ylabel("Thrust [N]")
        ax.grid(True, alpha=0.3)
        ax.legend()
        st.pyplot(fig)

        rows = []
        for name, key in [("Total impulse [N s]", "total_impulse"),
                          ("Average thrust [N]", "avg_thrust"),
                          ("Burn time [s]", "burn_time")]:
            s = spread_stats([getattr(x, key) for x in sums])
            rows.append({
                "Indicator": name, "n": s["n"], "Mean": round(s["mean"], 2),
                "Min": round(s["min"], 2), "Max": round(s["max"], 2),
                "Range [%]": round(s["range_pct"], 1),
                "Std": None if s["std"] is None else round(s["std"], 2),
            })
        st.markdown("**Spread between curves**")
        st.dataframe(rows, hide_index=True)
        if len(curves) < 3:
            st.caption("With fewer than 3 curves only the range is reported; "
                       "a standard deviation would not be meaningful.")

# ------------------------------------------- dispersion from measured spread --
with tab_disp:
    st.markdown("---")
    st.markdown("**Dispersion using the impulse spread measured between real curves**")
    if measured_sigma is None:
        st.info("Load at least two independent curves in the 'Curve comparison' tab to use "
                "their measured impulse spread here.")
    else:
        spec_m = DispersionSpec(impulse=measured_sigma, mass=s_mass / 100.0, cd=s_cd / 100.0)
        mc_m = run_monte_carlo(curve, rocket, spec_m, n=n_runs)
        sm = mc_m.summary(mc_m.apogee)
        c1, c2, c3 = st.columns(3)
        c1.metric("Impulse sigma (measured)", f"{measured_sigma * 100:.1f} %")
        c2.metric("Std deviation", f"{sm['std']:.0f} m", f"{sm['std'] - mc_summary['std']:+.0f} m vs slider")
        c3.metric("90 % interval", f"{sm['p5']:.0f} - {sm['p95']:.0f} m")
        st.caption(
            "Impulse sigma = half the range between the loaded curves divided by their mean. "
            "With 2 curves this is a rough estimate, not a statistical standard deviation. "
            "Mass and Cd dispersions still come from the sliders."
        )

# ------------------------------------------------------- motor comparison --
with tab_motors:
    st.subheader("Same rocket, different motors")
    st.caption("Uses the rocket defined in the sidebar (mass, diameter, Cd, rail). "
               "Each motor's own mass from its file header is used, so check the header "
               "of any flagged file.")
    mfiles = st.file_uploader("Motor .eng files (one per motor)", type=["eng"],
                              accept_multiple_files=True, key="motor_files")
    include_current = st.checkbox("Include the motor selected in the sidebar", value=True)
    min_rail = st.number_input("Minimum rail exit speed [m/s] (set from your competition rules)",
                               min_value=0.0, max_value=100.0, value=15.0, step=1.0)

    motors = {}
    if include_current:
        motors[f"{curve.name} (sidebar)"] = curve
    for f in mfiles:
        try:
            with tempfile.NamedTemporaryFile(suffix=".eng", delete=False) as tmp:
                tmp.write(f.getvalue())
            motors[f.name] = load_eng(tmp.name)
        except Exception as exc:  # noqa: BLE001
            st.warning(f"Could not read {f.name}: {exc}")

    if len(motors) < 2:
        st.info("Add at least two motors to compare.")
    else:
        table = compare_motors(motors, rocket, mount_diameter_mm=mount_d, mount_length_mm=mount_l)
        blocked = table[table["Fit"].str.startswith("Too")]["Motor"].tolist()
        if blocked:
            st.error("Do not fit the motor mount and were not flown: " + ", ".join(blocked))
        st.dataframe(table.astype(object).where(table.notna(), "-"), hide_index=True)
        flown = table[~table["Fit"].str.startswith("Too")]
        low = flown[flown["Rail exit [m/s]"].fillna(0) < min_rail]["Motor"].tolist()
        if low:
            st.warning("Rail exit speed below the minimum in: " + ", ".join(low))
        fig, ax = plt.subplots(figsize=(8, 3.5))
        ax.bar(flown["Motor"], flown["Apogee [m]"])
        ax.set_ylabel("Apogee [m]")
        ax.grid(True, axis="y", alpha=0.3)
        plt.setp(ax.get_xticklabels(), rotation=15, ha="right")
        fig.tight_layout()
        st.pyplot(fig)
        st.caption("1-DOF vertical model, no wind. Good for ranking motors, not for predicting "
                   "the absolute altitude of a real flight.")

# ------------------------------------------------------------ sensitivity --
with tab_disp:
    st.markdown("---")
    st.markdown("**What drives the apogee scatter?**")
    sens = sensitivity(mc)
    labels = {"impulse": "Motor impulse", "mass": "Rocket mass", "cd": "Drag coefficient"}
    names = [labels.get(k, k) for k in sens]
    shares = [sens[k]["variance_share"] * 100 for k in sens]
    fig, ax = plt.subplots(figsize=(8, 2.6))
    ax.barh(names, shares)
    ax.set_xlabel("Share of apogee variance [%]")
    ax.set_xlim(0, 100)
    ax.grid(True, axis="x", alpha=0.3)
    fig.tight_layout()
    st.pyplot(fig)
    st.caption("Share of variance = squared correlation between each sampled input and the apogee, "
               "normalised to 100 %. It depends on the dispersions chosen in the sidebar and is a "
               "ranking of influence, not an exact decomposition.")
