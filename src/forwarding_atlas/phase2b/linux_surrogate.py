"""Linux forwarding surrogate: real packets through isolated namespaces, oracle-free inference.

The apparatus is three network namespaces connected by two veth pairs, with the middle namespace
forwarding IPv6 between the other two. Every observation is a real packet that traversed that
software forwarding path. The inference sees only :class:`PhysicalObservation` values — delivery,
egress port, latency and sequence — never the qdisc configuration, the trial label or the ground
truth.

Six scenarios are declared before the held-out run:

``distinguishable``
    Plain IPv6 forwarding versus forwarding with a 6 ms netem egress delay. The measurement should
    separate the two groups cleanly.

``indistinguishable``
    Two deliberately close software configurations: a 5 ms delay, and the same delay with a
    non-binding 1 Gbit/s rate. The measurement distributions overlap; the inference should not claim
    a confident partition.

``stateful``
    A token-bucket shaper (TBF) on the forwarding egress. The bucket starts full, then the queue
    builds and drops when it overflows. The latency series should show a within-trial transition,
    and the loss channel should record the overflow.

``apparatus-change``
    The DUT configuration is unchanged; a 6 ms delay is applied to the *generator's* egress. Any
    measured shift belongs to the apparatus, so no device-state claim is licensed.

``negative-control``
    Two unchanged baseline trials. The inference should not claim multiple regimes.

``forwarding-disabled``
    IPv6 forwarding is turned off in the DUT. Every probe is lost; the inference has no delivered
    observations and must return ``inconclusive``.

**Everything here is software on one kernel.** The link is virtual Ethernet, the timestamps are
software timestamps, all namespaces share one ``CLOCK_MONOTONIC``, and there is no PHY, NIC or switch
fabric. A Linux qdisc is not hardware acceleration, and nothing measured here may be presented as
physical Ethernet, Raspberry Pi or MT7621 evidence.

The learner is frozen before the held-out run: raw one-way latencies, ``infer_regimes`` with four
maximum regimes and seed 0, and a six-observation minimum. The calibration probe that chose the
scenario parameters is not the evaluation; no learner parameter was changed after the held-out rows
were produced.
"""

from __future__ import annotations

import statistics
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..manifest import build_run_manifest, stable_hash, write_json
from ..measurement.harness import MeasurementHarness, environment, run
from ..measurement.sequences import describe
from ..oracle_free import PhysicalObservation
from ..regimes import RegimeInference, infer_regimes, permutation_separation
from .attribution import AttributionEvidence, ClaimKind, assess

PORT_BASE = 9600

FROZEN_CONFIG: dict[str, Any] = {
    "method": "infer_regimes",
    "max_regimes": 4,
    "seed": 0,
    "transform": "none",
    "minimum_delivered_samples": 6,
    "frozen_before_held_out": True,
}


def predict(observations: Sequence[PhysicalObservation]) -> RegimeInference:
    """The frozen learner: delivered latencies in, a regime verdict out.

    The signature is deliberate. There is nowhere to pass a trial label, a qdisc configuration or a
    ground-truth regime; the only input is the observation alphabet defined in p2b_03.
    """

    latencies = [
        int(observation.latency_ns)
        for observation in observations
        if observation.delivered and observation.latency_ns is not None
    ]
    if len(latencies) < FROZEN_CONFIG["minimum_delivered_samples"]:
        return RegimeInference(
            verdict="inconclusive",
            regime_count=None,
            methods={"note": "fewer delivered observations than the frozen minimum"},
            notes=[f"{len(latencies)} delivered observations is below {FROZEN_CONFIG['minimum_delivered_samples']}"],
        )
    return infer_regimes(
        latencies,
        max_regimes=FROZEN_CONFIG["max_regimes"],
        seed=FROZEN_CONFIG["seed"],
    )


# ---------------------------------------------------------------------------
# Scenarios declared before the held-out run.


@dataclass(frozen=True, slots=True)
class Scenario:
    id: str
    description: str
    expected_measurement: str
    expected_verdict: str
    apparatus_controlled: bool
    ground_truth: str
    note: str = ""


