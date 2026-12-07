"""Architectural attribution controls: performance, latent state, and mechanism are different claims.

The Phase II-B inference stack groups timings. A grouping is not a forwarding path, and a forwarding
path is not a physical component. This module makes that hierarchy explicit and tests whether the
evidence at hand can support each level:

``PERFORMANCE``
    What the apparatus observed: delivered or not, on which port, when. A statement about measured
    behaviour under a stated workload. Never about a mechanism.

``LATENT_STATE``
    A statistically distinguishable behavioural grouping, attributed to the device only when the
    apparatus was controlled and a validated structural analysis was performed. A claim about discrete
    states additionally needs the transition shape to have been tested, because a gradual transition
    can be approximated by a piecewise-constant model.

``ARCHITECTURE``
    A forwarding path, or a physical component. Passive timing cannot license either: different
    architectures can produce identical observations. A forwarding-path claim needs a discriminating
    intervention and elimination of competing explanations; a physical-component claim additionally
    needs component-isolating evidence, because a path is not a part.

The controls below are synthetic. They demonstrate the licensing logic and the observational
equivalences it is meant to police; they are not physical findings. Every control that cannot
distinguish its candidate architectures records that ambiguity rather than resolving it by assumption.
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import Any

from ..oracle_free import ChannelConfig, MeasurementChannel
from ..oracle_free.observables import Decision
from ..regimes import infer_regimes, permutation_separation

# ---------------------------------------------------------------------------
# Claim levels and the evidence that licenses them.


class ClaimLevel(int, Enum):
    """The three levels, ordered by what they assert about the world."""

    PERFORMANCE = 1
    LATENT_STATE = 2
    ARCHITECTURE = 3


class ClaimKind(StrEnum):
    """Specific claims an evaluator might want to make from observations."""

    PERFORMANCE_DESCRIPTION = "performance-description"
    STATISTICAL_VARIATION = "statistical-variation"
    DISCRETE_STATES = "discrete-states"
    FORWARDING_PATH = "forwarding-path"
    PHYSICAL_COMPONENT = "physical-component"

    @property
    def level(self) -> ClaimLevel:
        return _CLAIM_LEVELS[self]


_CLAIM_LEVELS: dict[ClaimKind, ClaimLevel] = {
    ClaimKind.PERFORMANCE_DESCRIPTION: ClaimLevel.PERFORMANCE,
    ClaimKind.STATISTICAL_VARIATION: ClaimLevel.LATENT_STATE,
    ClaimKind.DISCRETE_STATES: ClaimLevel.LATENT_STATE,
    ClaimKind.FORWARDING_PATH: ClaimLevel.ARCHITECTURE,
    ClaimKind.PHYSICAL_COMPONENT: ClaimLevel.ARCHITECTURE,
}


@dataclass(frozen=True, slots=True)
class AttributionEvidence:
    """What the evaluation actually established. Defaults describe a bare performance measurement."""

    controlled_apparatus: bool = True
    """The measurement channel was calibrated and did not change during the observations."""

    structural_analysis: bool = False
    """A validated method analysed the series for statistically distinguishable groups."""

    transition_shape_checked: bool = False
    """Discrete versus gradual transition was tested, not assumed."""

    discriminating_intervention: bool = False
    """At least one intervention separated the candidate architectures."""

    alternatives_eliminated: bool = False
    """Competing architectures were enumerated and none explains the intervention results."""

    component_isolated: bool = False
    """Evidence isolates a physical component, not merely a behavioural path."""

    def to_dict(self) -> dict[str, bool]:
        return {
            "controlled_apparatus": self.controlled_apparatus,
            "structural_analysis": self.structural_analysis,
            "transition_shape_checked": self.transition_shape_checked,
            "discriminating_intervention": self.discriminating_intervention,
            "alternatives_eliminated": self.alternatives_eliminated,
            "component_isolated": self.component_isolated,
        }


@dataclass(frozen=True, slots=True)
class ClaimAssessment:
    kind: ClaimKind
    level: ClaimLevel
    licensed: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "level": self.level.name.lower(),
            "licensed": self.licensed,
            "reason": self.reason,
        }


def assess(kind: ClaimKind, evidence: AttributionEvidence) -> ClaimAssessment:
    """Decide whether ``evidence`` licenses ``kind``, and say why not when it does not.

    The gates are deliberately conjunctive. A single missing prerequisite refuses the claim rather
    than lowering it to prose: "a regime was found, but the apparatus changed" is a performance
    observation, not a device-state finding.
    """

    level = kind.level

    if kind is ClaimKind.PERFORMANCE_DESCRIPTION:
        return ClaimAssessment(kind, level, True, "directly observed under the stated workload")

    if not evidence.controlled_apparatus:
        return ClaimAssessment(
            kind,
            level,
            False,
            "the apparatus was uncalibrated or changed during the run; the variation is a "
            "performance observation and cannot be attributed to the device",
        )
    if not evidence.structural_analysis:
        return ClaimAssessment(kind, level, False, "no validated structural analysis was performed")

    if kind is ClaimKind.STATISTICAL_VARIATION:
        return ClaimAssessment(
            kind, level, True, "statistically distinguishable variation under a controlled apparatus"
        )

    if kind is ClaimKind.DISCRETE_STATES:
        if not evidence.transition_shape_checked:
            return ClaimAssessment(
                kind,
                level,
                False,
                "transition shape was not tested; a piecewise-constant model can approximate a gradual "
                "transition and report it as a discrete state",
            )
        return ClaimAssessment(kind, level, True, "discrete transition established under a controlled apparatus")

    if not evidence.discriminating_intervention:
        return ClaimAssessment(
            kind,
            level,
            False,
            "passive timing cannot separate architectures that produce identical observations; "
            "a discriminating intervention is required",
        )
    if not evidence.alternatives_eliminated:
        return ClaimAssessment(
            kind,
            level,
            False,
            "competing architectures were not enumerated and eliminated; one surviving alternative "
            "is enough to block attribution",
        )

    if kind is ClaimKind.FORWARDING_PATH:
        return ClaimAssessment(
            kind,
            level,
            True,
            "an intervention separated the candidate architectures and alternatives were eliminated",
        )

    if not evidence.component_isolated:
        return ClaimAssessment(
            kind,
            level,
            False,
            "a forwarding path is not a physical component; component attribution needs "
            "evidence that isolates the part, not only the behaviour",
        )
    return ClaimAssessment(kind, level, True, "component-isolating evidence is present")


def ceiling(evidence: AttributionEvidence) -> ClaimLevel:
    """The highest claim level licensed by ``evidence``."""

    if assess(ClaimKind.FORWARDING_PATH, evidence).licensed:
        return ClaimLevel.ARCHITECTURE
    if assess(ClaimKind.STATISTICAL_VARIATION, evidence).licensed:
        return ClaimLevel.LATENT_STATE
    return ClaimLevel.PERFORMANCE


# ---------------------------------------------------------------------------
# Shared sampling helpers.


def _sample(median_ns: float, sigma: float, rng: random.Random) -> float:
    return rng.lognormvariate(math.log(median_ns), sigma)


def _observe(median_ns: float, sigma: float, rng: random.Random, sequence: int, channel: MeasurementChannel) -> float:
    decision = Decision(
        delivered=True,
        egress_port=0,
        inherent_latency_ns=_sample(median_ns, sigma, rng),
        regime="internal",
    )
    observation = channel.observe(decision, sequence)
    assert observation.latency_ns is not None
    return float(observation.latency_ns)


# ---------------------------------------------------------------------------
# Controls.


@dataclass(frozen=True, slots=True)
class ControlOutcome:
    """One attribution control, with its declared expectation and the assessed claim."""

    control: str
    description: str
    architectures: tuple[str, str]
    observations_identical: bool | None
    observed_verdict: str
    observed_regime_count: int | None
    best_architecture_accuracy: float | None
    evidence: AttributionEvidence
    tempted_claim: ClaimKind
    note: str

    @property
    def controlled_apparatus(self) -> bool:
        return self.evidence.controlled_apparatus

    @property
    def tempted_claim_licensed(self) -> bool:
        return assess(self.tempted_claim, self.evidence).licensed

    @property
    def ambiguity_preserved(self) -> bool:
        """True when the control's whole point is that the interface cannot decide."""

        return not self.tempted_claim_licensed

    def to_dict(self) -> dict[str, Any]:
        return {
            "control": self.control,
            "description": self.description,
            "architectures": list(self.architectures),
            "observations_identical": self.observations_identical,
            "observed_verdict": self.observed_verdict,
            "observed_regime_count": self.observed_regime_count,
            "best_architecture_accuracy": self.best_architecture_accuracy,
            "evidence": self.evidence.to_dict(),
            "tempted_claim": self.tempted_claim.value,
            "tempted_claim_level": self.tempted_claim.level.name.lower(),
            "tempted_claim_licensed": self.tempted_claim_licensed,
            "ambiguity_preserved": self.ambiguity_preserved,
            "note": self.note,
        }


