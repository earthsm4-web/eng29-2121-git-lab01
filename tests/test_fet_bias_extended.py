import pytest

from fet.bias import solve_fet
from fet.params import BiasMethod, FetDevice, FetParams
from fet.region import ModelStatus, Region


# ---------- EE04 d-MOSFET fixed bias ----------

def test_ee04_dmos_fixed_bias_positive_vgs():
    p = FetParams(
        device=FetDevice.DMOS_N,
        method=BiasMethod.FIXED,
        vdd=15.0,
        rd=500.0,
        rs=0.0,
        vg_bias=1.0,
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert r.status is ModelStatus.MODEL_VALID
    assert r.region is Region.SATURATION
    assert r.vgsq == pytest.approx(1.0)
    assert r.idq == pytest.approx(0.0125)   # 12.5 mA > IDSS (allowed for d-MOS)
    assert r.vd == pytest.approx(8.75)
    assert r.vdsq == pytest.approx(8.75)
    assert r.vs == pytest.approx(0.0)


# ---------- EE05 d-MOSFET self-bias ----------

def test_ee05_dmos_self_bias():
    p = FetParams(
        device=FetDevice.DMOS_N,
        method=BiasMethod.SELF,
        vdd=15.0,
        rd=1500.0,
        rs=500.0,
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert r.status is ModelStatus.MODEL_VALID
    assert r.region is Region.SATURATION
    assert r.vgsq == pytest.approx(-1.5278640450004204)
    assert r.idq == pytest.approx(0.003055728090000841)
    assert r.vs == pytest.approx(1.5278640450004204)
    assert r.vd == pytest.approx(10.41640786499874)
    assert r.vdsq == pytest.approx(8.888543819998319)
    # consistency
    assert r.idq == pytest.approx(0.008 * (1 - r.vgsq / (-4.0)) ** 2)


# ---------- EE06 d-MOSFET voltage divider ----------

def test_ee06_dmos_voltage_divider_positive_vgs():
    p = FetParams(
        device=FetDevice.DMOS_N,
        method=BiasMethod.DIVIDER,
        vdd=15.0,
        rd=500.0,
        rs=200.0,
        r1=400_000.0,
        r2=100_000.0,
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert r.status is ModelStatus.MODEL_VALID
    assert r.region is Region.SATURATION
    assert r.vg == pytest.approx(3.0)
    assert r.vgsq == pytest.approx(0.7467943448089633)
    assert r.idq == pytest.approx(0.011266028275955183)
    assert r.vs == pytest.approx(2.2532056551910366)
    assert r.vd == pytest.approx(9.366985862022408)
    assert r.vdsq == pytest.approx(7.113780206831372)
    # d-MOS allows positive VGS
    assert r.vgsq > 0


# ---------- EE07 e-MOSFET fixed bias ----------

def test_ee07_emos_fixed_bias():
    p = FetParams(
        device=FetDevice.EMOS_N,
        method=BiasMethod.FIXED,
        vdd=15.0,
        rd=2000.0,
        rs=0.0,
        vg_bias=4.0,
        vt=2.0,
        k=0.001,  # 1 mA/V^2
    )
    r = solve_fet(p)
    assert r.status is ModelStatus.MODEL_VALID
    assert r.region is Region.SATURATION
    assert r.vgsq == pytest.approx(4.0)
    assert r.idq == pytest.approx(0.004)
    assert r.vd == pytest.approx(7.0)
    assert r.vdsq == pytest.approx(7.0)
    assert r.vs == pytest.approx(0.0)


def test_ee07_emos_fixed_bias_cutoff_when_vg_below_vt():
    p = FetParams(
        device=FetDevice.EMOS_N,
        method=BiasMethod.FIXED,
        vdd=15.0,
        rd=2000.0,
        rs=0.0,
        vg_bias=1.0,  # below VT=2V
        vt=2.0,
        k=0.001,
    )
    r = solve_fet(p)
    assert r.region is Region.CUTOFF
    assert r.status is ModelStatus.MODEL_WARNING
    assert r.idq == pytest.approx(0.0)
    assert r.vdsq == pytest.approx(15.0)


# ---------- EE08 e-MOSFET voltage divider ----------

def test_ee08_emos_voltage_divider():
    p = FetParams(
        device=FetDevice.EMOS_N,
        method=BiasMethod.DIVIDER,
        vdd=15.0,
        rd=2000.0,
        rs=500.0,
        r1=200_000.0,
        r2=100_000.0,
        vt=2.0,
        k=0.0005,  # 0.5 mA/V^2
    )
    r = solve_fet(p)
    assert r.status is ModelStatus.MODEL_VALID
    assert r.region is Region.SATURATION
    assert r.vg == pytest.approx(5.0)
    assert r.vgsq == pytest.approx(4.0)
    assert r.idq == pytest.approx(0.002)
    assert r.vs == pytest.approx(1.0)
    assert r.vd == pytest.approx(11.0)
    assert r.vdsq == pytest.approx(10.0)


# ---------- EE09 e-MOSFET drain feedback ----------

def test_ee09_emos_drain_feedback():
    p = FetParams(
        device=FetDevice.EMOS_N,
        method=BiasMethod.FEEDBACK,
        vdd=12.0,
        rd=2000.0,
        rs=0.0,
        rg=1_000_000.0,
        vt=2.0,
        k=0.001,
    )
    r = solve_fet(p)
    assert r.status is ModelStatus.MODEL_VALID
    assert r.region is Region.SATURATION
    assert r.vgsq == pytest.approx(4.0)
    assert r.idq == pytest.approx(0.004)
    assert r.vd == pytest.approx(4.0)
    assert r.vg == pytest.approx(4.0)   # VG ≈ VD
    assert r.vs == pytest.approx(0.0)
    assert r.vdsq == pytest.approx(4.0)


def test_ee09_feedback_cutoff_when_vdd_below_vt():
    p = FetParams(
        device=FetDevice.EMOS_N,
        method=BiasMethod.FEEDBACK,
        vdd=1.5,   # below VT
        rd=2000.0,
        rs=0.0,
        rg=1_000_000.0,
        vt=2.0,
        k=0.001,
    )
    r = solve_fet(p)
    assert r.region is Region.CUTOFF
    assert r.status is ModelStatus.MODEL_WARNING
    assert r.idq == pytest.approx(0.0)
    assert r.vdsq == pytest.approx(1.5)