def scenarios() -> tuple[Scenario, ...]:
    return (
        Scenario(
            id="distinguishable",
            description="Plain IPv6 forwarding versus a 6 ms netem delay on the DUT egress",
            expected_measurement="two non-overlapping latency groups",
            expected_verdict="multiple-regimes",
            apparatus_controlled=True,
            ground_truth="the DUT configuration changes from plain forwarding to netem-delayed forwarding",
        ),
        Scenario(
            id="indistinguishable",
            description="5 ms netem delay versus the same delay with a non-binding 1 Gbit/s rate",
            expected_measurement="heavily overlapping latency groups",
            expected_verdict="not-multiple",
            apparatus_controlled=True,
            ground_truth="two different qdisc configurations with deliberately close timing",
        ),
        Scenario(
            id="stateful",
            description="A token-bucket shaper on the DUT egress under a 1 ms offered interval",
            expected_measurement="a within-trial latency transition and queue-overflow loss",
            expected_verdict="multiple-regimes",
            apparatus_controlled=True,
            ground_truth="one stateful software queue, initially full then rate-limited and overflowing",
        ),
        Scenario(
            id="apparatus-change",
            description="The DUT is unchanged; a 6 ms delay is applied to the generator's egress",
            expected_measurement="a measured latency shift caused only by the apparatus",
            expected_verdict="any",
            apparatus_controlled=False,
            ground_truth="the DUT configuration is unchanged; only the measurement path changed",
        ),
        Scenario(
            id="negative-control",
            description="Two unchanged baseline trials",
            expected_measurement="two samples of the same latency distribution",
            expected_verdict="not-multiple",
            apparatus_controlled=True,
            ground_truth="no device or apparatus change",
        ),
        Scenario(
            id="forwarding-disabled",
            description="IPv6 forwarding disabled in the DUT",
            expected_measurement="every probe lost; no delivered latency samples",
            expected_verdict="inconclusive",
            apparatus_controlled=True,
            ground_truth="the DUT does not forward; the apparatus is unchanged",
        ),
    )


# ---------------------------------------------------------------------------
# Collection.


@dataclass(slots=True)
class ScenarioObservation:
    scenario: str
    repetition: int
    phases: dict[str, list[int]]
    losses: dict[str, float]
    observations: list[PhysicalObservation]
    notes: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


def _trial(
    harness: MeasurementHarness,
    port: int,
    *,
    count: int = 100,
    interval_ms: float = 5.0,
    timeout_s: float = 10.0,
) -> dict[str, Any]:
    return harness.run_trial(
        count=count,
        interval_ms=interval_ms,
        port=port,
        timeout_s=timeout_s,
        collect_samples=True,
    )


def _observations_from_report(report: dict[str, Any], offset: int = 0) -> list[PhysicalObservation]:
    """Turn the harness's packet records into the oracle-free observation alphabet.

    Lost sequence numbers become ``delivered=False`` observations with no latency. The learner sees
    both the deliveries and the losses, but neither the qdisc nor the trial label.
    """

    latency_by_sequence = {int(sequence): int(latency) for sequence, latency in report.get("received_latencies_ns", [])}
    sent = [int(sequence) for sequence in report.get("sent_sequences", [])]
    observations: list[PhysicalObservation] = []
    for index, sequence in enumerate(sent):
        latency = latency_by_sequence.get(sequence)
        observations.append(
            PhysicalObservation(
                delivered=latency is not None,
                egress_port=2 if latency is not None else None,
                payload_tag="probe",
                latency_ns=latency,
                sequence=offset + index,
            )
        )
    return observations


def _merge(reports: Sequence[dict[str, Any]]) -> list[PhysicalObservation]:
    observations: list[PhysicalObservation] = []
    for report in reports:
        observations.extend(_observations_from_report(report, offset=len(observations)))
    return observations


def _samples(report: dict[str, Any]) -> list[int]:
    return [int(value) for value in report.get("one_way_samples_ns", [])]


def _loss(report: dict[str, Any]) -> float:
    return float(report.get("loss_ratio", 0.0))


def _run_distinguishable(harness: MeasurementHarness, repetition: int, port: int) -> ScenarioObservation:
    baseline = _trial(harness, port)
    harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, delay_ms=6)
    try:
        delayed = _trial(harness, port + 1)
    finally:
        harness.clear_qdisc(harness.layout.dut, harness.layout.dut_recv_if)
    return ScenarioObservation(
        scenario="distinguishable",
        repetition=repetition,
        phases={"plain-forwarding": _samples(baseline), "netem-delay-6ms": _samples(delayed)},
        losses={"plain-forwarding": _loss(baseline), "netem-delay-6ms": _loss(delayed)},
        observations=_merge([baseline, delayed]),
    )


