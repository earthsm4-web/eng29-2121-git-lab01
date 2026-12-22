import pytest

from fet.bias import solve_fet
from fet.graph import build_graph_data
from fet.params import BiasMethod, FetDevice, FetParams


def ee02():
    return FetParams(
        device=FetDevice.JFET_N, method=BiasMethod.SELF,
        vdd=15.0, rd=2000.0, rs=1000.0, idss=0.008, vp=-4.0,
    )


def ee03():
    return FetParams(
        device=FetDevice.JFET_N, method=BiasMethod.DIVIDER,
        vdd=15.0, rd=1000.0, rs=1000.0, r1=400_000.0, r2=100_000.0,
        idss=0.008, vp=-4.0,
    )


def ee07():
    return FetParams(
        device=FetDevice.EMOS_N, method=BiasMethod.FIXED,
        vdd=15.0, rd=2000.0, rs=0.0, vg_bias=4.0, vt=2.0, k=0.001,
    )


def test_graph_a_qpoint_matches_ee02_result():
    p = ee02()
    r = solve_fet(p)
    g = build_graph_data(r, p)
    qa = g["graph_a"]["q_point"]
    assert qa["x"] == pytest.approx(r.vgsq)
    assert qa["y"] == pytest.approx(r.idq * 1000)  # mA


def test_graph_b_qpoint_matches_ee02_result():
    p = ee02()
    r = solve_fet(p)
    g = build_graph_data(r, p)
    qb = g["graph_b"]["q_point"]
    assert qb["x"] == pytest.approx(r.vdsq)
    assert qb["y"] == pytest.approx(r.idq * 1000)


def test_transfer_curve_follows_shockley_for_jfet():
    p = ee02()
    r = solve_fet(p)
    g = build_graph_data(r, p)
    curve = g["graph_a"]["transfer_curve"]
    assert len(curve) >= 50
    # Check a few points satisfy Shockley: ID(mA) = IDSS(mA)*(1-VGS/VP)^2
    for pt in curve[::20]:
        vgs = pt["x"]
        id_ma = pt["y"]
        if vgs <= p.vp:
            assert id_ma == pytest.approx(0.0, abs=1e-6)
        else:
            expected = (p.idss * 1000) * (1 - vgs / p.vp) ** 2
            assert id_ma == pytest.approx(expected, rel=1e-6, abs=1e-6)


def test_self_bias_line_follows_equation():
    p = ee02()
    r = solve_fet(p)
    g = build_graph_data(r, p)
    line = g["graph_a"]["bias_line"]
    assert len(line) >= 2
    # Self-bias: VGS = -ID*RS => ID(mA) = -VGS/RS_ohms * 1000 = -VGS/RS_kohm? RS is 1000 ohms
    # ID (A) = -VGS/RS => ID (mA) = -VGS/RS * 1000
    for pt in line:
        vgs = pt["x"]
        id_ma = pt["y"]
        expected_ma = (-vgs / p.rs) * 1000
        assert id_ma == pytest.approx(expected_ma, rel=1e-6, abs=1e-6)


def test_divider_bias_line_uses_vg():
    p = ee03()
    r = solve_fet(p)
    g = build_graph_data(r, p)
    line = g["graph_a"]["bias_line"]
    # VGS = VG - ID*RS => ID(mA) = (VG - VGS)/RS * 1000
    for pt in line[:: max(1, len(line)//5)]:
        vgs = pt["x"]
        id_ma = pt["y"]
        expected_ma = ((p.vg - vgs) / p.rs) * 1000
        assert id_ma == pytest.approx(expected_ma, rel=1e-6, abs=1e-6)


def test_load_line_endpoints_match_vdd_and_rd_rs():
    p = ee02()
    r = solve_fet(p)
    g = build_graph_data(r, p)
    ll = g["graph_b"]["load_line"]
    # endpoints: (0, VDD/(RD+RS)) and (VDD, 0) in (VDS, ID_mA)
    xs = [pt["x"] for pt in ll]
    ys = [pt["y"] for pt in ll]
    assert min(xs) == pytest.approx(0.0)
    assert max(xs) == pytest.approx(p.vdd)
    # at VDS=0, ID = VDD/(RD+RS)
    id_at_0 = [pt["y"] for pt in ll if abs(pt["x"]) < 1e-9][0]
    assert id_at_0 == pytest.approx((p.vdd / (p.rd + p.rs)) * 1000)
    # at VDS=VDD, ID=0
    id_at_vdd = [pt["y"] for pt in ll if abs(pt["x"] - p.vdd) < 1e-9][0]
    assert id_at_vdd == pytest.approx(0.0)


def test_emos_transfer_curve_follows_square_law():
    p = ee07()
    r = solve_fet(p)
    g = build_graph_data(r, p)
    curve = g["graph_a"]["transfer_curve"]
    for pt in curve[::15]:
        vgs = pt["x"]
        id_ma = pt["y"]
        if vgs <= p.vt:
            assert id_ma == pytest.approx(0.0, abs=1e-6)
        else:
            expected = (p.k * 1000) * (vgs - p.vt) ** 2  # k in A/V^2 -> mA/V^2
            assert id_ma == pytest.approx(expected, rel=1e-6, abs=1e-6)


def test_graph_data_changes_when_params_change():
    p1 = ee02()
    p2 = ee02()
    # change RS
    p2_changed = FetParams(
        device=p2.device, method=p2.method, vdd=p2.vdd, rd=p2.rd,
        rs=1500.0, idss=p2.idss, vp=p2.vp,
    )
    g1 = build_graph_data(solve_fet(p1), p1)
    g2 = build_graph_data(solve_fet(p2_changed), p2_changed)
    assert g1["graph_a"]["q_point"] != g2["graph_a"]["q_point"]
    assert g1["graph_b"]["load_line"] != g2["graph_b"]["load_line"]


def test_cutoff_result_has_no_qpoint():
    p = FetParams(
        device=FetDevice.JFET_N, method=BiasMethod.FIXED,
        vdd=15.0, rd=2000.0, rs=0.0, vg_bias=-5.0, idss=0.008, vp=-4.0,
    )
    r = solve_fet(p)
    g = build_graph_data(r, p)
    assert g["graph_a"]["q_point"] is None
    assert g["graph_b"]["q_point"] is None
    assert g["meta"]["status"] == "MODEL_WARNING"  # cutoff must not be reported as a valid Q-point
    assert g["meta"]["region"] == "cutoff"


def test_non_passing_region_has_warning():
    p = FetParams(
        device=FetDevice.JFET_N, method=BiasMethod.FIXED,
        vdd=15.0, rd=2000.0, rs=0.0, vg_bias=-5.0, idss=0.008, vp=-4.0,
    )
    r = solve_fet(p)
    g = build_graph_data(r, p)
    assert g["meta"]["region_ok"] is False
    assert g["meta"]["warning"]

    # ohmic/non-saturation case also warns
    p2 = FetParams(
        device=FetDevice.JFET_N, method=BiasMethod.SELF,
        vdd=7.0, rd=2000.0, rs=1000.0, idss=0.008, vp=-4.0,
    )
    r2 = solve_fet(p2)
    g2 = build_graph_data(r2, p2)
    assert g2["meta"]["region"] == "ohmic"
    assert g2["meta"]["region_ok"] is False
    assert "saturation" in g2["meta"]["warning"].lower()