def identical_observations_control(packets: int = 120, seed: int = 0) -> ControlOutcome:
    """Two architectures, one observable trace.

    A single-path device and a two-path device whose paths have identical latency behaviour emit exactly
    the same observations. No amount of passive timing separates them; only a mechanism-sensitive
    intervention could. The control records the trace equality as the finding.
    """

    rng = random.Random(seed)
    trace = [round(_sample(3_000.0, 0.10, rng), 6) for _ in range(packets)]
    single_path = list(trace)
    dual_path = list(trace)
    inference = infer_regimes(trace)
    return ControlOutcome(
        control="identical-observations",
        description="A single-path and a dual-path architecture with identical latency behaviour",
        architectures=("single-path", "dual-path"),
        observations_identical=single_path == dual_path,
        observed_verdict=inference.verdict,
        observed_regime_count=inference.regime_count,
        best_architecture_accuracy=None,
        evidence=AttributionEvidence(
            controlled_apparatus=True,
            structural_analysis=True,
            transition_shape_checked=True,
        ),
        tempted_claim=ClaimKind.FORWARDING_PATH,
        note=(
            "the traces are identical by construction; the two-path architecture is invisible to every "
            "passive observation in this interface, so the architecture claim is refused rather than guessed"
        ),
    )


def one_architecture_multiple_regimes_control(
    packets_cold: int = 40, packets_warm: int = 80, seed: int = 2
) -> ControlOutcome:
    """One architecture, two statistical regimes.

    A cache that starts cold and becomes warm produces a slow group followed by a fast group. The
    inference correctly finds two regimes. Nothing about that count implies two hardware paths: the
    regimes are two *states of one mechanism*.
    """

    rng = random.Random(seed)
    trace = [_sample(5_000.0, 0.08, rng) for _ in range(packets_cold)]
    trace += [_sample(1_000.0, 0.08, rng) for _ in range(packets_warm)]
    inference = infer_regimes(trace, seed=seed)
    return ControlOutcome(
        control="one-architecture-multiple-regimes",
        description="A single caching architecture observed cold and warm",
        architectures=("single-cache-architecture", "single-cache-architecture"),
        observations_identical=None,
        observed_verdict=inference.verdict,
        observed_regime_count=inference.regime_count,
        best_architecture_accuracy=None,
        evidence=AttributionEvidence(
            controlled_apparatus=True,
            structural_analysis=True,
            transition_shape_checked=True,
        ),
        tempted_claim=ClaimKind.FORWARDING_PATH,
        note=(
            "one mechanism, two statistical states; a regime count of two licenses a latent-state claim "
            "and says nothing about how many forwarding paths exist"
        ),
    )


