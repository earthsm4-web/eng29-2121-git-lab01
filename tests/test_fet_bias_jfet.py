import pytest

from fet.bias import solve_fet
from fet.params import BiasMethod, FetDevice, FetParams
from fet.region import ModelStatus, Region


def ee02_params(**overrides) -> FetParams:
    base = dict(
        device=FetDevice.JFET_N,
        method=BiasMethod.SELF,
        vdd=15.0,
        rd=2000.0,
        rs=1000.0,
        idss=0.008,
        vp=-4.0,
    )
    base.update(overrides)
    return FetParams(**base)


def test_ee02_jfet_self_bias_reference_case():
    r = solve_fet(ee02_params())
    assert r.device is FetDevice.JFET_N
    assert r.method is BiasMethod.SELF
    assert r.region is Region.SATURATION
    assert r.status is ModelStatus.MODEL_VALID
    assert r.vgsq == pytest.approx(-2.0)
    assert r.idq == pytest.approx(0.002)      # 2 mA
    assert r.vs == pytest.approx(2.0)
    assert r.vd == pytest.approx(11.0)
    assert r.vdsq == pytest.approx(9.0)
    assert r.vg == pytest.approx(0.0)


def test_ee02_selects_physical_root_not_below_vp():
    # Quadratic gives VGS = -2V (physical) and -8V (below VP=-4V, invalid).
    r = solve_fet(ee02_params())
    assert r.vgsq == pytest.approx(-2.0)
    assert r.vgsq > -4.0


def test_ee02_sensitivity_rs_increase_reduces_idq():
    low_rs = solve_fet(ee02_params(rs=500.0))
    high_rs = solve_fet(ee02_params(rs=1500.0))
    assert low_rs.status is ModelStatus.MODEL_VALID
    assert high_rs.status is ModelStatus.MODEL_VALID
    assert high_rs.idq < low_rs.idq


def test_ee01_jfet_fixed_bias_rs_zero():
    p = FetParams(
        device=FetDevice.JFET_N,
        method=BiasMethod.FIXED,
        vdd=15.0,
        rd=2000.0,
        rs=0.0,
        vg_bias=-2.0,
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert r.region is Region.SATURATION
    assert r.status is ModelStatus.MODEL_VALID
    assert r.vgsq == pytest.approx(-2.0)
    assert r.idq == pytest.approx(0.002)
    assert r.vs == pytest.approx(0.0)
    assert r.vd == pytest.approx(11.0)
    assert r.vdsq == pytest.approx(11.0)
    assert r.vg == pytest.approx(-2.0)


def test_ee01_jfet_fixed_bias_with_rs():
    # VGS = VG - ID*RS; quadratic.
    p = FetParams(
        device=FetDevice.JFET_N,
        method=BiasMethod.FIXED,
        vdd=15.0,
        rd=2000.0,
        rs=500.0,
        vg_bias=-1.0,
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert r.status is ModelStatus.MODEL_VALID
    # Verify KVL/KCL consistency.
    assert r.vgsq == pytest.approx(r.vg - r.idq * p.rs)
    assert r.idq == pytest.approx(0.008 * (1 - r.vgsq / p.vp) ** 2)
    assert r.vdsq == pytest.approx(p.vdd - r.idq * (p.rd + p.rs))
    assert -4.0 < r.vgsq < 0.0


def test_ee03_jfet_voltage_divider_reference_case():
    p = FetParams(
        device=FetDevice.JFET_N,
        method=BiasMethod.DIVIDER,
        vdd=15.0,
        rd=1000.0,
        rs=1000.0,
        r1=400_000.0,
        r2=100_000.0,
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert r.region is Region.SATURATION
    assert r.status is ModelStatus.MODEL_VALID
    assert r.vg == pytest.approx(3.0)
    # Physical root (the other root is ~-8.87V, below VP).
    assert r.vgsq == pytest.approx(-1.127016653792583)
    assert r.idq == pytest.approx(0.004127016653792583)
    assert r.vs == pytest.approx(4.127016653792583)
    assert r.vd == pytest.approx(10.872983346207417)
    assert r.vdsq == pytest.approx(6.745966692414834)
    # VG must not equal VGS (divider, not fixed to gate-source).
    assert r.vg != pytest.approx(r.vgsq)


def test_ee03_selects_physical_root():
    p = FetParams(
        device=FetDevice.JFET_N,
        method=BiasMethod.DIVIDER,
        vdd=15.0,
        rd=1000.0,
        rs=1000.0,
        r1=400_000.0,
        r2=100_000.0,
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert -4.0 < r.vgsq < 0.0


def test_jfet_fixed_bias_cutoff_when_vg_below_vp():
    p = FetParams(
        device=FetDevice.JFET_N,
        method=BiasMethod.FIXED,
        vdd=15.0,
        rd=2000.0,
        rs=0.0,
        vg_bias=-5.0,  # below VP=-4V
        idss=0.008,
        vp=-4.0,
    )
    r = solve_fet(p)
    assert r.region is Region.CUTOFF
    assert r.status is ModelStatus.MODEL_WARNING
    assert r.idq == pytest.approx(0.0)
    assert r.vgsq <= p.vp
    assert r.vdsq == pytest.approx(15.0)


def test_jfet_self_bias_ohmic_reports_model_warning():
    # Same Q currents as EE02 but VDD too small: VDS = 5 - 2mA*(3k) = -1V.
    p = ee02_params(vdd=5.0, rd=2000.0, rs=1000.0)
    r = solve_fet(p)
    assert r.status in (ModelStatus.MODEL_WARNING, ModelStatus.MODEL_INVALID)
    assert r.region is not Region.SATURATION
