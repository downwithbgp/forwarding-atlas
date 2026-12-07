"""The oracle-free observer contract handed to inference.

The contract is deliberately two callables. Nothing else is exposed, because everything else is a way
to reach the device, the channel parameters or the label log:

* :func:`oracle_free_observer` captures the device's ``decide`` and the channel's ``observe`` closures;
* the returned object stores only ``reset`` and ``execute_sequence``;
* the label log is written by the renderer and is **not** referenced by the observer's dictionary.

A test asserts the field set, so adding a reference to the device or the log later is a test failure
rather than a silent leak.

The observer reports one :class:`PhysicalObservation` per *packet* stimulus. Time advances, offload
transitions and flushes produce no packet and therefore no observation; the learner still knows it
issued them, because it chose the stimulus sequence.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from ..core import SendPacket, StimulusSequence
from .channel import MeasurementChannel
from .labels import LabelRecord, OracleLabelLog
from .observables import Decision, PhysicalObservation, PhysicalTrace


@runtime_checkable
class PhysicalDevice(Protocol):
    """A device that exposes an internal decision plus a reset. Not an observation interface."""

    def reset(self) -> None: ...

    def decide(self, stimulus: Any) -> Decision | None: ...


@dataclass(frozen=True, slots=True)
class OracleFreeObserver:
    """Exactly two callables. This is the entire surface inference is allowed to touch."""

    reset: Callable[[], None]
    execute_sequence: Callable[[StimulusSequence], PhysicalTrace]

    def to_dict(self) -> dict[str, Any]:
        return {"surface": ["reset", "execute_sequence"]}


@runtime_checkable
class OracleFreeProtocol(Protocol):
    def reset(self) -> None: ...

    def execute_sequence(self, stimuli: StimulusSequence) -> PhysicalTrace: ...


def oracle_free_observer(
    device: PhysicalDevice,
    channel: MeasurementChannel,
    labels: OracleLabelLog | None = None,
) -> OracleFreeObserver:
    """Build the inference-facing observer.

    ``labels`` is optional and write-only from here: if supplied, the renderer appends one record per
    *packet* stimulus. The observer never reads it, and it is not captured in the returned object's
    dictionary — only the closures below touch it, and they only append.
    """

    sequence = 0

    def reset() -> None:
        nonlocal sequence
        sequence = 0
        device.reset()
        channel.reset()

    def execute_sequence(stimuli: StimulusSequence) -> PhysicalTrace:
        nonlocal sequence
        observations: list[PhysicalObservation] = []
        for stimulus in stimuli:
            decision = device.decide(stimulus)
            if not isinstance(stimulus, SendPacket) or decision is None:
                # Control operations are not observable. A device that returns ``None`` for a packet is
                # treating it as unobservable, which is legitimate but recorded as a loss of visibility
                # rather than as a delivery.
                continue
            if labels is not None:
                labels.append(
                    LabelRecord(
                        sequence=sequence,
                        delivered=decision.delivered,
                        regime=decision.regime,
                        egress_port=decision.egress_port,
                    )
                )
            observations.append(channel.observe(decision, sequence))
            sequence += 1
        return PhysicalTrace(observations=tuple(observations), stimuli_applied=len(stimuli))

    return OracleFreeObserver(reset=reset, execute_sequence=execute_sequence)