def overlapping_architectures_control(packets: int = 120, seed: int = 7) -> ControlOutcome:
    """Two architectures whose per-packet timing distributions overlap almost entirely.

    The architectures differ by 20 ns at a 20% coefficient of variation. A nearest-mean classifier on a
    single packet is close to chance, and the sample means at 120 packets are not separable either. The
    control quantifies the ambiguity instead of choosing the more flattering label.
    """

    rng_a = random.Random(seed)
    rng_b = random.Random(seed + 1)
    software = [_sample(3_000.0, 0.20, rng_a) for _ in range(packets)]
    dedicated = [_sample(3_020.0, 0.20, rng_b) for _ in range(packets)]
    threshold = 3_010.0
    correct = sum(1 for value in software if value < threshold) + sum(1 for value in dedicated if value >= threshold)
    accuracy = correct / (2 * packets)
    separation = permutation_separation(software, dedicated, seed=seed)
    verdicts = {
        "software-path": infer_regimes(software, seed=seed),
        "dedicated-path": infer_regimes(dedicated, seed=seed + 1),
    }
    verdict_names = {name: result.verdict for name, result in verdicts.items()}
    any_multiple = any(result.regime_count is not None and result.regime_count > 1 for result in verdicts.values())
    observed = "multiple-regimes" if any_multiple else "inconclusive"
    return ControlOutcome(
        control="overlapping-architectures",
        description="Two architectures differing by a per-packet effect smaller than their overlap",
        architectures=("software-path", "dedicated-path"),
        observations_identical=False,
        observed_verdict=observed,
        observed_regime_count=None,
        best_architecture_accuracy=accuracy,
        evidence=AttributionEvidence(
            controlled_apparatus=True,
            structural_analysis=True,
            transition_shape_checked=True,
        ),
        tempted_claim=ClaimKind.FORWARDING_PATH,
        note=(
            f"nearest-mean accuracy {accuracy:.3f} at chance 0.5; sample-mean permutation p="
            f"{separation['p_value']:.3f}; per-device verdicts {verdict_names}. The architectures are "
            "different by construction and the interface cannot say which produced a packet"
        ),
    )


