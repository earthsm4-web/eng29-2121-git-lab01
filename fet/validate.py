"""Parse and validate FET form input into SI-unit parameters."""

from __future__ import annotations

import math
from collections.abc import Mapping

from .params import BiasMethod, FetDevice, FetParams

# Required form fields per (device, method). Values are form field names.
COMMON_FIELDS = ("vdd", "rd", "rs")
SHOCKLEY_FIELDS = ("idss", "vp")
SQUARE_LAW_FIELDS = ("vt", "k")

MODE_FIELDS: dict[tuple[FetDevice, BiasMethod], tuple[str, ...]] = {
    (FetDevice.JFET_N, BiasMethod.FIXED): (*COMMON_FIELDS, "vg_bias", *SHOCKLEY_FIELDS),
    (FetDevice.JFET_N, BiasMethod.SELF): (*COMMON_FIELDS, *SHOCKLEY_FIELDS),
    (FetDevice.JFET_N, BiasMethod.DIVIDER): (*COMMON_FIELDS, "r1", "r2", *SHOCKLEY_FIELDS),
    (FetDevice.DMOS_N, BiasMethod.FIXED): (*COMMON_FIELDS, "vg_bias", *SHOCKLEY_FIELDS),
    (FetDevice.DMOS_N, BiasMethod.SELF): (*COMMON_FIELDS, *SHOCKLEY_FIELDS),
    (FetDevice.DMOS_N, BiasMethod.DIVIDER): (*COMMON_FIELDS, "r1", "r2", *SHOCKLEY_FIELDS),
    (FetDevice.EMOS_N, BiasMethod.FIXED): (*COMMON_FIELDS, "vg_bias", *SQUARE_LAW_FIELDS),
    (FetDevice.EMOS_N, BiasMethod.DIVIDER): (*COMMON_FIELDS, "r1", "r2", *SQUARE_LAW_FIELDS),
    (FetDevice.EMOS_N, BiasMethod.FEEDBACK): (*COMMON_FIELDS, "rg", *SQUARE_LAW_FIELDS),
}

# Form fields that represent resistance in kΩ and must be converted to Ω.
KOHM_FIELDS = {"rd", "rs", "rg", "r1", "r2"}
# Form fields that represent current in mA and must be converted to A.
MA_FIELDS = {"idss"}
# Form fields that represent transconductance parameter in mA/V^2 -> A/V^2.
MA_PER_V2_FIELDS = {"k"}

DISPLAY = {
    "vdd": "VDD",
    "rd": "RD",
    "rs": "RS",
    "rg": "RG",
    "r1": "R1",
    "r2": "R2",
    "vg_bias": "VG",
    "idss": "IDSS",
    "vp": "VP",
    "vt": "VT",
    "k": "K",
}


def parse_form_fet(form: Mapping[str, str]) -> tuple[FetParams | None, dict[str, str]]:
    """Return (params, {}) on valid input, or (None, errors) otherwise.

    Resistances are converted from kΩ to Ω, IDSS from mA to A, and K from
    mA/V^2 to A/V^2. Voltages remain in V.
    """
    errors: dict[str, str] = {}

    raw_device = (form.get("device") or "").strip()
    raw_method = (form.get("method") or "").strip()

    try:
        device = FetDevice(raw_device)
    except ValueError:
        errors["device"] = f"device must be one of: {', '.join(d.value for d in FetDevice)}"
        device = None

    try:
        method = BiasMethod(raw_method)
    except ValueError:
        errors["method"] = f"method must be one of: {', '.join(m.value for m in BiasMethod)}"
        method = None

    if device is None or method is None:
        return None, errors

    required = MODE_FIELDS.get((device, method))
    if required is None:
        errors["method"] = f"method '{method.value}' is not supported for device '{device.value}'"
        return None, errors

    values: dict[str, float] = {}
    for field in required:
        raw = (form.get(field) or "").strip()
        name = DISPLAY.get(field, field)
        if not raw:
            errors[field] = f"{name} is required"
            continue
        try:
            value = float(raw)
        except ValueError:
            errors[field] = f"{name} must be a number"
            continue
        if not math.isfinite(value):
            errors[field] = f"{name} must be a finite number"
            continue
        values[field] = value

    if errors:
        return None, errors

    # Sign/value constraints (on form-unit values before conversion where noted).
    if values["vdd"] <= 0:
        errors["vdd"] = "VDD must be greater than 0"

    # Resistances: RD, RG, R1, R2 must be > 0. RS must be > 0 for self-bias
    # (otherwise VGS = -ID*RS collapses), but may be 0 for fixed/divider/feedback.
    for field in ("rd", "rg", "r1", "r2"):
        if field in values and values[field] <= 0:
            errors[field] = f"{DISPLAY[field]} must be greater than 0"
    if "rs" in values:
        if method is BiasMethod.SELF and values["rs"] <= 0:
            errors["rs"] = "RS must be greater than 0 for self-bias"
        elif values["rs"] < 0:
            errors["rs"] = "RS must be greater than or equal to 0"

    if "idss" in values and values["idss"] <= 0:
        errors["idss"] = "IDSS must be greater than 0"

    if "vp" in values:
        if device.is_n_channel and values["vp"] >= 0:
            errors["vp"] = "VP (VGS(off)) must be negative for N-channel devices"
        elif not device.is_n_channel and values["vp"] <= 0:
            errors["vp"] = "VP (VGS(off)) must be positive for P-channel devices"

    if "vt" in values and values["vt"] <= 0:
        errors["vt"] = "VT must be greater than 0"

    if "k" in values and values["k"] <= 0:
        errors["k"] = "K must be greater than 0"

    # JFET N-channel gate junction must not be forward-biased in DC fixed bias.
    if device is FetDevice.JFET_N and "vg_bias" in values and values["vg_bias"] > 0:
        errors["vg_bias"] = "VG must not be positive for N-channel JFET fixed bias (gate junction would forward-bias)"

    if errors:
        return None, errors

    # Unit conversions to SI.
    for field in KOHM_FIELDS:
        if field in values:
            values[field] = values[field] * 1000.0
    for field in MA_FIELDS:
        if field in values:
            values[field] = values[field] * 0.001
    for field in MA_PER_V2_FIELDS:
        if field in values:
            values[field] = values[field] * 0.001

    params = FetParams(
        device=device,
        method=method,
        vdd=values["vdd"],
        rd=values["rd"],
        rs=values.get("rs", 0.0),
        rg=values.get("rg"),
        r1=values.get("r1"),
        r2=values.get("r2"),
        vg_bias=values.get("vg_bias"),
        idss=values.get("idss"),
        vp=values.get("vp"),
        vt=values.get("vt"),
        k=values.get("k"),
    )
    return params, {}
