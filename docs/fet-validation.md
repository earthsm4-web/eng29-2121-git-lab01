# FET DC Bias Validation (Lab 06 / ER-01–ER-06, EE01–EE09)

## Scope
- Branch: `feat/fet-lab5` (from `origin/main`)
- Architecture reference: `eng29-2121-git-lab01` (same stack: Python/Flask/Jinja/vanilla JS/pytest)
- New isolated package: `fet/` + additive route/templates/static + `tests/test_fet_*.py`
- BJT code/routes/templates/tests were **not modified** (`bjt/*` unchanged).

## Implementation mapping

### ER coverage
- **ER-01 (input-driven Q-point):** `GET/POST /fet-lab` accepts circuit parameters and computes Q-point via `fet.validate.parse_form_fet` + `fet.bias.solve_fet`. UI echoes inputs and shows computed results.
- **ER-02 (model/region validity):** `fet.region` + `fet.bias` classify and report `MODEL_VALID / MODEL_WARNING / MODEL_INVALID` and region (`cutoff/ohmic/saturation/invalid`) with reason/assumptions. No false MODEL_VALID when saturation assumption fails (ohmic -> MODEL_WARNING).
- **ER-03 (units/reference consistency):** Form units converted at validation (kΩ→Ω, mA→A, mA/V²→A/V²). Results displayed as V / mA with explicit labels. N-channel JFET fixed bias rejects positive `VG` (forward-bias guard); VP sign validated.
- **ER-04 (real graph A):** `fet.graph.build_graph_data()` computes transfer curve from Shockley/square-law and bias line from circuit equation using real params/result; Q-point from computed VGSQ/IDQ. No mock/static graph data.
- **ER-05 (real graph B):** DC load line computed from `VDD/(RD+RS)` endpoints; Q-point from computed VDSQ/IDQ. Cutoff/invalid => `q_point=null`.
- **ER-06 (usable Web UI + engineering explanation):** `/fet-lab` form supports EE01–EE09 parameter entry, displays status/region/node voltages/Q-point, renders graph A/B (SVG from computed JSON), and shows step-by-step explanation (`fet/steps.py`).

### EE coverage (solver + tests)
- **EE01** JFET N fixed bias: `solve_jfet_fixed` / `test_ee01_jfet_fixed_bias`
- **EE02** JFET N self-bias (reference): `VGSQ=-2.0000 V, IDQ=2.0000 mA, VDSQ=9.0000 V` (`test_ee02_jfet_self_bias_reference`)
- **EE03** JFET N voltage divider: `solve_jfet_divider` / `test_ee03_jfet_voltage_divider`
- **EE04** d-MOS N fixed bias (positive VGS allowed): `test_ee04_dmos_fixed_bias_positive_vgs`
- **EE05** d-MOS N self-bias: `test_ee05_dmos_self_bias`
- **EE06** d-MOS N voltage divider: `test_ee06_dmos_voltage_divider_positive_vgs`
- **EE07** e-MOS N fixed/gate bias (square-law): `test_ee07_emos_fixed_bias` + cutoff case
- **EE08** e-MOS N voltage divider: `test_ee08_emos_voltage_divider`
- **EE09** e-MOS N drain-feedback: `test_ee09_emos_drain_feedback` + VDD<VT cutoff case

## Automated tests

### Targeted FET regression (Step 5/6)
Command:
```powershell
.\.venv\Scripts\python -m pytest tests/test_fet_validate.py tests/test_fet_region.py tests/test_fet_bias_jfet.py tests/test_fet_bias_extended.py tests/test_fet_graph.py tests/test_fet_routes.py -q -p no:cacheprovider
```
Result: **61 passed in 0.24s**

### Full pytest (repo)
Command:
```powershell
.\.venv\Scripts\python -m pytest -q -p no:cacheprovider
```
Result: **5 failed, 110 passed in 0.34s**

Failing tests (pre-existing on `origin/main` baseline, unchanged by this work; all in `tests/test_routes.py` BJT UI expectations):
- `test_active_page_shows_schematic_and_walkthrough`
- `test_schematic_follows_the_computed_point`
- `test_schematic_reports_the_saturation_qpoint`
- `test_schematic_reports_the_cutoff_qpoint`
- `test_index_renders_the_dashboard_with_defaults`

Baseline confirmation (before FET work, on `origin/main`): **5 failed, 49 passed** (same 5 failures). No new failures introduced; BJT/FET test count increased by 61 passing FET tests.

## Captures (evidence)
Generated via Flask test client into `docs/captures/`:
- `fet_lab_get.html` (GET `/fet-lab`, 200)
- `fet_ee02_self_bias.html` (EE02 reference, 200)
- `fet_ee03_divider.html` (EE03 divider, 200)
- `fet_ee09_feedback.html` (EE09 drain feedback, 200)
- `fet_invalid_missing_rs.html` (invalid input, 400, echoes/errors)
- `fet_cutoff_fixed.html` (cutoff case, 200)
- `manifest.json` (status/index)

## Notes / limitations
- N-channel focus per Lab 06 scope; no BJT behavior changes.
- Graphs are rendered client-side as SVG from server-computed `graph_data` JSON (real solver output).
- `docs/captures/` and new FET files are currently untracked (not committed in this step).
