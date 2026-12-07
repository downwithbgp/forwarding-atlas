"""The measurement apparatus: turns an internal decision into a physical observation.

Separating the device model from the channel model is the point. A device contributes an inherent
latency per regime; the channel adds jitter, capture loss, timestamp quantisation and clock drift. Two
devices with identical behaviour can look different through different channels, and one device can look
like it changed regime when only the channel changed. Neither confusion is possible while the two live
in separate objects with separate parameters.

Nothing here invents a physical calibration. The defaults are idealised; the parameter meanings are
stated so a real calibration can set them.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .observables import Decision, PhysicalObservation


@dataclass(frozen=True, slots=True)
class ChannelConfig:
    """Parameters of the measurement channel. All defaults describe an ideal apparatus."""

    jitter_ns_sigma: float = 0.0
    """Standard deviation of additive timing jitter, in nanoseconds. Host scheduling + timestamp noise."""

    capture_loss_probability: float = 0.0
    """Probability that an observation is simply not recorded, independent of the device."""

    quantisation_ns: int = 1
    """Timestamp resolution. A real apparatus reports times on a grid, not continuously."""

    clock_drift_ppm: float = 0.0
    """Receiver clock error in parts per million; scales measured latency multiplicatively."""

    seed: int = 0
    """Seed for the channel's own generator. Fixed so a measurement is reproducible."""

    def __post_init__(self) -> None:
        if self.quantisation_ns < 1:
            raise ValueError("quantisation_ns must be at least 1")
        if not 0.0 <= self.capture_loss_probability <= 1.0:
            raise ValueError("capture_loss_probability must be in [0, 1]")
        if self.jitter_ns_sigma < 0:
            raise ValueError("jitter_ns_sigma must not be negative")

    def to_dict(self) -> dict[str, float | int]:
        return {
            "jitter_ns_sigma": self.jitter_ns_sigma,
            "capture_loss_probability": self.capture_loss_probability,
            "quantisation_ns": self.quantisation_ns,
            "clock_drift_ppm": self.clock_drift_ppm,
            "seed": self.seed,
        }


class MeasurementChannel:
    """Maps decisions to observations. Holds no knowledge of *why* a decision was made."""

    def __init__(self, config: ChannelConfig | None = None) -> None:
        self.config = config or ChannelConfig()
        self._rng = random.Random(self.config.seed)

    def reset(self) -> None:
        """Reset the channel's generator, so a repeated trial sees the same apparatus noise."""

        self._rng = random.Random(self.config.seed)

    def observe(self, decision: Decision, sequence: int) -> PhysicalObservation:
        """Produce what the apparatus would report for one decision.

        A dropped packet yields ``delivered=False`` with no latency: the apparatus cannot time a packet
        it never saw, and reporting a latency for a loss would be an invention.
        """

        cfg = self.config
        if self._rng.random() < cfg.capture_loss_probability:
            # The apparatus missed it. Indistinguishable, at this layer, from a device drop — which is
            # exactly why a loss measurement needs a separate capture-loss calibration.
            return PhysicalObservation(
                delivered=False,
                egress_port=None,
                payload_tag=decision.payload_tag,
                latency_ns=None,
                sequence=sequence,
            )

        if not decision.delivered:
            return PhysicalObservation(
                delivered=False,
                egress_port=decision.egress_port,
                payload_tag=decision.payload_tag,
                latency_ns=None,
                sequence=sequence,
            )

        latency = decision.inherent_latency_ns
        latency *= 1.0 + cfg.clock_drift_ppm / 1_000_000.0
        if cfg.jitter_ns_sigma:
            # Multiplicative (log-normal) jitter, not additive. Additive jitter clipped at zero
            # manufactures a point mass of "zero-latency" observations, which a mixture model then
            # faithfully reports as a third regime. That is a measurement artefact, not a device
            # property, so the channel must not create it.
            # Jitter is expressed in absolute nanoseconds but applied multiplicatively, so its
            # coefficient of variation is jitter / inherent latency. That ratio is capped: a channel
            # whose CV exceeds 0.5 is not a measurement of anything, and an unbounded CV produces
            # absurd tails that a mixture model then reports as extra regimes.
            scale = min(0.5, cfg.jitter_ns_sigma / max(decision.inherent_latency_ns, 1.0))
            if scale > 1e-9:
                latency *= self._rng.lognormvariate(0.0, scale)
        quantised = int(round(latency / cfg.quantisation_ns)) * cfg.quantisation_ns
        return PhysicalObservation(
            delivered=True,
            egress_port=decision.egress_port,
            payload_tag=decision.payload_tag,
            latency_ns=int(quantised),
            sequence=sequence,
        )

    def to_dict(self) -> dict[str, object]:
        return {"config": self.config.to_dict()}
