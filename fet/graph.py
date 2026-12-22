"""Graph data builders for FET transfer/load-line plots.

All points are computed from real solver/result values (no mock/static data).
"""

from __future__ import annotations

from .bias import FetResult
from .params import BiasMethod, FetDevice, FetParams
from .region import Region


def _linspace(a: float, b: float, n: int) -> list[float]:
    if n < 2:
        return [a, b]
    step = (b - a) / (n - 1)
    return [a + i * step for i in range(n)]


def _shockley_id_ma(idss_a: float, vgs: float, vp: float) -> float:
    if vgs <= vp:
        return 0.0
    return (idss_a * (1.0 - vgs / vp) ** 2) * 1000.0


def _square_law_id_ma(k_a_per_v2: float, vgs: float, vt: float) -> float:
    if vgs <= vt:
        return 0.0
    return (k_a_per_v2 * (vgs - vt) ** 2) * 1000.0


def _transfer_curve(p: FetParams, n: int) -> list[dict[str, float]]:
    if p.device in (FetDevice.JFET_N, FetDevice.DMOS_N):
        assert p.vp is not None and p.idss is not None
        vgs_min = p.vp
        # d-MOS can operate with positive VGS; JFET typically up to 0.
        if p.device is FetDevice.DMOS_N:
            vgs_max = max(0.0, abs(p.vp) * 0.6, (p.vg_bias or 0.0) + 0.5)
        else:
            vgs_max = 0.0
        xs = _linspace(vgs_min, vgs_max, n)
        return [{"x": x, "y": _shockley_id_ma(p.idss, x, p.vp)} for x in xs]

    # e-MOS
    assert p.vt is not None and p.k is not None
    vgs_min = 0.0
    vgs_max = max(p.vt * 2.5, (p.vg_bias or p.vt) + 2.0, p.vt + 2.0)
    xs = _linspace(vgs_min, vgs_max, n)
    return [{"x": x, "y": _square_law_id_ma(p.k, x, p.vt)} for x in xs]


def _sloped_bias_line(vg: float, r: float, vgs_min: float, vgs_max: float) -> list[dict[str, float]]:
    # VGS = VG - ID*r  =>  ID(mA) = (VG - VGS)/r * 1000
    points = []
    for vgs in _linspace(vgs_min, vgs_max, 60):
        id_ma = ((vg - vgs) / r) * 1000.0
        if id_ma >= -1e-6:
            points.append({"x": vgs, "y": max(0.0, id_ma)})
    return points


def _bias_line(p: FetParams, y_max_ma: float) -> list[dict[str, float]]:
    # Returns points as {x: VGS, y: ID_mA}
    if p.method is BiasMethod.FIXED:
        vg = p.vg_bias if p.vg_bias is not None else 0.0
        if p.rs == 0:
            return [{"x": vg, "y": 0.0}, {"x": vg, "y": max(y_max_ma, 1.0)}]
        # VGS = VG - ID*RS (sloped when RS > 0)
        vgs_min = p.vp if p.vp is not None else 0.0
        vgs_max = max(vg, 0.0)
        return _sloped_bias_line(vg, p.rs, vgs_min, vgs_max)

    if p.method is BiasMethod.SELF:
        vg = 0.0
        if p.rs == 0:
            return [{"x": vg, "y": 0.0}, {"x": vg, "y": max(y_max_ma, 1.0)}]
        vgs_min = p.vp if p.vp is not None else -10.0
        vgs_max = 0.0
        return _sloped_bias_line(vg, p.rs, vgs_min, vgs_max)

    if p.method is BiasMethod.DIVIDER:
        vg = p.vg
        if p.rs == 0:
            return [{"x": vg, "y": 0.0}, {"x": vg, "y": max(y_max_ma, 1.0)}]
        if p.device in (FetDevice.JFET_N, FetDevice.DMOS_N):
            vgs_min = p.vp if p.vp is not None else -10.0
            vgs_max = max(vg, 0.0)
        else:
            vgs_min = 0.0
            vgs_max = max(vg, p.vt or 0.0)
        return _sloped_bias_line(vg, p.rs, vgs_min, vgs_max)

    if p.method is BiasMethod.FEEDBACK:
        # VGS = VDD - ID*RD => ID = (VDD - VGS)/RD
        return _sloped_bias_line(p.vdd, p.rd, 0.0, p.vdd)

    return []


def _load_line(p: FetParams) -> list[dict[str, float]]:
    denom = p.rd + p.rs
    id_max_ma = (p.vdd / denom) * 1000.0 if denom > 0 else 0.0
    return [
        {"x": 0.0, "y": id_max_ma},
        {"x": p.vdd, "y": 0.0},
    ]


def build_graph_data(result: FetResult, p: FetParams, n: int = 120) -> dict:
    """Build graph-ready data for transfer curve (A) and DC load line (B)."""
    transfer = _transfer_curve(p, n)
    y_max_ma = max((pt["y"] for pt in transfer), default=1.0)
    # include Q point / load line in scale consideration
    if result.region not in (Region.CUTOFF, Region.INVALID):
        y_max_ma = max(y_max_ma, result.idq * 1000.0)
    y_max_ma = max(y_max_ma, (p.vdd / (p.rd + p.rs)) * 1000.0)

    bias = _bias_line(p, y_max_ma)

    q_a = None
    q_b = None
    if result.region in (Region.SATURATION, Region.OHMIC):
        q_a = {"x": result.vgsq, "y": result.idq * 1000.0, "label": f"Q ({result.vgsq:.3g} V, {result.idq*1000:.3g} mA)"}
        q_b = {"x": result.vdsq, "y": result.idq * 1000.0, "label": f"Q ({result.vdsq:.3g} V, {result.idq*1000:.3g} mA)"}

    region_ok = result.region in (Region.SATURATION,)
    warning = None
    if result.region is Region.CUTOFF:
        warning = "Cutoff: no valid Q-point (ID~0). Graph shows curves/lines for reference."
    elif result.region is Region.OHMIC:
        warning = "Ohmic/triode region: saturation assumption not satisfied; Q-point is not a valid saturation solution."
    elif result.region is Region.INVALID:
        warning = "Invalid result: no valid operating point. Do not use stale values."

    return {
        "graph_a": {
            "x_label": "VGS (V)",
            "y_label": "ID (mA)",
            "transfer_curve": transfer,
            "bias_line": bias,
            "q_point": q_a,
        },
        "graph_b": {
            "x_label": "VDS (V)",
            "y_label": "ID (mA)",
            "load_line": _load_line(p),
            "q_point": q_b,
        },
        "meta": {
            "source": "computed",
            "device": p.device.value,
            "method": p.method.value,
            "status": result.status.value,
            "region": result.region.value,
            "region_ok": region_ok,
            "warning": warning,
        },
    }
