"""DC bias solutions for N-channel FET circuits (EE01-EE09)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .params import BiasMethod, FetDevice, FetParams
from .region import ModelStatus, Region, classify_emos_region, classify_jfet_region


@dataclass(frozen=True)
class FetResult:
    device: FetDevice
    method: BiasMethod
    region: Region
    status: ModelStatus
    idq: float
    vgsq: float
    vdsq: float
    vg: float
    vs: float
    vd: float
    reason: str = ""
    assumptions: tuple[str, ...] = ()


def _shockley_id(idss: float, vgs: float, vp: float) -> float:
    """Shockley drain current (A) for N-channel JFET/d-MOSFET."""
    if vgs <= vp:
        return 0.0
    return idss * (1.0 - vgs / vp) ** 2


def _pick_physical_vgs_jfet(roots: list[float], vp: float) -> float | None:
    """Pick N-channel JFET root in (VP, 0]."""
    eps = 1e-9
    candidates = [r for r in roots if (vp + eps) < r <= eps]
    if not candidates:
        for r in roots:
            if abs(r - vp) <= eps and r > vp:
                candidates.append(r)
            elif abs(r) <= eps and r > vp:
                candidates.append(r)
    if not candidates:
        return None
    # For JFET, less negative (closer to 0) is the normal physical root.
    return max(candidates)


def _pick_physical_vgs_dmos(roots: list[float], vp: float) -> float | None:
    """Pick N-channel d-MOSFET root in (VP, +inf)."""
    eps = 1e-9
    candidates = [r for r in roots if r > (vp + eps)]
    if not candidates:
        for r in roots:
            if abs(r - vp) <= eps and r > vp:
                candidates.append(r)
    if not candidates:
        return None
    # Prefer root closest to 0 / smallest magnitude in normal operating range.
    # When both are above VP, choose the one that gives smaller |VGS| distance from 0.
    candidates.sort(key=lambda r: abs(r))
    return candidates[0]


def _solve_quadratic(a: float, b: float, c: float) -> list[float]:
    if abs(a) < 1e-18:
        if abs(b) < 1e-18:
            return []
        return [-c / b]
    disc = b * b - 4.0 * a * c
    if disc < -1e-12:
        return []
    if disc < 0:
        disc = 0.0
    s = math.sqrt(disc)
    return [(-b + s) / (2.0 * a), (-b - s) / (2.0 * a)]


def _result_from_vgs_shockley(p: FetParams, vg: float, vgs: float, assumptions: tuple[str, ...]) -> FetResult:
    idq = _shockley_id(p.idss, vgs, p.vp)
    vs = idq * p.rs
    vd = p.vdd - idq * p.rd
    vds = vd - vs
    region = classify_jfet_region(vgs, vds, p.vp)
    if region is Region.CUTOFF:
        return FetResult(
            device=p.device, method=p.method, region=Region.CUTOFF,
            status=ModelStatus.MODEL_WARNING,
            idq=0.0, vgsq=min(vgs, p.vp), vdsq=p.vdd, vg=vg, vs=0.0, vd=p.vdd,
            reason="VGS is at/below VP (VGS(off)); device is in cutoff (ID≈0).",
            assumptions=assumptions,
        )
    if region is Region.OHMIC:
        return FetResult(
            device=p.device, method=p.method, region=Region.OHMIC,
            status=ModelStatus.MODEL_WARNING,
            idq=idq, vgsq=vgs, vdsq=vds, vg=vg, vs=vs, vd=vd,
            reason=(
                "VDS < VGS - VP; Shockley saturation assumption is not satisfied "
                "(ohmic/triode region). Q-point is not confirmed as a valid saturation operating point."
            ),
            assumptions=assumptions,
        )
    if vds < 0:
        return FetResult(
            device=p.device, method=p.method, region=Region.INVALID,
            status=ModelStatus.MODEL_INVALID,
            idq=idq, vgsq=vgs, vdsq=vds, vg=vg, vs=vs, vd=vd,
            reason="Computed VDS is negative; load line and device equations do not yield a valid operating point.",
            assumptions=assumptions,
        )
    return FetResult(
        device=p.device, method=p.method, region=Region.SATURATION,
        status=ModelStatus.MODEL_VALID,
        idq=idq, vgsq=vgs, vdsq=vds, vg=vg, vs=vs, vd=vd,
        reason="Shockley solution satisfies saturation condition (VDS >= VGS - VP).",
        assumptions=assumptions,
    )


def _solve_shockley_with_vg(p: FetParams, vg: float, assumptions: tuple[str, ...]) -> FetResult:
    """Solve N-channel JFET/d-MOS where VGS = VG - ID*RS and ID follows Shockley."""
    vp = p.vp
    idss = p.idss
    assert vp is not None and idss is not None

    if p.rs == 0:
        vgs = vg
        if vgs <= vp:
            return FetResult(
                device=p.device, method=p.method, region=Region.CUTOFF,
                status=ModelStatus.MODEL_WARNING,
                idq=0.0, vgsq=vgs, vdsq=p.vdd, vg=vg, vs=0.0, vd=p.vdd,
                reason="VGS <= VP (VGS(off)); device is in cutoff (ID≈0).",
                assumptions=assumptions,
            )
        # JFET N-ch should not operate with positive VGS in this model.
        if p.device is FetDevice.JFET_N and vgs > 0:
            return FetResult(
                device=p.device, method=p.method, region=Region.INVALID,
                status=ModelStatus.MODEL_INVALID,
                idq=_shockley_id(idss, vgs, vp), vgsq=vgs, vdsq=p.vdd, vg=vg, vs=0.0, vd=p.vdd,
                reason="Positive VGS is not valid for N-channel JFET in this DC bias model.",
                assumptions=assumptions,
            )
        return _result_from_vgs_shockley(p, vg, vgs, assumptions)

    # Quadratic in VGS: A*VGS^2 + (VP^2 - 2*A*VP)*VGS + VP^2*(A - VG) = 0, A = IDSS*RS
    a_coeff = idss * p.rs
    b_coeff = vp * vp - 2.0 * a_coeff * vp
    c_coeff = (vp * vp) * (a_coeff - vg)
    roots = _solve_quadratic(a_coeff, b_coeff, c_coeff)
    if p.device is FetDevice.JFET_N:
        vgs = _pick_physical_vgs_jfet(roots, vp)
    else:
        vgs = _pick_physical_vgs_dmos(roots, vp)
    if vgs is None:
        vgs_cut = min(vg, vp)
        return FetResult(
            device=p.device, method=p.method, region=Region.CUTOFF,
            status=ModelStatus.MODEL_WARNING,
            idq=0.0, vgsq=vgs_cut, vdsq=p.vdd, vg=vg, vs=0.0, vd=p.vdd,
            reason="No physical Shockley root found; operating point is at cutoff.",
            assumptions=assumptions,
        )
    if p.device is FetDevice.JFET_N and vgs > 1e-9:
        return FetResult(
            device=p.device, method=p.method, region=Region.INVALID,
            status=ModelStatus.MODEL_INVALID,
            idq=_shockley_id(idss, vgs, vp), vgsq=vgs, vdsq=p.vdd - _shockley_id(idss, vgs, vp) * (p.rd + p.rs),
            vg=vg, vs=_shockley_id(idss, vgs, vp) * p.rs, vd=p.vdd - _shockley_id(idss, vgs, vp) * p.rd,
            reason="Positive VGS is not valid for N-channel JFET in this DC bias model.",
            assumptions=assumptions,
        )
    return _result_from_vgs_shockley(p, vg, vgs, assumptions)


# ---- JFET / d-MOS solvers ----

def solve_jfet_fixed(p: FetParams) -> FetResult:
    assert p.vg_bias is not None
    return _solve_shockley_with_vg(p, vg=p.vg_bias,
        assumptions=("IG≈0", "Shockley saturation model (JFET N-channel)", "Fixed bias: VGS = VG - ID*RS"))


def solve_jfet_self(p: FetParams) -> FetResult:
    return _solve_shockley_with_vg(p, vg=0.0,
        assumptions=("IG≈0", "Shockley saturation model (JFET N-channel)", "Self-bias: VG≈0, VGS = -ID*RS"))


def solve_jfet_divider(p: FetParams) -> FetResult:
    return _solve_shockley_with_vg(p, vg=p.vg,
        assumptions=("IG≈0", "Shockley saturation model (JFET N-channel)", "Voltage-divider: VG=VDD*R2/(R1+R2), VGS=VG-ID*RS"))


def solve_dmos_fixed(p: FetParams) -> FetResult:
    assert p.vg_bias is not None
    return _solve_shockley_with_vg(p, vg=p.vg_bias,
        assumptions=("IG≈0", "Shockley saturation model (d-MOSFET N-channel)", "Fixed bias: VGS = VG - ID*RS"))


def solve_dmos_self(p: FetParams) -> FetResult:
    return _solve_shockley_with_vg(p, vg=0.0,
        assumptions=("IG≈0", "Shockley saturation model (d-MOSFET N-channel)", "Self-bias: VG≈0, VGS = -ID*RS"))


def solve_dmos_divider(p: FetParams) -> FetResult:
    return _solve_shockley_with_vg(p, vg=p.vg,
        assumptions=("IG≈0", "Shockley saturation model (d-MOSFET N-channel)", "Voltage-divider: VG=VDD*R2/(R1+R2), VGS=VG-ID*RS"))


# ---- e-MOSFET solvers ----

def _solve_emos_square_law(p: FetParams, vg: float, source_resistance: float, assumptions: tuple[str, ...]) -> FetResult:
    """Solve N-channel e-MOSFET with VGS = VG - ID*source_resistance and square-law."""
    vt = p.vt
    k = p.k
    assert vt is not None and k is not None

    if source_resistance == 0:
        vgs = vg
        if vgs <= vt:
            return FetResult(
                device=p.device, method=p.method, region=Region.CUTOFF,
                status=ModelStatus.MODEL_WARNING,
                idq=0.0, vgsq=vgs, vdsq=p.vdd, vg=vg, vs=0.0, vd=p.vdd,
                reason="VGS <= VT; enhancement MOSFET is in cutoff (ID≈0).",
                assumptions=assumptions,
            )
        idq = k * (vgs - vt) ** 2
        vs = 0.0
        vd = p.vdd - idq * p.rd
        vds = vd - vs
        return _finalize_emos_result(p, vg=vg, vgs=vgs, idq=idq, vs=vs, vd=vd, vds=vds, assumptions=assumptions)

    # u = VGS - VT > 0: K*Rs*u^2 + u + (VT - VG) = 0
    a_coeff = k * source_resistance
    b_coeff = 1.0
    c_coeff = vt - vg
    roots = _solve_quadratic(a_coeff, b_coeff, c_coeff)
    candidates = [r for r in roots if r > 1e-9]
    if not candidates:
        # No ON root; cutoff
        return FetResult(
            device=p.device, method=p.method, region=Region.CUTOFF,
            status=ModelStatus.MODEL_WARNING,
            idq=0.0, vgsq=min(vg, vt), vdsq=p.vdd, vg=vg, vs=0.0, vd=p.vdd,
            reason="No physical square-law root with VGS > VT; device is in cutoff.",
            assumptions=assumptions,
        )
    u = min(candidates)  # smallest positive VGS-VT is usually physical
    vgs = vt + u
    idq = k * u * u
    # source_resistance is RS in normal cases; for feedback VG relation uses RD but VGS loop same.
    vs = idq * p.rs
    vd = p.vdd - idq * p.rd
    vds = vd - vs
    return _finalize_emos_result(p, vg=vg, vgs=vgs, idq=idq, vs=vs, vd=vd, vds=vds, assumptions=assumptions)


def _finalize_emos_result(p: FetParams, *, vg: float, vgs: float, idq: float, vs: float, vd: float, vds: float,
                          assumptions: tuple[str, ...]) -> FetResult:
    region = classify_emos_region(vgs, vds, p.vt)
    if region is Region.CUTOFF:
        return FetResult(
            device=p.device, method=p.method, region=Region.CUTOFF,
            status=ModelStatus.MODEL_WARNING,
            idq=0.0, vgsq=vgs, vdsq=p.vdd, vg=vg, vs=0.0, vd=p.vdd,
            reason="VGS <= VT; enhancement MOSFET is in cutoff (ID≈0).",
            assumptions=assumptions,
        )
    if region is Region.OHMIC:
        return FetResult(
            device=p.device, method=p.method, region=Region.OHMIC,
            status=ModelStatus.MODEL_WARNING,
            idq=idq, vgsq=vgs, vdsq=vds, vg=vg, vs=vs, vd=vd,
            reason="VDS < VGS - VT; saturation assumption is not satisfied (ohmic/triode region).",
            assumptions=assumptions,
        )
    if vds < 0:
        return FetResult(
            device=p.device, method=p.method, region=Region.INVALID,
            status=ModelStatus.MODEL_INVALID,
            idq=idq, vgsq=vgs, vdsq=vds, vg=vg, vs=vs, vd=vd,
            reason="Computed VDS is negative; no valid operating point.",
            assumptions=assumptions,
        )
    return FetResult(
        device=p.device, method=p.method, region=Region.SATURATION,
        status=ModelStatus.MODEL_VALID,
        idq=idq, vgsq=vgs, vdsq=vds, vg=vg, vs=vs, vd=vd,
        reason="Square-law solution satisfies saturation condition (VDS >= VGS - VT).",
        assumptions=assumptions,
    )


def solve_emos_fixed(p: FetParams) -> FetResult:
    assert p.vg_bias is not None
    vg = p.vg_bias
    # VGS = VG - ID*RS
    return _solve_emos_square_law(p, vg=vg, source_resistance=p.rs,
        assumptions=("IG≈0", "Square-law saturation model (e-MOSFET N-channel)", "Fixed/gate bias: VGS = VG - ID*RS"))


def solve_emos_divider(p: FetParams) -> FetResult:
    vg = p.vg
    return _solve_emos_square_law(p, vg=vg, source_resistance=p.rs,
        assumptions=("IG≈0", "Square-law saturation model (e-MOSFET N-channel)", "Voltage-divider: VG=VDD*R2/(R1+R2), VGS=VG-ID*RS"))


def solve_emos_feedback(p: FetParams) -> FetResult:
    """Drain-to-gate feedback bias (EE09): VG≈VD, VS=0, VGS = VDD - ID*RD."""
    # Here the loop is VGS = VDD - ID*RD (source resistance equivalent is RD).
    # We pass vg=VDD and source_resistance=RD; VS stays 0 because p.rs is 0.
    assumptions = ("IG≈0", "Square-law saturation model (e-MOSFET N-channel)", "Drain-feedback: VG≈VD, VGS = VDD - ID*RD")
    vt = p.vt
    k = p.k
    assert vt is not None and k is not None
    # VGS = VDD - K*RD*(VGS-VT)^2
    a_coeff = k * p.rd
    b_coeff = 1.0
    c_coeff = vt - p.vdd
    roots = _solve_quadratic(a_coeff, b_coeff, c_coeff)
    candidates = [r for r in roots if r > 1e-9]
    if not candidates:
        return FetResult(
            device=p.device, method=p.method, region=Region.CUTOFF,
            status=ModelStatus.MODEL_WARNING,
            idq=0.0, vgsq=min(p.vdd, vt), vdsq=p.vdd, vg=p.vdd, vs=0.0, vd=p.vdd,
            reason="No physical square-law root with VGS > VT; device is in cutoff.",
            assumptions=assumptions,
        )
    u = min(candidates)
    vgs = vt + u
    idq = k * u * u
    vs = 0.0
    vd = p.vdd - idq * p.rd
    vgs_actual = vd - vs  # should equal vgs
    vds = vd - vs
    # vg is VD (feedback)
    return _finalize_emos_result(p, vg=vd, vgs=vgs_actual, idq=idq, vs=vs, vd=vd, vds=vds, assumptions=assumptions)


def solve_fet(p: FetParams) -> FetResult:
    """Dispatch to the appropriate FET DC bias solver."""
    if p.device is FetDevice.JFET_N:
        if p.method is BiasMethod.FIXED:
            return solve_jfet_fixed(p)
        if p.method is BiasMethod.SELF:
            return solve_jfet_self(p)
        if p.method is BiasMethod.DIVIDER:
            return solve_jfet_divider(p)
    if p.device is FetDevice.DMOS_N:
        if p.method is BiasMethod.FIXED:
            return solve_dmos_fixed(p)
        if p.method is BiasMethod.SELF:
            return solve_dmos_self(p)
        if p.method is BiasMethod.DIVIDER:
            return solve_dmos_divider(p)
    if p.device is FetDevice.EMOS_N:
        if p.method is BiasMethod.FIXED:
            return solve_emos_fixed(p)
        if p.method is BiasMethod.DIVIDER:
            return solve_emos_divider(p)
        if p.method is BiasMethod.FEEDBACK:
            return solve_emos_feedback(p)
    raise NotImplementedError(f"Solver not implemented for device={p.device.value} method={p.method.value}")
