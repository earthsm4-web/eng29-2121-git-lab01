"""FET DC bias parameters in SI units (ohms, volts, amperes)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class FetDevice(str, Enum):
    JFET_N = "jfet_n"
    DMOS_N = "dmos_n"
    EMOS_N = "emos_n"

    @property
    def is_n_channel(self) -> bool:
        return self in (FetDevice.JFET_N, FetDevice.DMOS_N, FetDevice.EMOS_N)

    @property
    def uses_shockley(self) -> bool:
        return self in (FetDevice.JFET_N, FetDevice.DMOS_N)

    @property
    def uses_square_law(self) -> bool:
        return self is FetDevice.EMOS_N


class BiasMethod(str, Enum):
    FIXED = "fixed"
    SELF = "self"
    DIVIDER = "divider"
    FEEDBACK = "feedback"


@dataclass(frozen=True)
class FetParams:
    """Validated circuit inputs in SI units for N-channel FET DC bias cases."""

    device: FetDevice
    method: BiasMethod
    vdd: float
    rd: float
    rs: float = 0.0
    rg: float | None = None
    r1: float | None = None
    r2: float | None = None
    vg_bias: float | None = None
    idss: float | None = None
    vp: float | None = None
    vt: float | None = None
    k: float | None = None

    @property
    def vg(self) -> float:
        """Gate voltage from divider (V). Only valid for divider method."""
        if self.r1 is None or self.r2 is None:
            raise ValueError("vg is only defined for divider bias")
        return self.vdd * self.r2 / (self.r1 + self.r2)

    @property
    def rth(self) -> float:
        """Thevenin resistance of gate divider (ohms)."""
        if self.r1 is None or self.r2 is None:
            raise ValueError("rth is only defined for divider bias")
        return self.r1 * self.r2 / (self.r1 + self.r2)