def _run_indistinguishable(harness: MeasurementHarness, repetition: int, port: int) -> ScenarioObservation:
    harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, delay_ms=5)
    try:
        delay_only = _trial(harness, port)
    finally:
        harness.clear_qdisc(harness.layout.dut, harness.layout.dut_recv_if)
    harness.apply_netem(harness.layout.dut, harness.layout.dut_recv_if, delay_ms=5, rate="1000mbit")
    try:
        delay_rate = _trial(harness, port + 1)
    finally:
        harness.clear_qdisc(harness.layout.dut, harness.layout.dut_recv_if)
    return ScenarioObservation(
        scenario="indistinguishable",
        repetition=repetition,
        phases={"delay-5ms": _samples(delay_only), "delay-5ms-rate-1gbit": _samples(delay_rate)},
        losses={"delay-5ms": _loss(delay_only), "delay-5ms-rate-1gbit": _loss(delay_rate)},
        observations=_merge([delay_only, delay_rate]),
    )


def _run_stateful(harness: MeasurementHarness, repetition: int, port: int) -> ScenarioObservation:
    notes: list[str] = []
    extra: dict[str, Any] = {}
    try:
        command = harness.apply_tbf(
            harness.layout.dut,
            harness.layout.dut_recv_if,
            rate="200kbit",
            burst="1600b",
            latency="10ms",
        )
        extra["qdisc"] = command
        try:
            trial = _trial(harness, port, count=200, interval_ms=1.0, timeout_s=15.0)
        finally:
            harness.clear_qdisc(harness.layout.dut, harness.layout.dut_recv_if)
        samples = _samples(trial)
        half = len(samples) // 2
        extra["first_half_median_ns"] = statistics.median(samples[:half]) if half else None
        extra["second_half_median_ns"] = statistics.median(samples[half:]) if half else None
        extra["loss_ratio"] = _loss(trial)
        extra["reordered"] = trial.get("reordered")
        return ScenarioObservation(
            scenario="stateful",
            repetition=repetition,
            phases={"tbf-200kbit": samples},
            losses={"tbf-200kbit": _loss(trial)},
            observations=_merge([trial]),
            notes=notes,
            extra=extra,
        )
    except Exception as exc:  # pragma: no cover - depends on kernel qdisc support
        notes.append(f"token-bucket shaper unavailable or failed: {exc}")
        extra["error"] = str(exc)
        return ScenarioObservation(
            scenario="stateful",
            repetition=repetition,
            phases={"tbf-200kbit": []},
            losses={"tbf-200kbit": 1.0},
            observations=[],
            notes=notes,
            extra=extra,
        )


def _run_apparatus_change(harness: MeasurementHarness, repetition: int, port: int) -> ScenarioObservation:
    baseline = _trial(harness, port)
    harness.apply_netem(harness.layout.gen, harness.layout.gen_if, delay_ms=6)
    try:
        changed = _trial(harness, port + 1)
    finally:
        harness.clear_qdisc(harness.layout.gen, harness.layout.gen_if)
    return ScenarioObservation(
        scenario="apparatus-change",
        repetition=repetition,
        phases={"baseline": _samples(baseline), "apparatus-delay-6ms": _samples(changed)},
        losses={"baseline": _loss(baseline), "apparatus-delay-6ms": _loss(changed)},
        observations=_merge([baseline, changed]),
        extra={"apparatus_changed": True, "dut_config_changed": False},
    )


def _run_negative_control(harness: MeasurementHarness, repetition: int, port: int) -> ScenarioObservation:
    first = _trial(harness, port)
    second = _trial(harness, port + 1)
    return ScenarioObservation(
        scenario="negative-control",
        repetition=repetition,
        phases={"baseline-a": _samples(first), "baseline-b": _samples(second)},
        losses={"baseline-a": _loss(first), "baseline-b": _loss(second)},
        observations=_merge([first, second]),
    )