def apparatus_change_control(packets: int = 120, drift_ppm: float = 200_000.0, seed: int = 1) -> ControlOutcome:
    """One device regime; the measurement channel changes mid-run.

    A 20% clock-drift step, with no device change at all, is enough to make the structural methods
    report two regimes. This is the false-positive case the attribution policy must catch: the observed
    variation is real, but it belongs to the apparatus. The licensed claim is a performance
    observation, not a latent device state.
    """

    rng = random.Random(seed)
    before = MeasurementChannel(ChannelConfig(quantisation_ns=1, seed=seed))
    after = MeasurementChannel(ChannelConfig(clock_drift_ppm=drift_ppm, quantisation_ns=1, seed=seed))
    trace: list[float] = []
    for index in range(packets):
        channel = before if index < packets // 2 else after
        trace.append(_observe(3_000.0, 0.05, rng, index, channel))
    inference = infer_regimes(trace, seed=seed)
    return ControlOutcome(
        control="apparatus-change",
        description="One device regime with a 20% clock-drift step in the apparatus at mid-run",
        architectures=("single-regime-device", "single-regime-device"),
        observations_identical=None,
        observed_verdict=inference.verdict,
        observed_regime_count=inference.regime_count,
        best_architecture_accuracy=None,
        evidence=AttributionEvidence(
            controlled_apparatus=False,
            structural_analysis=True,
            transition_shape_checked=True,
        ),
        tempted_claim=ClaimKind.DISCRETE_STATES,
        note=(
            "the structural method reports two regimes although the device never changed; the policy "
            "refuses the device-state claim because the apparatus moved, not the device"
        ),
    )


def gradual_transition_control(seed: int = 5) -> ControlOutcome:
    """A monotone ramp with no boundary, reported as two regimes by the committed method.

    This reuses the exact environment committed in p2b_05, where `gradual-transition` was expected to
    be inconclusive and came back `multiple-regimes`. The failure is preserved as a control: even when
    the method asserts a partition, a discreteness claim is not licensed until the transition shape has
    been tested, which the committed method does not do.
    """

    from .environments import environments, run_environment

    spec = next(item for item in environments() if item.id == "gradual-transition")
    row = run_environment(spec)
    return ControlOutcome(
        control="gradual-transition",
        description="A gradual latency ramp with no regime boundary",
        architectures=("one-device", "one-device"),
        observations_identical=None,
        observed_verdict=row["observed"],
        observed_regime_count=row["observed_regime_count"],
        best_architecture_accuracy=None,
        evidence=AttributionEvidence(
            controlled_apparatus=True,
            structural_analysis=True,
            transition_shape_checked=False,
        ),
        tempted_claim=ClaimKind.DISCRETE_STATES,
        note=(
            "the method's two-regime answer is preserved as a known failure; without a transition-shape "
            "test the policy refuses to read it as evidence of discrete internal states"
        ),
    )


