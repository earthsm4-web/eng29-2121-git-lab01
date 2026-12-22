# ENG29 2121 Electronics Lab Web App

Flask web app (Python/Jinja/vanilla JS) for electronics DC bias labs.

- **BJT Lab (existing):** common-emitter DC bias calculator (`/`)
- **FET DC Bias Lab 06 (EE01-EE09):** JFET / d-MOSFET / e-MOSFET bias calculator (`/fet-lab`)

## Requirements

- Python 3.12+ (tested with Python 3.13 in `.venv`)
- Dependencies: `Flask`, `pytest` (see `requirements.txt`)

## Setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python app.py
```

Then open:

- BJT lab: <http://127.0.0.1:5000/>
- FET lab (Lab 06): <http://127.0.0.1:5000/fet-lab>

Optional auto-reload:

```powershell
.\.venv\Scripts\python -m flask --app app run --debug
```

## Test

Run FET/Lab 06 tests:

```powershell
.\.venv\Scripts\python -m pytest tests/test_fet_validate.py tests/test_fet_region.py tests/test_fet_bias_jfet.py tests/test_fet_bias_extended.py tests/test_fet_graph.py tests/test_fet_routes.py tests/test_fet_reference_table.py -q -p no:cacheprovider
```

Run all tests:

```powershell
.\.venv\Scripts\python -m pytest -q -p no:cacheprovider
```

> Note (baseline on `origin/main`): 5 BJT route tests in `tests/test_routes.py` fail on the `origin/main` baseline (unrelated to FET work). FET tests pass.

## FET Lab 06 Coverage

### Supported cases (EE01-EE09)
- EE01: JFET N-channel fixed bias
- EE02: JFET N-channel self-bias
- EE03: JFET N-channel voltage divider
- EE04: d-MOSFET N-channel fixed bias
- EE05: d-MOSFET N-channel self-bias
- EE06: d-MOSFET N-channel voltage divider
- EE07: e-MOSFET N-channel fixed/gate bias
- EE08: e-MOSFET N-channel voltage divider
- EE09: e-MOSFET N-channel drain feedback

### Calculation module (separated from UI)
`fet/` contains the engineering logic (no Flask dependency):
- `fet/params.py` — parameters and enums
- `fet/validate.py` — input parsing/validation + unit conversion
- `fet/region.py` — cutoff/ohmic/saturation/model status classification
- `fet/bias.py` — DC Q-point solver (`solve_fet`)
- `fet/graph.py` — graph data builder from real solver output
- `fet/steps.py` — engineering explanation / substitution steps

### Models / formulas
- JFET / d-MOSFET (Shockley): `ID = IDSS * (1 - VGS/VP)^2`
- e-MOSFET (square-law): `ID = K * (VGS - VT)^2`
- Drain feedback (EE09): `VGS = VDD - ID*RD` (VG≈VD, VS=0)

### Units
- Input: V, kΩ, mA, mA/V²
- Internal calculation: SI (V, Ω, A, A/V²)
- Output: V, mA

### Validity / safety rules
- Physical-root selection (no invalid root accepted as answer)
- JFET N-channel: `VGS > 0` rejected/warned as invalid for this DC model
- d-MOSFET N-channel: positive `VGS` is allowed
- Cutoff / ohmic(non-saturation) / invalid cases reported with status + reason
- UI does not keep stale old result when input/result is invalid

### Graphs (computed)
- Graph A: Transfer curve (VGS-ID) + bias line + Q-point (fixed bias vertical when RS=0)
- Graph B: DC drain load line (VDS-ID) + Q-point
- Graph data comes from the same solver result (`fet.graph.build_graph_data`)

## BJT Lab (existing)

BJT routes remain available at `/` and `/calculate`.

Inputs (kΩ, V): `VCC, R1, R2, RC, RE, beta, VBE`  
Outputs: `IB, IC, IE, VBE, VCE, VB, VC, VE` and region.

See `bjt/` for the BJT calculation module.

## Project Layout

```text
app.py                  Flask routes (BJT + FET)
bjt/                    BJT calculation module (existing)
fet/                    FET calculation module (Lab 06)
templates/              Jinja templates (base/index/fet_lab + BJT partials)
static/                 CSS/JS (includes fet_lab.js)
tests/                  pytest suite (BJT + FET)
docs/fet-validation.md  FET validation summary
docs/captures/          FET UI captures (HTML evidence)
```

## Scope

DC bias analysis/visualization for lab use. No AC small-signal, transient, or circuit editor.
