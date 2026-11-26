# solidprop-sizer

Propulsion pre-sizing toolkit for solid rocket motors: quasi-1D chamber/nozzle model,
ML surrogate/calibration layer and a Streamlit dashboard with automatic report export.

> Status: work in progress (Nov 2026 – Present). Phase 1 = MVP (core, ML, dashboard).

## Layout
- `src/solidprop/nozzle.py` – isentropic nozzle: Isp, c*, CF, thrust, pressure
- `src/solidprop/dispersion.py` – parameter dispersion analysis (next)
- `src/solidprop/surrogate.py` – scikit-learn surrogate / calibration (next)
- `src/solidprop/report.py` – Markdown/PDF report generation (next)
- `app/streamlit_app.py` – interactive dashboard (next)
- `docs/` – requirements tree, trade-off matrix, VCRM
- `tests/` – unit tests

## Run tests
    pip install -e . pytest && pytest