def controls() -> tuple[ControlOutcome, ...]:
    return (
        identical_observations_control(),
        one_architecture_multiple_regimes_control(),
        overlapping_architectures_control(),
        apparatus_change_control(),
        gradual_transition_control(),
    )


# ---------------------------------------------------------------------------
# Interventions: what could, in principle, separate the candidates.


@dataclass(frozen=True, slots=True)
class ProbeResult:
    """One intervention probe and what it licenses afterwards."""

    probe: str
    description: str
    architectures: tuple[str, str]
    baseline_identical: bool
    separated: bool
    p_value: float
    effect_ratio: float
    forwarding_path_licensed: bool
    physical_component_licensed: bool
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "probe": self.probe,
            "description": self.description,
            "architectures": list(self.architectures),
            "baseline_identical": self.baseline_identical,
            "separated": self.separated,
            "p_value": self.p_value,
            "effect_ratio": self.effect_ratio,
            "forwarding_path_licensed": self.forwarding_path_licensed,
            "physical_component_licensed": self.physical_component_licensed,
            "note": self.note,
        }


def _post_intervention_evidence(separated: bool) -> AttributionEvidence:
    """Evidence after an intervention. Alternatives are the two modelled candidates only."""

    return AttributionEvidence(
        controlled_apparatus=True,
        structural_analysis=True,
        transition_shape_checked=True,
        discriminating_intervention=separated,
        alternatives_eliminated=separated,
        component_isolated=False,
    )


def cache_priming_probe(trials: int = 20, seed: int = 5) -> ProbeResult:
    """Prime a flow, then measure it. A cache changes; a stateless path does not.

    Before the intervention both architectures answer the first packet of a flow in 5 µs. After five
    primed packets the cache serves in 1 µs while the stateless architecture still takes 5 µs. This is a
    mechanism-sensitive intervention: it changes the state the candidate mechanisms react to.
    """

    def probe_latencies(stateful: bool) -> list[float]:
        values: list[float] = []
        for trial in range(trials):
            rng = random.Random(seed * 1_000 + trial)
            _sample(5_000.0, 0.05, rng)  # first packet of the flow: both are slow
            for _ in range(5):
                _sample(1_000.0 if stateful else 5_000.0, 0.05, rng)
            values.append(_sample(1_000.0 if stateful else 5_000.0, 0.05, rng))
        return values

    baseline_cache = [_sample(5_000.0, 0.05, random.Random(seed * 1_000 + trial)) for trial in range(trials)]
    baseline_stateless = [_sample(5_000.0, 0.05, random.Random(seed * 1_000 + trial)) for trial in range(trials)]
    cache = probe_latencies(True)
    stateless = probe_latencies(False)
    result = permutation_separation(cache, stateless, seed=seed)
    effect = statistics.median(stateless) / statistics.median(cache)
    return ProbeResult(
        probe="cache-priming",
        description="Prime a flow with five packets, then measure the sixth",
        architectures=("stateful-cache", "stateless-path"),
        baseline_identical=baseline_cache == baseline_stateless,
        separated=bool(result["separated"]),
        p_value=float(result["p_value"]),
        effect_ratio=effect,
        forwarding_path_licensed=assess(
            ClaimKind.FORWARDING_PATH, _post_intervention_evidence(bool(result["separated"]))
        ).licensed,
        physical_component_licensed=assess(
            ClaimKind.PHYSICAL_COMPONENT, _post_intervention_evidence(bool(result["separated"]))
        ).licensed,
        note=(
            "the first-packet behaviour is identical; repetition is the intervention that separates the "
            "candidates, and it licenses a forwarding-path claim for these two alternatives only"
        ),
    )