def _run_forwarding_disabled(harness: MeasurementHarness, repetition: int, port: int) -> ScenarioObservation:
    run(harness.prefix, ["ip", "netns", "exec", harness.layout.dut, "sysctl", "-qw", "net.ipv6.conf.all.forwarding=0"])
    try:
        trial = _trial(harness, port, count=50)
    finally:
        run(
            harness.prefix,
            ["ip", "netns", "exec", harness.layout.dut, "sysctl", "-qw", "net.ipv6.conf.all.forwarding=1"],
        )
    return ScenarioObservation(
        scenario="forwarding-disabled",
        repetition=repetition,
        phases={"forwarding-disabled": _samples(trial)},
        losses={"forwarding-disabled": _loss(trial)},
        observations=_merge([trial]),
        extra={"sent": trial.get("sent"), "received": trial.get("received")},
    )


_RUNNERS = {
    "distinguishable": _run_distinguishable,
    "indistinguishable": _run_indistinguishable,
    "stateful": _run_stateful,
    "apparatus-change": _run_apparatus_change,
    "negative-control": _run_negative_control,
    "forwarding-disabled": _run_forwarding_disabled,
}


# ---------------------------------------------------------------------------
# Evaluation against separately maintained ground truth.


def _two_group_measurement(left: list[int], right: list[int]) -> dict[str, Any]:
    if not left or not right:
        return {"note": "one group has no observations", "left_count": len(left), "right_count": len(right)}
    separation = permutation_separation(left, right, seed=0)
    left_median = statistics.median(left)
    right_median = statistics.median(right)
    smaller = min(left_median, right_median)
    return {
        "left_count": len(left),
        "right_count": len(right),
        "left_median_ns": left_median,
        "right_median_ns": right_median,
        "median_ratio": round(max(left_median, right_median) / smaller, 4) if smaller > 0 else None,
        "non_overlapping": max(left) < min(right) or max(right) < min(left),
        "permutation_p": separation["p_value"],
        "separated_at_1pct": separation["separated"],
    }


def _measurement_assessment(scenario: Scenario, observation: ScenarioObservation) -> dict[str, Any]:
    if scenario.id in {"distinguishable", "indistinguishable", "apparatus-change", "negative-control"}:
        names = list(observation.phases)
        return _two_group_measurement(observation.phases[names[0]], observation.phases[names[1]])
    if scenario.id == "stateful":
        samples = observation.phases.get("tbf-200kbit", [])
        half = len(samples) // 2
        first = statistics.median(samples[:half]) if half else None
        second = statistics.median(samples[half:]) if half else None
        return {
            "delivered_count": len(samples),
            "first_half_median_ns": first,
            "second_half_median_ns": second,
            "within_trial_ratio": round(second / first, 4) if first and second else None,
            "loss_ratio": observation.losses.get("tbf-200kbit"),
            **observation.extra,
        }
    if scenario.id == "forwarding-disabled":
        samples = observation.phases.get("forwarding-disabled", [])
        return {
            "sent": observation.extra.get("sent"),
            "received": observation.extra.get("received"),
            "loss_ratio": observation.losses.get("forwarding-disabled"),
            "delivered_samples": len(samples),
        }
    raise ValueError(f"unknown scenario: {scenario.id}")


def _matches_expected(observed: str, expected: str) -> bool:
    if expected == "multiple-regimes":
        return observed == "multiple-regimes"
    if expected == "not-multiple":
        return observed in {"one-regime", "inconclusive"}
    if expected == "inconclusive":
        return observed == "inconclusive"
    if expected == "any":
        return True
    raise ValueError(f"unknown expectation: {expected}")


