"""Independent observation environments: device model separated from measurement channel.

Each environment pairs a *device* (which regimes exist, and when each serves a packet) with an
*apparatus* (jitter, capture loss, drift, quantisation). The separation is what makes the interesting
cases expressible:

* **indistinguishable timing** — two regimes whose latency distributions overlap so heavily that no
  amount of observation separates them. The correct scientific answer is that no reliable distinction
  can be made, and the environment declares that as its expectation.
* **apparent regime change from the apparatus alone** — one device whose measured timing shifts because
  the *channel* changed mid-run. A method that reports "two regimes" here is reporting a measurement
  artefact, and the environment expects the inference to be inconclusive rather than confidently wrong.
* **gradual transition** — a ramp with no boundary, expected to avoid a confident two-regime claim.

Latencies are drawn log-normal, which cannot go negative and has the right skew for timing data.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any

from ..oracle_free import ChannelConfig, MeasurementChannel, OracleLabelLog
from ..oracle_free.labels import LabelRecord
from ..oracle_free.observables import Decision
from ..regimes import infer_regimes


@dataclass(frozen=True, slots=True)
class RegimeSpec:
    """One processing regime: a name and its inherent latency distribution."""

    name: str
    median_ns: float
    sigma: float = 0.10

    def sample(self, rng: random.Random) -> float:
        return rng.lognormvariate(math.log(self.median_ns), self.sigma)


@dataclass(frozen=True, slots=True)
class EnvironmentSpec:
    """A device, a script of which regime serves each packet, and an apparatus."""

    id: str
    description: str
    regimes: tuple[RegimeSpec, ...]
    script: str
    packets: int = 120
    channel: ChannelConfig = field(default_factory=ChannelConfig)
    channel_change_at: int | None = None
    """Index at which the *apparatus* configuration changes, with the device unchanged."""
    channel_after: ChannelConfig | None = None
    expected: str = "multiple-regimes"
    note: str = ""
    sequence_seed: int = 0

    def regime_at(self, index: int) -> int:
        """Which regime serves packet ``index``. Deterministic and device-only."""

        count = len(self.regimes)
        if count == 1:
            return 0
        if self.script == "stable":
            return 0
        if self.script == "switch":
            return 0 if index < self.packets // 2 else 1
        if self.script == "alternating":
            return index % count
        if self.script == "blocks":
            block = min(count - 1, index * count // self.packets)
            return block
        if self.script == "ramp":
            # No boundary: the serving regime drifts by resampling between adjacent regimes.
            position = index / max(1, self.packets - 1) * (count - 1)
            low = int(position)
            high = min(count - 1, low + 1)
            fraction = position - low
            return low if fraction < 0.5 else high
        raise ValueError(f"unknown script: {self.script}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "regimes": [{"name": item.name, "median_ns": item.median_ns, "sigma": item.sigma} for item in self.regimes],
            "script": self.script,
            "packets": self.packets,
            "channel": self.channel.to_dict(),
            "channel_change_at": self.channel_change_at,
            "expected": self.expected,
            "note": self.note,
        }


class ScenarioDevice:
    """A device whose regime per packet is fixed by the environment spec."""

    def __init__(self, spec: EnvironmentSpec) -> None:
        self.spec = spec
        self.index = 0
        self._rng = random.Random(spec.sequence_seed)

    def reset(self) -> None:
        self.index = 0
        self._rng = random.Random(self.spec.sequence_seed)

    def decide(self, stimulus: Any) -> Decision | None:
        from ..core import SendPacket

        if not isinstance(stimulus, SendPacket):
            return None
        regime_index = self.spec.regime_at(self.index)
        regime = self.spec.regimes[regime_index]
        latency = regime.sample(self._rng)
        self.index += 1
        return Decision(
            delivered=True,
            egress_port=stimulus.packet.egress_port,
            inherent_latency_ns=latency,
            regime=regime.name,
        )


def _split_channel(spec: EnvironmentSpec) -> tuple[MeasurementChannel, MeasurementChannel | None]:
    before = MeasurementChannel(spec.channel)
    after = None
    if spec.channel_after is not None:
        after = MeasurementChannel(spec.channel_after)
    return before, after


def run_environment(spec: EnvironmentSpec) -> dict[str, Any]:
    """Run one environment and score regime inference against the device's actual regimes."""

    from ..core import Packet, SendPacket

    device = ScenarioDevice(spec)
    labels = OracleLabelLog()
    before, after = _split_channel(spec)
    stimuli = tuple(SendPacket(Packet()) for _ in range(spec.packets))

    latencies: list[float] = []
    for index, stimulus in enumerate(stimuli):
        channel = before
        if spec.channel_change_at is not None and index >= spec.channel_change_at and after is not None:
            channel = after
        decision = device.decide(stimulus)
        assert decision is not None
        labels.append(
            LabelRecord(
                sequence=index,
                delivered=decision.delivered,
                regime=decision.regime,
                egress_port=decision.egress_port,
            )
        )
        observation = channel.observe(decision, index)
        if observation.delivered and observation.latency_ns is not None:
            latencies.append(float(observation.latency_ns))

    inference = infer_regimes(latencies, seed=spec.sequence_seed)
    truth = labels.summary()
    return {
        "environment": spec.id,
        "description": spec.description,
        "expected": spec.expected,
        "note": spec.note,
        "observed": inference.verdict,
        "observed_regime_count": inference.regime_count,
        "matches_expectation": inference.verdict == spec.expected,
        "device_truth": truth,
        "latency_summary": _latency_summary(latencies),
        "inference": inference.to_dict(),
        "channel": spec.channel.to_dict(),
        "channel_change_at": spec.channel_change_at,
    }


