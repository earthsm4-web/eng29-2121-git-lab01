import math

import pytest

from fet.params import BiasMethod, FetDevice, FetParams
from fet.validate import parse_form_fet


# --- Valid cases (form units: V, kΩ, mA, mA/V^2) ---

def test_parse_jfet_self_bias_ee02_converts_units():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "2", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert errors == {}
    assert params == FetParams(
        device=FetDevice.JFET_N,
        method=BiasMethod.SELF,
        vdd=15.0,
        rd=2000.0,
        rs=1000.0,
        idss=0.008,
        vp=-4.0,
    )


def test_parse_jfet_voltage_divider_ee03():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "divider",
        "vdd": "15", "rd": "1", "rs": "1",
        "r1": "400", "r2": "100",
        "idss": "8", "vp": "-4",
    })
    assert errors == {}
    assert params is not None
    assert params.device is FetDevice.JFET_N
    assert params.method is BiasMethod.DIVIDER
    assert params.r1 == 400_000.0
    assert params.r2 == 100_000.0
    assert params.vg == pytest.approx(3.0)  # VDD*R2/(R1+R2)
    assert params.rth == pytest.approx(80_000.0)


def test_parse_jfet_fixed_bias_ee01():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "fixed",
        "vdd": "15", "rd": "2", "rs": "0",
        "vg_bias": "-2", "idss": "8", "vp": "-4",
    })
    assert errors == {}
    assert params is not None
    assert params.method is BiasMethod.FIXED
    assert params.vg_bias == -2.0
    assert params.rs == 0.0


def test_parse_dmos_fixed_allows_positive_vgs_bias_ee04():
    params, errors = parse_form_fet({
        "device": "dmos_n", "method": "fixed",
        "vdd": "15", "rd": "0.5", "rs": "0",
        "vg_bias": "1", "idss": "8", "vp": "-4",
    })
    assert errors == {}
    assert params is not None
    assert params.device is FetDevice.DMOS_N
    assert params.vg_bias == 1.0
    assert params.rd == 500.0


def test_parse_emos_fixed_converts_k_ee07():
    params, errors = parse_form_fet({
        "device": "emos_n", "method": "fixed",
        "vdd": "15", "rd": "2", "rs": "0",
        "vg_bias": "4", "vt": "2", "k": "1",
    })
    assert errors == {}
    assert params is not None
    assert params.device is FetDevice.EMOS_N
    assert params.vt == 2.0
    assert params.k == pytest.approx(0.001)  # 1 mA/V^2 -> 0.001 A/V^2
    assert params.idss is None
    assert params.vp is None


def test_parse_emos_drain_feedback_ee09():
    params, errors = parse_form_fet({
        "device": "emos_n", "method": "feedback",
        "vdd": "12", "rd": "2", "rs": "0",
        "rg": "1000", "vt": "2", "k": "1",
    })
    assert errors == {}
    assert params is not None
    assert params.method is BiasMethod.FEEDBACK
    assert params.rg == 1_000_000.0
    assert params.rs == 0.0


# --- Invalid / reject cases ---

def test_reject_missing_required_field():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "2",  # rs missing
        "idss": "8", "vp": "-4",
    })
    assert params is None
    assert "rs" in errors


def test_reject_non_numeric():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "two", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert params is None
    assert "rd" in errors


def test_reject_non_finite():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "inf", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert params is None
    assert "rd" in errors


@pytest.mark.parametrize("field,value", [
    ("vdd", "0"),
    ("vdd", "-12"),
    ("rd", "0"),
    ("rs", "-1"),
])
def test_reject_non_positive_vdd_and_resistors(field, value):
    form = {
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "2", "rs": "1",
        "idss": "8", "vp": "-4",
    }
    form[field] = value
    params, errors = parse_form_fet(form)
    assert params is None
    assert field in errors


def test_reject_idss_not_positive():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "2", "rs": "1",
        "idss": "0", "vp": "-4",
    })
    assert params is None
    assert "idss" in errors


def test_reject_vp_sign_for_n_channel_jfet():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "2", "rs": "1",
        "idss": "8", "vp": "4",
    })
    assert params is None
    assert "vp" in errors
    assert "negative" in errors["vp"].lower()


def test_reject_vp_zero_for_n_channel():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "self",
        "vdd": "15", "rd": "2", "rs": "1",
        "idss": "8", "vp": "0",
    })
    assert params is None
    assert "vp" in errors


def test_reject_jfet_fixed_positive_vg_bias():
    # N-channel JFET fixed bias with positive VGS would forward-bias gate junction.
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "fixed",
        "vdd": "15", "rd": "2", "rs": "0",
        "vg_bias": "1", "idss": "8", "vp": "-4",
    })
    assert params is None
    assert "vg_bias" in errors


def test_reject_emos_vt_not_positive():
    params, errors = parse_form_fet({
        "device": "emos_n", "method": "fixed",
        "vdd": "15", "rd": "2", "rs": "0",
        "vg_bias": "4", "vt": "0", "k": "1",
    })
    assert params is None
    assert "vt" in errors


def test_reject_emos_k_not_positive():
    params, errors = parse_form_fet({
        "device": "emos_n", "method": "fixed",
        "vdd": "15", "rd": "2", "rs": "0",
        "vg_bias": "4", "vt": "2", "k": "0",
    })
    assert params is None
    assert "k" in errors


def test_reject_divider_r1_zero():
    params, errors = parse_form_fet({
        "device": "jfet_n", "method": "divider",
        "vdd": "15", "rd": "1", "rs": "1",
        "r1": "0", "r2": "100",
        "idss": "8", "vp": "-4",
    })
    assert params is None
    assert "r1" in errors


def test_reject_unknown_device_or_method():
    params, errors = parse_form_fet({
        "device": "bjt_npn", "method": "self",
        "vdd": "15", "rd": "2", "rs": "1",
        "idss": "8", "vp": "-4",
    })
    assert params is None
    assert "device" in errors
