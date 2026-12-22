"""Flask routes for the common-emitter DC bias calculator."""

from flask import Flask, render_template, request

from bjt.bias import Region, compare, solve, solve_bias
from bjt.format import fmt_i, fmt_num, fmt_r, fmt_v
from bjt.steps import steps_for
from bjt.validate import parse_form

from fet.bias import solve_fet
from fet.graph import build_graph_data
from fet.steps import steps_for_fet
from fet.validate import parse_form_fet

DEFAULTS = {
    "vcc": "12", "r1": "47", "r2": "10", "rc": "4.7",
    "re": "1", "beta": "100", "vbe": "0.7", "mode": "divider",
}

FIELDS = [
    ("vcc", "VCC", "V", "Supply Voltage"),
    ("r1", "R1", "kΩ", "Upper Divider"),
    ("r2", "R2", "kΩ", "Lower Divider"),
    ("rc", "RC", "kΩ", "Collector Resistor"),
    ("re", "RE", "kΩ", "Emitter Resistor"),
    ("beta", "Beta", "–", "Current Gain"),
    ("vbe", "VBE", "V", "Base-Emitter Voltage"),
]

QUANTITIES = [
    ("ib", "IB", "i"),
    ("ic", "IC", "i"),
    ("ie", "IE", "i"),
    ("vbe", "VBE", "v"),
    ("vce", "VCE", "v"),
    ("vb", "VB", "v"),
    ("vc", "VC", "v"),
    ("ve", "VE", "v"),
]

COMPARE_KEYS = [
    ("ic", "IC", "i"),
    ("ie", "IE", "i"),
    ("vce", "VCE", "v"),
    ("vb", "VB", "v"),
]


def _dashboard(values, errors=None, params=None) -> str:
    """Render the single-page dashboard, solving only when params are valid."""
    result = steps = comparison = None
    if params is not None:
        result = solve_bias(params)
        steps = steps_for(params, result)
        comparison = (
            compare(params)
            if result.region is Region.ACTIVE and params.mode == "divider"
            else None
        )

    return render_template(
        "index.html",
        values=values,
        errors=errors or {},
        fields=FIELDS,
        result=result,
        params=params,
        steps=steps,
        comparison=comparison,
        quantities=QUANTITIES,
        compare_keys=COMPARE_KEYS,
        mode=params.mode if params else "divider",
    )


FET_DEFAULTS = {
    "device": "jfet_n",
    "method": "self",
    "vdd": "15",
    "rd": "2",
    "rs": "1",
    "r1": "400",
    "r2": "100",
    "vg_bias": "-2",
    "idss": "8",
    "vp": "-4",
    "vt": "2",
    "k": "1",
    "rg": "1000",
}

FET_CASES = [
    ("EE01", "jfet_n", "fixed", "JFET Fixed Bias"),
    ("EE02", "jfet_n", "self", "JFET Self-Bias"),
    ("EE03", "jfet_n", "divider", "JFET Voltage Divider"),
    ("EE04", "dmos_n", "fixed", "d-MOSFET Fixed Bias"),
    ("EE05", "dmos_n", "self", "d-MOSFET Self-Bias"),
    ("EE06", "dmos_n", "divider", "d-MOSFET Voltage Divider"),
    ("EE07", "emos_n", "fixed", "e-MOSFET Fixed Bias"),
    ("EE08", "emos_n", "divider", "e-MOSFET Voltage Divider"),
    ("EE09", "emos_n", "feedback", "e-MOSFET Drain Feedback"),
]


def _fet_dashboard(values, errors=None, params=None) -> str:
    """Render the FET lab page, solving only when params are valid."""
    result = steps = graph_data = None
    if params is not None:
        result = solve_fet(params)
        steps = steps_for_fet(params, result)
        graph_data = build_graph_data(result, params)

    selected_device = (values.get("device") if values else None) or "jfet_n"
    selected_method = (values.get("method") if values else None) or "self"

    return render_template(
        "fet_lab.html",
        values=values,
        errors=errors or {},
        result=result,
        params=params,
        steps=steps,
        graph_data=graph_data,
        fet_cases=FET_CASES,
        selected_device=selected_device,
        selected_method=selected_method,
    )


def create_app() -> Flask:
    app = Flask(__name__)
    app.add_template_filter(fmt_v, "v")
    app.add_template_filter(fmt_i, "i")
    app.add_template_filter(fmt_r, "r")
    app.add_template_filter(fmt_num, "num")

    @app.get("/")
    def index():
        params, _ = parse_form(DEFAULTS, mode=DEFAULTS.get("mode", "divider"))
        return _dashboard(DEFAULTS, params=params)

    @app.post("/calculate")
    def calculate():
        mode = request.form.get("mode", "divider")
        params, errors = parse_form(request.form, mode=mode)
        if params is None:
            return _dashboard(request.form, errors=errors), 400
        return _dashboard(request.form, params=params)

    @app.get("/fet-lab")
    def fet_lab():
        params, _ = parse_form_fet(FET_DEFAULTS)
        return _fet_dashboard(FET_DEFAULTS, params=params)

    @app.post("/fet-lab/calculate")
    def fet_lab_calculate():
        params, errors = parse_form_fet(request.form)
        if params is None:
            return _fet_dashboard(request.form, errors=errors), 400
        return _fet_dashboard(request.form, params=params)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(port=5000)
