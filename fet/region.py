"""Operating-region and model-status classification for FET DC bias."""

from __future__ import annotations

from enum import Enum


class Region(str, Enum):
    CUTOFF = "cutoff"
    OHMIC = "ohmic"          # triode / non-saturation (Shockley/square-law saturation assumption not valid)
    SATURATION = "saturation"
    INVALID = "invalid"

    @property
    def label(self) -> str:
        return self.value.capitalize()


class ModelStatus(str, Enum):
    MODEL_VALID = "MODEL_VALID"
    MODEL_WARNING = "MODEL_WARNING"
    MODEL_INVALID = "MODEL_INVALID"


def classify_jfet_region(vgs: float, vds: float, vp: float) -> Region:
    """Classify N-channel JFET/d-MOSFET region using Shockley saturation boundary.

    vp is VGS(off) (negative for N-channel). Saturation (pinch-off) when
    VGS > VP and VDS >= VGS - VP. Cutoff when VGS <= VP.
    """
    if vgs <= vp:
        return Region.CUTOFF
    if vds < (vgs - vp):
        return Region.OHMIC
    return Region.SATURATION


def classify_emos_region(vgs: float, vds: float, vt: float) -> Region:
    """Classify N-channel enhancement MOSFET region.

    Cutoff when VGS <= VT. Saturation when VGS > VT and VDS >= VGS - VT.
    Ohmic/triode when on but VDS is too small for saturation.
    """
    if vgs <= vt:
        return Region.CUTOFF
    if vds < (vgs - vt):
        return Region.OHMIC
    return Region.SATURATION