def _latency_summary(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0}
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "min": ordered[0],
        "median": ordered[len(ordered) // 2],
        "max": ordered[-1],
    }


def environments() -> tuple[EnvironmentSpec, ...]:
    """The scenario set. Expectations are declared before the run, not after."""

    fast = RegimeSpec("regime-0", 1_000.0)
    slow = RegimeSpec("regime-1", 6_000.0)
    close_a = RegimeSpec("regime-0", 2_000.0)
    close_b = RegimeSpec("regime-1", 2_400.0)

    return (
        EnvironmentSpec(
            id="clean-two-regime",
            description="Two well-separated regimes, ideal apparatus",
            regimes=(fast, slow),
            script="switch",
            expected="multiple-regimes",
            note="the easy case: a positive control for the method",
        ),
        EnvironmentSpec(
            id="stable-single-regime",
            description="One regime, ideal apparatus",
            regimes=(fast,),
            script="stable",
            expected="one-regime",
            note="a negative control: no structure to find",
        ),
        EnvironmentSpec(
            id="overlapping-regimes",
            description="Two regimes whose distributions overlap almost entirely",
            regimes=(close_a, close_b),
            script="switch",
            channel=ChannelConfig(jitter_ns_sigma=900.0, seed=3),
            expected="inconclusive",
            note="the correct answer is that no reliable distinction can be made",
        ),
        EnvironmentSpec(
            id="indistinguishable-timing",
            description="Two distinct regimes with deliberately identical timing distributions",
            regimes=(RegimeSpec("regime-0", 3_000.0), RegimeSpec("regime-1", 3_000.0)),
            script="switch",
            expected="inconclusive",
            note="distinct mechanisms, identical observables: no timing method can separate them",
        ),
        EnvironmentSpec(
            id="apparatus-change-only",
            description="One device regime; the measurement channel changes mid-run",
            regimes=(fast,),
            script="stable",
            channel=ChannelConfig(quantisation_ns=1, seed=1),
            channel_change_at=60,
            channel_after=ChannelConfig(jitter_ns_sigma=400.0, clock_drift_ppm=800, seed=1),
            expected="inconclusive",
            note="an apparent change produced entirely by the apparatus; a confident two-regime answer is wrong",
        ),
        EnvironmentSpec(
            id="gradual-transition",
            description="Latency drifts gradually with no boundary",
            regimes=(fast, slow),
            script="ramp",
            channel=ChannelConfig(jitter_ns_sigma=200.0, seed=5),
            expected="inconclusive",
            note="no regime boundary exists; a confident count would be an artefact of the method",
        ),
        EnvironmentSpec(
            id="capture-loss",
            description="Clean two-regime device with 20% capture loss",
            regimes=(fast, slow),
            script="switch",
            channel=ChannelConfig(capture_loss_probability=0.2, seed=9),
            expected="multiple-regimes",
            note="loss removes observations but must not create structure",
        ),
        EnvironmentSpec(
            id="hostile-jitter",
            description="Well-separated regimes under heavy host scheduling jitter",
            regimes=(RegimeSpec("regime-0", 1_000.0), RegimeSpec("regime-1", 9_000.0)),
            script="switch",
            channel=ChannelConfig(jitter_ns_sigma=1_500.0, seed=11),
            expected="multiple-regimes",
            note="separation survives jitter when the true gap is large",
        ),
        EnvironmentSpec(
            id="clock-drift",
            description="Clean two-regime device with 2000 ppm clock drift",
            regimes=(fast, slow),
            script="switch",
            channel=ChannelConfig(clock_drift_ppm=2_000, seed=13),
            expected="multiple-regimes",
            note="drift scales both groups and preserves their ordering",
        ),
        EnvironmentSpec(
            id="interleaved-regimes",
            description="Three regimes interleaved packet-by-packet",
            regimes=(
                RegimeSpec("regime-0", 800.0),
                RegimeSpec("regime-1", 3_500.0),
                RegimeSpec("regime-2", 12_000.0),
            ),
            script="alternating",
            expected="inconclusive",
            note=(
                "change-point detection assumes contiguous segments and cannot see interleaved "
                "structure; disagreement with the mixture method is the expected and honest outcome"
            ),
        ),
        EnvironmentSpec(
            id="three-regimes",
            description="Three separated regimes",
            regimes=(
                RegimeSpec("regime-0", 800.0),
                RegimeSpec("regime-1", 3_500.0),
                RegimeSpec("regime-2", 12_000.0),
            ),
            script="blocks",
            expected="multiple-regimes",
            note="the method must not assume two",
        ),
    )


def run_all() -> list[dict[str, Any]]:
    """Evaluate every environment against its declared expectation."""

    return [run_environment(spec) for spec in environments()]


def summary() -> dict[str, Any]:
    rows = run_all()
    return {
        "environments": len(rows),
        "matches": sum(1 for row in rows if row["matches_expectation"]),
        "mismatches": [row["environment"] for row in rows if not row["matches_expectation"]],
        "rows": [
            {
                "environment": row["environment"],
                "expected": row["expected"],
                "observed": row["observed"],
                "matches": row["matches_expectation"],
            }
            for row in rows
        ],
    }


if __name__ == "__main__":  # pragma: no cover
    import json

    print(json.dumps(summary(), indent=2))
