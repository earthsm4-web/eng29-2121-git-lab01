import pytest

from fet.bias import solve_fet
from fet.params import BiasMethod, FetDevice, FetParams


def test_ee01_reference():
    # EE01: 15,2,0, IDSS=8 VP=-4 VG=-2 -> 2, -2, 11
    p = FetParams(device=FetDevice.JFET_N, method=BiasMethod.FIXED,
                  vdd=15.0, rd=2000.0, rs=0.0, vg_bias=-2.0, idss=0.008, vp=-4.0)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(2.0, abs=0.01)
    assert r.vgsq == pytest.approx(-2.0, abs=0.01)
    assert r.vdsq == pytest.approx(11.0, abs=0.01)


def test_ee02_reference():
    # EE02: 15,2,1, IDSS=8 VP=-4 -> 2, -2, 9
    p = FetParams(device=FetDevice.JFET_N, method=BiasMethod.SELF,
                  vdd=15.0, rd=2000.0, rs=1000.0, idss=0.008, vp=-4.0)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(2.0, abs=0.01)
    assert r.vgsq == pytest.approx(-2.0, abs=0.01)
    assert r.vdsq == pytest.approx(9.0, abs=0.01)


def test_ee03_reference():
    # EE03: 15,1,1, IDSS=8 VP=-4 R1=400 R2=100 -> 4.127, -1.127, 6.746
    p = FetParams(device=FetDevice.JFET_N, method=BiasMethod.DIVIDER,
                  vdd=15.0, rd=1000.0, rs=1000.0, r1=400000.0, r2=100000.0, idss=0.008, vp=-4.0)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(4.127, abs=0.01)
    assert r.vgsq == pytest.approx(-1.127, abs=0.01)
    assert r.vdsq == pytest.approx(6.746, abs=0.01)


def test_ee04_reference():
    # EE04: 15,0.5,0, IDSS=8 VP=-4 VG=1 -> 12.5, 1, 8.75
    p = FetParams(device=FetDevice.DMOS_N, method=BiasMethod.FIXED,
                  vdd=15.0, rd=500.0, rs=0.0, vg_bias=1.0, idss=0.008, vp=-4.0)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(12.5, abs=0.01)
    assert r.vgsq == pytest.approx(1.0, abs=0.01)
    assert r.vdsq == pytest.approx(8.75, abs=0.01)


def test_ee05_reference():
    # EE05: 15,0.5,0.2, IDSS=8 VP=-4 -> 4.689, -0.938, 11.718
    p = FetParams(device=FetDevice.DMOS_N, method=BiasMethod.SELF,
                  vdd=15.0, rd=500.0, rs=200.0, idss=0.008, vp=-4.0)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(4.689, abs=0.01)
    assert r.vgsq == pytest.approx(-0.938, abs=0.01)
    assert r.vdsq == pytest.approx(11.718, abs=0.01)


def test_ee06_reference():
    # EE06: 15,0.5,0.2, IDSS=8 VP=-4 R1=400 R2=100 -> 11.266, 0.747, 7.114
    p = FetParams(device=FetDevice.DMOS_N, method=BiasMethod.DIVIDER,
                  vdd=15.0, rd=500.0, rs=200.0, r1=400000.0, r2=100000.0, idss=0.008, vp=-4.0)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(11.266, abs=0.01)
    assert r.vgsq == pytest.approx(0.747, abs=0.01)
    assert r.vdsq == pytest.approx(7.114, abs=0.01)


def test_ee07_reference():
    # EE07: 15,2,0, VT=2 K=1 VG=4 -> 4, 4, 7
    p = FetParams(device=FetDevice.EMOS_N, method=BiasMethod.FIXED,
                  vdd=15.0, rd=2000.0, rs=0.0, vg_bias=4.0, vt=2.0, k=0.001)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(4.0, abs=0.01)
    assert r.vgsq == pytest.approx(4.0, abs=0.01)
    assert r.vdsq == pytest.approx(7.0, abs=0.01)


def test_ee08_reference():
    # EE08: 15,2,0.5, VT=2 K=0.5 R1=200 R2=100 -> 2, 4, 10
    p = FetParams(device=FetDevice.EMOS_N, method=BiasMethod.DIVIDER,
                  vdd=15.0, rd=2000.0, rs=500.0, r1=200000.0, r2=100000.0, vt=2.0, k=0.0005)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(2.0, abs=0.01)
    assert r.vgsq == pytest.approx(4.0, abs=0.01)
    assert r.vdsq == pytest.approx(10.0, abs=0.01)


def test_ee09_reference():
    # EE09: 12,2,0, VT=2 K=1 drain feedback -> 4, 4, 4
    p = FetParams(device=FetDevice.EMOS_N, method=BiasMethod.FEEDBACK,
                  vdd=12.0, rd=2000.0, rs=0.0, rg=1_000_000.0, vt=2.0, k=0.001)
    r = solve_fet(p)
    assert r.status.value == "MODEL_VALID"
    assert r.idq * 1000 == pytest.approx(4.0, abs=0.01)
    assert r.vgsq == pytest.approx(4.0, abs=0.01)
    assert r.vdsq == pytest.approx(4.0, abs=0.01)
