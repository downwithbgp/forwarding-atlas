"""The observation alphabet, and the internal decision that must never reach the learner.

Two types with a deliberate asymmetry:

``Decision``
    What the *device* internally decided, including which processing regime served the packet. This is
    apparatus-internal and never handed to inference. It is the same information Phase II-A exposed as
    an oracle label.

``PhysicalObservation``
    What the *apparatus* can report. It has no path-class field of any kind. Adding one later would
    reintroduce the defect this module exists to remove, so the type is frozen and the field list is
    asserted by a test.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Decision:
    """A device's internal decision for one stimulus. **Not** part of any observation channel."""

    delivered: bool
    egress_port: int | None
    inherent_latency_ns: float
    regime: str
    """Internal regime key, for example the name of a processing path. Quarantined."""
    payload_tag: str = "default"

    def to_dict(self) -> dict[str, Any]:
        """Only for logging in the *evaluation* channel. Never serialised into an observation."""

        return {
            "delivered": self.delivered,
            "egress_port": self.egress_port,
            "inherent_latency_ns": self.inherent_latency_ns,
            "regime": self.regime,
            "payload_tag": self.payload_tag,
        }


@dataclass(frozen=True, slots=True)
class PhysicalObservation:
    """One observation as a measurement apparatus would report it.

    The field set is the entire observable alphabet. There is deliberately no ``outcome``,
    ``path_class``, ``accelerated`` or ``regime`` field: a physical apparatus cannot observe those.
    """

    delivered: bool
    egress_port: int | None
    payload_tag: str
    latency_ns: int | None
    """Measured one-way latency, quantised by the channel. ``None`` when nothing was observed."""
    sequence: int = 0

    @property
    def lost(self) -> bool:
        return not self.delivered

    def to_dict(self) -> dict[str, Any]:
        return {
            "delivered": self.delivered,
            "egress_port": self.egress_port,
            "payload_tag": self.payload_tag,
            "latency_ns": self.latency_ns,
            "sequence": self.sequence,
        }


@dataclass(frozen=True, slots=True)
class PhysicalTrace:
    """The observation sequence for one intervention, plus the offered load that produced it."""

    observations: tuple[PhysicalObservation, ...]
    stimuli_applied: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "observations": [item.to_dict() for item in self.observations],
            "stimuli_applied": self.stimuli_applied,
        }

    @property
    def delivered_latencies(self) -> tuple[int, ...]:
        return tuple(item.latency_ns for item in self.observations if item.delivered and item.latency_ns is not None)

    @property
    def lost_count(self) -> int:
        return sum(1 for item in self.observations if item.lost)
