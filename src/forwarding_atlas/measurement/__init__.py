"""Off-device measurement: isolated namespaces, a software forwarding DUT and its calibration.

**Scope.** Everything here is virtual Ethernet on a single kernel. It is not physical Ethernet
calibration, it is not Raspberry Pi calibration, and software timestamp accuracy measured here must
not be extrapolated to hardware. The narrow purpose is to establish that the measurement framework can
detect a deliberately introduced effect and to quantify its own noise floor before any physical claim
is attempted.
"""

from __future__ import annotations

from .harness import MeasurementHarness, NamespaceLayout, environment
from .sequences import analyze, build_payload, describe, parse_payload

__all__ = [
    "MeasurementHarness",
    "NamespaceLayout",
    "analyze",
    "build_payload",
    "describe",
    "environment",
    "parse_payload",
]