def _evaluate(
    scenario: Scenario,
    observation: ScenarioObservation,
    prediction: RegimeInference,
) -> dict[str, Any]:
    # A latent-variation claim requires a structural result. An inconclusive verdict, or a run
    # with no delivered observations, has not established a partition; the evidence must say so.
    evidence = AttributionEvidence(
        controlled_apparatus=scenario.apparatus_controlled,
        structural_analysis=prediction.verdict != "inconclusive",
        transition_shape_checked=False,
    )
    return {
        "scenario": scenario.id,
        "repetition": observation.repetition,
        "description": scenario.description,
        "expected_measurement": scenario.expected_measurement,
        "expected_verdict": scenario.expected_verdict,
        "observed_verdict": prediction.verdict,
        "observed_regime_count": prediction.regime_count,
        "matches_expected_verdict": _matches_expected(prediction.verdict, scenario.expected_verdict),
        "measurement": _measurement_assessment(scenario, observation),
        "phases": {name: describe(values) for name, values in observation.phases.items()},
        "losses": dict(observation.losses),
        "apparatus_controlled": scenario.apparatus_controlled,
        "latent_variation_claim_licensed": assess(ClaimKind.STATISTICAL_VARIATION, evidence).licensed,
        "discrete_state_claim_licensed": assess(ClaimKind.DISCRETE_STATES, evidence).licensed,
        "ground_truth": scenario.ground_truth,
        "notes": list(observation.notes),
    }


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_scenario: dict[str, Any] = {}
    for scenario in scenarios():
        selected = [row for row in rows if row["scenario"] == scenario.id]
        verdicts: dict[str, int] = {}
        for row in selected:
            verdicts[row["observed_verdict"]] = verdicts.get(row["observed_verdict"], 0) + 1
        by_scenario[scenario.id] = {
            "repetitions": len(selected),
            "observed_verdicts": verdicts,
            "matches": sum(1 for row in selected if row["matches_expected_verdict"]),
            "match_rate": round(sum(1 for row in selected if row["matches_expected_verdict"]) / len(selected), 4)
            if selected
            else 0.0,
            "expected_verdict": scenario.expected_verdict,
        }
    return {
        "rows": len(rows),
        "matches": sum(1 for row in rows if row["matches_expected_verdict"]),
        "match_rate": round(sum(1 for row in rows if row["matches_expected_verdict"]) / len(rows), 4) if rows else 0.0,
        "by_scenario": by_scenario,
    }


def run_experiment(
    *,
    repetitions: int = 3,
    root: str | Path = ".",
    write_artifacts: bool = True,
) -> dict[str, Any]:
    """Run the held-out scenarios. The learner is frozen above; the ground truth is separate."""

    repo = Path(root).resolve()
    started = time.time()
    rows: list[dict[str, Any]] = []
    observation_count = 0
    unknown_count = 0

    with MeasurementHarness() as harness:
        for index, scenario in enumerate(scenarios()):
            for repetition in range(repetitions):
                port = PORT_BASE + index * 100 + repetition * 10
                observation = _RUNNERS[scenario.id](harness, repetition, port)
                prediction = predict(observation.observations)
                rows.append(_evaluate(scenario, observation, prediction))
                observation_count += len(observation.observations)
                unknown_count += sum(1 for item in observation.observations if not item.delivered)

    document: dict[str, Any] = {
        "schema_version": "0.1.0",
        "experiment": "phase2b-linux-surrogate",
        "status": "completed",
        "description": (
            "Real IPv6 packets through three isolated Linux namespaces and two veth pairs; "
            "software forwarding behaviours only; no hardware claim."
        ),
        "frozen_config": dict(FROZEN_CONFIG),
        "environment": environment(),
        "scenarios": [
            {
                "id": scenario.id,
                "description": scenario.description,
                "expected_measurement": scenario.expected_measurement,
                "expected_verdict": scenario.expected_verdict,
                "apparatus_controlled": scenario.apparatus_controlled,
                "ground_truth": scenario.ground_truth,
            }
            for scenario in scenarios()
        ],
        "rows": rows,
        "summary": _summary(rows),
        "observation_count": observation_count,
        "unknown_count": unknown_count,
        "duration_seconds": round(time.time() - started, 3),
    }

    if write_artifacts:
        out = repo / "analysis" / "results"
        # Build the manifest before writing the result file. ``git_info`` then sees the clean source
        # tree, not the not-yet-committed artifact. Writing first would record ``dirty: true`` and
        # name a commit that does not contain the code that produced the result.
        manifest = build_run_manifest(
            run_id="phase2b-linux-surrogate-0",
            experiment={
                "id": "phase2b-linux-surrogate",
                "hash": stable_hash(
                    {
                        "frozen_config": FROZEN_CONFIG,
                        "scenarios": [scenario.id for scenario in scenarios()],
                    }
                ),
                "candidate_pool_id": "not-applicable: linux namespaces",
                "learner": "regimes-raw",
            },
            seed=0,
            result=document,
            host_label="redacted",
            cwd=repo,
        )
        write_json(out / "phase2b-linux-surrogate.json", document)
        write_json(out / "phase2b-linux-surrogate.manifest.json", manifest)

    return document


if __name__ == "__main__":  # pragma: no cover
    import json

    print(json.dumps(run_experiment(), indent=2))
