import pytest

from fet.params import BiasMethod, FetDevice, FetParams
from fet.region import ModelStatus, Region, classify_jfet_region


def test_jfet_saturation_region():
    # VDS >= VGS - VP  =>  9 >= -2 - (-4) = 2
    assert classify_jfet_region(vgs=-2.0, vds=9.0, vp=-4.0) == Region.SATURATION


def test_jfet_cutoff_when_vgs_at_or_below_vp():
    assert classify_jfet_region(vgs=-4.0, vds=5.0, vp=-4.0) == Region.CUTOFF
    assert classify_jfet_region(vgs=-5.0, vds=5.0, vp=-4.0) == Region.CUTOFF


def test_jfet_ohmic_when_not_saturated_and_not_cutoff():
    # VGS = -2V (above VP=-4), but VDS = 1V < VGS - VP = 2V
    assert classify_jfet_region(vgs=-2.0, vds=1.0, vp=-4.0) == Region.OHMIC


def test_jfet_cutoff_takes_precedence_over_low_vds():
    # Below pinch-off is cutoff even if VDS is tiny.
    assert classify_jfet_region(vgs=-4.5, vds=0.1, vp=-4.0) == Region.CUTOFF

from fet.region import classify_emos_region


def test_emos_saturation_region():
    # VGS > VT and VDS >= VGS - VT
    assert classify_emos_region(vgs=4.0, vds=7.0, vt=2.0) == Region.SATURATION


def test_emos_cutoff_when_vgs_at_or_below_vt():
    assert classify_emos_region(vgs=2.0, vds=5.0, vt=2.0) == Region.CUTOFF
    assert classify_emos_region(vgs=1.0, vds=5.0, vt=2.0) == Region.CUTOFF


def test_emos_ohmic_when_on_but_vds_too_small():
    # VGS=4 > VT=2 but VDS=1 < VGS-VT=2
    assert classify_emos_region(vgs=4.0, vds=1.0, vt=2.0) == Region.OHMIC
