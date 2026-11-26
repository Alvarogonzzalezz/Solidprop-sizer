# Trade-off matrices

Scores are 1 (poor) to 5 (good), assigned by the author for this project's constraints
(one person, about one week, must be usable without installing anything). The weights
and scores are judgements, not measurements; change them and the ranking may change.

## 1. Flight model fidelity

| Criterion | Weight | 1-DOF vertical | 3-DOF with wind | 6-DOF (OpenRocket-like) |
|---|---|---|---|---|
| Explainable and testable by hand | 0.30 | 5 | 4 | 2 |
| Development effort | 0.25 | 5 | 3 | 1 |
| Usefulness for ranking motors | 0.20 | 4 | 4 | 5 |
| Realism of absolute altitude | 0.15 | 2 | 3 | 5 |
| Risk of hidden errors | 0.10 | 5 | 3 | 2 |
| **Weighted score** | | **4.35** | **3.50** | **2.80** |

Decision: 1-DOF for phase 1, because the first goal is ranking motors and propagating
motor uncertainty. The drag-free case is checked against the ballistic formula. Wind and
stability (3-DOF) are planned for phase 2 and the model will be compared with OpenRocket.

## 2. Dashboard framework

| Criterion | Weight | Streamlit | Dash | Jupyter + widgets |
|---|---|---|---|---|
| Speed to a working app | 0.35 | 5 | 3 | 4 |
| Free public hosting | 0.25 | 5 | 3 | 2 |
| No code needed by the end user | 0.25 | 5 | 5 | 2 |
| Control over layout | 0.15 | 3 | 5 | 3 |
| **Weighted score** | | **4.70** | **3.80** | **2.85** |

Decision: Streamlit, deployed on Streamlit Community Cloud.

## 3. Handling a thrust file with an inconsistent propellant mass

| Option | Effect | Chosen |
|---|---|---|
| Trust the file header | Isp of about 233 s (not physical) | No |
| Silently replace the mass | Hides a data problem | No |
| Override with the certified mass and flag the file | Correct Isp, problem visible | Yes |
