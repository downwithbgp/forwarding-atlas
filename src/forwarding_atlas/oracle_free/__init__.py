"""Oracle-free observation: what a physical apparatus can actually report.

The Phase II-A learner was handed the device's own verdict — ``forwarded_hardware`` or
``forwarded_software`` — as an *outcome*. That is not an observation; it is the answer. A physical
experimenter sees a packet leave, or not; on which port; carrying what; when. Whether that path was
"hardware" is the thing being inferred, never something the apparatus reports.

This package therefore defines three things and keeps them strictly apart:

* :class:`~.observables.PhysicalObservation` — the observation alphabet. It has **no field for a path
  class**. Not a blank one, not an optional one: the type cannot carry the label, so no code path can
  leak it by accident.
* :class:`~.channel.MeasurementChannel` — the apparatus. It turns a device's internal decision plus
  its inherent latency into what a measurement can report: jittered timings, occasional capture loss,
  quantised timestamps, clock drift.
* :func:`~.observer.oracle_free_observer` — the contract handed to inference. It holds two closures
  and nothing else.

Labels still exist, because evaluation needs them. They live in
:class:`~.labels.OracleLabelLog`, a separate object that the observer never references and that only
an evaluator receives.
"""

from __future__ import annotations

from .channel import ChannelConfig, MeasurementChannel
from .labels import OracleLabelLog
from .observables import Decision, PhysicalObservation, PhysicalTrace
from .observer import OracleFreeObserver, OracleFreeProtocol, oracle_free_observer

__all__ = [
    "ChannelConfig",
    "Decision",
    "MeasurementChannel",
    "OracleFreeObserver",
    "OracleFreeProtocol",
    "OracleLabelLog",
    "PhysicalObservation",
    "PhysicalTrace",
    "oracle_free_observer",
]