def burst_sharing_probe(trials: int = 20, burst: int = 8, seed: int = 7) -> ProbeResult:
    """Send a burst. A shared engine queues; independent engines do not.

    A single packet costs 1 µs on both architectures, so baseline observations are identical. Under an
    eight-packet burst the shared engine's later packets slow down while the independent architecture
    stays at 1 µs. Load is the intervention.
    """

    def burst_end_latency(shared: bool) -> list[float]:
        values: list[float] = []
        for trial in range(trials):
            rng = random.Random(seed * 1_000 + trial)
            latencies = [
                _sample(1_000.0 * (1.0 + 0.35 * index if shared else 1.0), 0.05, rng) for index in range(burst)
            ]
            values.append(statistics.median(latencies[burst // 2 :]))
        return values

    baseline_shared = [_sample(1_000.0, 0.05, random.Random(seed * 1_000 + trial)) for trial in range(trials)]
    baseline_independent = [_sample(1_000.0, 0.05, random.Random(seed * 1_000 + trial)) for trial in range(trials)]
    shared = burst_end_latency(True)
    independent = burst_end_latency(False)
    result = permutation_separation(shared, independent, seed=seed)
    return ProbeResult(
        probe="burst-sharing",
        description="Measure the second half of an eight-packet burst",
        architectures=("shared-engine", "independent-engines"),
        baseline_identical=baseline_shared == baseline_independent,
        separated=bool(result["separated"]),
        p_value=float(result["p_value"]),
        effect_ratio=statistics.median(shared) / statistics.median(independent),
        forwarding_path_licensed=assess(
            ClaimKind.FORWARDING_PATH, _post_intervention_evidence(bool(result["separated"]))
        ).licensed,
        physical_component_licensed=assess(
            ClaimKind.PHYSICAL_COMPONENT, _post_intervention_evidence(bool(result["separated"]))
        ).licensed,
        note=(
            "baseline single-packet timing is identical by construction; a burst reveals a shared "
            "queue that passive single-packet timing cannot see"
        ),
    )


def reset_negative_probe(trials: int = 20, seed: int = 11) -> ProbeResult:
    """Reset two identical stateless architectures. Nothing changes, and the gate refuses the claim.

    This is the negative control for interventions: running a probe is not evidence. Two stateless
    architectures with the same latency law remain indistinguishable after a reset, and the policy
    correctly declines to attribute either one.
    """

    left = [_sample(3_000.0, 0.10, random.Random(seed * 1_000 + trial)) for trial in range(trials)]
    right = [_sample(3_000.0, 0.10, random.Random(seed * 1_000 + trial)) for trial in range(trials)]
    result = permutation_separation(left, right, seed=seed)
    evidence = _post_intervention_evidence(bool(result["separated"]))
    return ProbeResult(
        probe="reset-negative",
        description="Reset and re-measure two identical stateless architectures",
        architectures=("stateless-a", "stateless-b"),
        baseline_identical=left == right,
        separated=bool(result["separated"]),
        p_value=float(result["p_value"]),
        effect_ratio=1.0,
        forwarding_path_licensed=assess(ClaimKind.FORWARDING_PATH, evidence).licensed,
        physical_component_licensed=assess(ClaimKind.PHYSICAL_COMPONENT, evidence).licensed,
        note=(
            "a probe that separates nothing licenses nothing; the intervention gate is evidence-driven, "
            "not a count of experiments performed"
        ),
    )


def probes() -> tuple[ProbeResult, ...]:
    return (
        cache_priming_probe(),
        burst_sharing_probe(),
        reset_negative_probe(),
    )


# ---------------------------------------------------------------------------
# Summary entry point.


def summary() -> dict[str, Any]:
    control_rows = controls()
    probe_rows = probes()
    return {
        "controls": len(control_rows),
        "tempted_claims_refused": sum(1 for row in control_rows if not row.tempted_claim_licensed),
        "ambiguities_preserved": sum(1 for row in control_rows if row.ambiguity_preserved),
        "control_rows": [row.to_dict() for row in control_rows],
        "probes": len(probe_rows),
        "probes_separating": sum(1 for row in probe_rows if row.separated),
        "probe_rows": [row.to_dict() for row in probe_rows],
    }


if __name__ == "__main__":  # pragma: no cover
    import json

    print(json.dumps(summary(), indent=2))
