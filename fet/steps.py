"""Step-by-step explanation strings for FET DC bias results."""

from __future__ import annotations

from .bias import FetResult
from .params import BiasMethod, FetDevice, FetParams


def _fmt_a(v: float) -> str:
    return f"{v*1000:.4f} mA"


def _fmt_v(v: float) -> str:
    return f"{v:.4f} V"


def steps_for_fet(p: FetParams, r: FetResult) -> list[str]:
    steps: list[str] = []
    steps.append(f"Device/Method: {p.device.value} / {p.method.value}")
    steps.append(f"Given: VDD={_fmt_v(p.vdd)}, RD={p.rd/1000:g} kO, RS={p.rs/1000:g} kO")

    if p.device.uses_shockley:
        steps.append("Model (Shockley): ID = IDSS*(1 - VGS/VP)^2")
        steps.append(f"Substitute params: IDSS={p.idss*1000:g} mA, VP={p.vp:g} V => ID = {p.idss*1000:g}m*(1 - VGS/({p.vp:g}))^2")
    else:
        steps.append("Model (square-law): ID = K*(VGS - VT)^2")
        steps.append(f"Substitute params: VT={p.vt:g} V, K={p.k*1000:g} mA/V^2 => ID = {p.k*1000:g}m*(VGS - {p.vt:g})^2")

    if p.method is BiasMethod.FIXED:
        steps.append(f"Fixed/gate bias: VG = {_fmt_v(p.vg_bias if p.vg_bias is not None else r.vg)}")
        if p.rs == 0:
            steps.append(f"RS=0 => VGS = VG - ID*RS = {_fmt_v(r.vg)} - ID*0 = {_fmt_v(r.vgsq)}")
        else:
            steps.append(f"Gate/source loop: VGS = VG - ID*RS = {_fmt_v(r.vg)} - ID*{p.rs:g}")
            steps.append(f"Substitute IDQ: VGSQ = {_fmt_v(r.vg)} - ({r.idq:.6g}*{p.rs:g}) = {_fmt_v(r.vgsq)}")
    elif p.method is BiasMethod.SELF:
        steps.append("Self-bias: VG ~= 0 V (gate return), VS = ID*RS")
        steps.append(f"VGS = VG - VS = 0 - ID*RS = -ID*{p.rs:g}")
        steps.append(f"Substitute IDQ: VGSQ = -({r.idq:.6g}*{p.rs:g}) = {_fmt_v(r.vgsq)}")
    elif p.method is BiasMethod.DIVIDER:
        steps.append(f"Voltage divider: VG = VDD*R2/(R1+R2) = {_fmt_v(p.vdd)}*{p.r2:g}/({p.r1:g}+{p.r2:g}) = {_fmt_v(r.vg)}")
        steps.append(f"Gate/source loop: VGS = VG - ID*RS = {_fmt_v(r.vg)} - ID*{p.rs:g}")
        steps.append(f"Substitute IDQ: VGSQ = {_fmt_v(r.vg)} - ({r.idq:.6g}*{p.rs:g}) = {_fmt_v(r.vgsq)}")
    elif p.method is BiasMethod.FEEDBACK:
        steps.append("Drain-feedback: RG carries ~0 gate current, so VG ~= VD and VS=0")
        steps.append(f"VGS = VD = VDD - ID*RD = {_fmt_v(p.vdd)} - ID*{p.rd:g}")
        steps.append(f"Substitute IDQ: VGSQ = {_fmt_v(p.vdd)} - ({r.idq:.6g}*{p.rd:g}) = {_fmt_v(r.vgsq)}")

    steps.append(f"Solved Q-point: VGSQ={_fmt_v(r.vgsq)}, IDQ={_fmt_a(r.idq)}")
    steps.append(f"Node voltages: VG={_fmt_v(r.vg)}, VS={_fmt_v(r.vs)} (IDQ*RS), VD={_fmt_v(r.vd)} (VDD-IDQ*RD)")
    steps.append(f"VDSQ = VD - VS = {_fmt_v(r.vd)} - {_fmt_v(r.vs)} = {_fmt_v(r.vdsq)}")
    steps.append(f"Status: {r.status.value} / region={r.region.value} - {r.reason}")
    return steps
