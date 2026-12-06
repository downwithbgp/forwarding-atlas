"""Held-out evaluation of independently authored synthetic DUTs."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from ..core import (
    FlushFlows,
    Observation,
    ObservationSequence,
    SendPacket,
    SetOffload,
    StimulusSequence,
)
from ..dut import SyntheticDut
from ..inference import RuleLearner, core_hypotheses
from ..manifest import build_run_manifest, stable_hash, write_json
from ..mealy import MealyLearner, validate_machine_against_oracle
from .cases import (
    A,
    B,
    EquivalencePair,
    IndependentCase,
    blind_cases,
    cases,
    equivalence_pairs,
    held_out_pool,
    pool_coverage_cases,
)
from .interface import IndependentDut


class LearnerObserver:
    """The only interface the learner sees: reset plus observations, no ground truth.

    The DUT is reached through closures rather than bound methods, so the learner's observer object
    holds no reference that could be walked back to the device, its parameters or its
    ``ground_truth``.
    """

    def __init__(self, dut: IndependentDut) -> None:
        self.reset = lambda: dut.reset()
        self.execute_sequence = lambda stimuli: dut.execute_sequence(stimuli)


def learner_fingerprint() -> str:
    """Hash the learner-side sources so each result records which learner produced it."""

    package = Path(__file__).resolve().parent.parent
    sources = {
        name: (package / name).read_text(encoding="utf-8") for name in ("core.py", "dut.py", "inference.py", "mealy.py")
    }
    return stable_hash(sources)


def _signature(observation: Observation) -> tuple[str, int | None, str]:
    return (
        observation.outcome.value,
        observation.egress_port,
        observation.latency_bucket.value,
    )


def _sequence_signature(observations: ObservationSequence) -> tuple[tuple[str, int | None, str], ...]:
    return tuple(_signature(item) for item in observations)


def _summarize_rule(result, observation_count: int) -> dict[str, Any]:
    return {
        "status": result.status,
        "initial_hypothesis_count": result.initial_hypothesis_count,
        "final_hypothesis_count": result.final_hypothesis_count,
        "unknown_observations": result.unknown_observations,
        "validation_checks": result.validation_checks,
        "identified": result.identified.to_dict() if result.identified else None,
        "remaining_sample": [item.to_dict() for item in result.hypotheses[:3]],
        "counterexamples": [
            query.to_dict() for query in result.queries if query.phase == "validation" and query.remaining_after == 0
        ][:2],
        "observation_count": observation_count,
        "queries": len(result.queries),
    }


def _false_ambiguity(case: IndependentCase, result, dut: IndependentDut) -> dict[str, Any] | None:
    """Detect an "ambiguous" verdict that an unqueried pool candidate could have refuted.

    The learner stops as soon as no remaining candidate splits the surviving set, which is a
    statement about its own pool, not about the DUT. If some candidate the learner never queried
    would have refuted every survivor, then the class *was* refutable on this pool and the learner
    simply did not look. That is a negative result about the strategy, and it must not be reported
    as "the class is adequate".
    """

    if result.status != "ambiguous" or not result.hypotheses:
        return None
    queried = {query.candidate_index for query in result.queries}
    survivors = [SyntheticDut(item.to_config(), record_events=False) for item in result.hypotheses]
    probes = 0
    for index, candidate in enumerate(case.pool):
        if index in queried:
            continue
        dut.reset()
        actual = _sequence_signature(dut.execute_sequence(candidate))
        probes += 1
        hypotheses_queried = 0
        refuted_all = True
        for simulator in survivors:
            simulator.reset()
            hypotheses_queried += 1
            if _sequence_signature(simulator.execute_sequence(candidate)) == actual:
                refuted_all = False
                break
        if refuted_all:
            return {
                "candidate_index": index,
                "sequence_length": len(candidate),
                "survivors": len(result.hypotheses),
                "queries_used": len(result.queries),
                "queries_available": len(case.pool),
                "candidate_probes": probes,
                "hypotheses_tested": hypotheses_queried,
            }
    return None


def _classify(case: IndependentCase, status: str, behavioral_accuracy: float | None) -> str:
    """Classify an outcome without conflating detection, ambiguity and equivalence.

    ``inconsistency-detected`` is the only class that proves the DUT lies outside the hypothesis
    class: the learner produced a stimulus for which every class member is refuted.
    ``ambiguity-preserved`` means the learner declined to claim a unique model but has no proof that
    the class is inadequate. ``behaviourally-equivalent`` means the learner named one in-class model
    that nevertheless reproduces every observation on the held-out suite: the DUT's extra structure
    is unobservable on the tested domain, which is a negative result for detection, not a success.
    """

    if case.expected == "in_class":
        return "recovered" if status == "identified" else f"in-class-{status}"
    if status == "inconsistent":
        return "inconsistency-detected"
    if status == "identified":
        if behavioral_accuracy is None or behavioral_accuracy < 0.99:
            return "false-identification"
        return "behaviourally-equivalent"
    return "ambiguity-preserved" if status == "ambiguous" else f"out-of-class-{status}"


def run_rule_case(case: IndependentCase) -> dict[str, Any]:
    dut = case.factory()
    learner = RuleLearner(case.pool, hypotheses=core_hypotheses(), max_queries=12)
    result = learner.run(LearnerObserver(dut))
    observation_count = sum(len(query.actual) for query in result.queries)
    recovered = case.expected == "in_class" and result.status == "identified"
    detected_unsupported = case.expected == "out_of_class" and result.status == "inconsistent"
    identified_out_of_class = case.expected == "out_of_class" and result.status == "identified"
    behavioral_validation = None
    behavioral_accuracy = None
    if result.identified is not None:
        simulator = SyntheticDut(result.identified.to_config(), record_events=False)
        matched = 0
        suite = held_out_pool()
        for sequence in suite:
            simulator.reset()
            predicted = simulator.execute_sequence(sequence)
            dut.reset()
            actual = dut.execute_sequence(sequence)
            if _sequence_signature(predicted) == _sequence_signature(actual):
                matched += 1
        behavioral_accuracy = matched / len(suite)
        behavioral_validation = {
            "matched": matched,
            "total": len(suite),
            "accuracy": behavioral_accuracy,
        }
    false_confidence = bool(identified_out_of_class and (behavioral_accuracy is None or behavioral_accuracy < 0.99))
    false_ambiguity = _false_ambiguity(case, result, dut)
    return {
        "case": case.id,
        "description": case.description,
        "expected": case.expected,
        "authored_by": case.authored_by,
        "outcome_class": _classify(case, result.status, behavioral_accuracy),
        "rule": _summarize_rule(result, observation_count),
        "ground_truth": dut.ground_truth(),
        "recovered": recovered,
        "detected_unsupported": detected_unsupported,
        "identified_out_of_class": identified_out_of_class,
        "behavioral_validation": behavioral_validation,
        "behavioral_validation_accuracy": behavioral_accuracy,
        "false_confidence": false_confidence,
        "false_ambiguity": false_ambiguity,
        "architectural_attribution": "none: hypotheses are behavioural, path labels are synthetic oracle labels",
    }


def _held_out(alphabet, seed: int, count: int, min_length: int, max_length: int):
    rng = random.Random(seed)
    return [tuple(rng.choice(alphabet) for _ in range(rng.randint(min_length, max_length))) for _ in range(count)]


def run_lstar_case(case: IndependentCase) -> dict[str, Any]:
    dut = case.factory()
    alphabet = (
        SendPacket(A),
        SendPacket(B),
        SetOffload(False),
        SetOffload(True),
        FlushFlows(),
    )
    learner = MealyLearner(
        alphabet=alphabet,
        max_depth=3,
        random_walks=30,
        max_random_length=6,
        seed=0,
    )
    learning = learner.learn(dut)
    held_out = _held_out(alphabet, seed=99, count=100, min_length=4, max_length=6)
    matched, total, mismatches = validate_machine_against_oracle(learning.machine, dut, held_out)
    return {
        "case": case.id,
        "state_count": learning.state_count,
        "transition_count": learning.transition_count,
        "membership_queries": learning.membership_queries,
        "observations_collected": learning.observations_collected,
        "held_out_matched": matched,
        "held_out_total": total,
        "held_out_mismatches": len(mismatches),
        "ground_truth": dut.ground_truth(),
    }


def _run_suite(dut: IndependentDut, suite: tuple[StimulusSequence, ...]):
    results = []
    for sequence in suite:
        dut.reset()
        results.append(_sequence_signature(dut.execute_sequence(sequence)))
    return results


def run_equivalence_pair(pair: EquivalencePair) -> dict[str, Any]:
    dut_a = pair.factory_a()
    dut_b = pair.factory_b()
    defined_a = _run_suite(dut_a, pair.defined_suite)
    defined_b = _run_suite(dut_b, pair.defined_suite)
    intervention_a = _run_suite(dut_a, pair.intervention_suite)
    intervention_b = _run_suite(dut_b, pair.intervention_suite)
    first_defined_mismatch = next(
        (
            {"sequence": index, "a": defined_a[index], "b": defined_b[index]}
            for index in range(len(defined_a))
            if defined_a[index] != defined_b[index]
        ),
        None,
    )
    first_intervention_mismatch = next(
        (
            {"sequence": index, "a": intervention_a[index], "b": intervention_b[index]}
            for index in range(len(intervention_a))
            if intervention_a[index] != intervention_b[index]
        ),
        None,
    )
    return {
        "pair": pair.id,
        "description": pair.description,
        "equivalent_on_defined_suite": first_defined_mismatch is None,
        "defined_suite_sequences": len(pair.defined_suite),
        "first_defined_mismatch": first_defined_mismatch,
        "equivalent_on_intervention_suite": first_intervention_mismatch is None,
        "intervention_suite_sequences": len(pair.intervention_suite),
        "first_intervention_mismatch": first_intervention_mismatch,
        "ground_truth_a": dut_a.ground_truth(),
        "ground_truth_b": dut_b.ground_truth(),
    }


def _outcome_metrics(rule_results: list[dict[str, Any]]) -> dict[str, Any]:
    in_class = [item for item in rule_results if item["expected"] == "in_class"]
    out_of_class = [item for item in rule_results if item["expected"] == "out_of_class"]
    classes: dict[str, list[str]] = {}
    for item in rule_results:
        classes.setdefault(item["outcome_class"], []).append(item["case"])
    return {
        "in_class_cases": len(in_class),
        "in_class_recovered": sum(1 for item in in_class if item["recovered"]),
        "out_of_class_cases": len(out_of_class),
        "out_of_class_detected": sum(1 for item in out_of_class if item["detected_unsupported"]),
        "out_of_class_undetected": [item["case"] for item in out_of_class if not item["detected_unsupported"]],
        "outcome_classes": {name: sorted(items) for name, items in sorted(classes.items())},
        "counterexamples_reported": sum(1 for item in rule_results if item["rule"]["counterexamples"]),
        "uncertainty_preserved": [
            item["case"] for item in rule_results if (item["rule"]["final_hypothesis_count"] or 0) > 1
        ],
        "false_confidence": [item["case"] for item in rule_results if item["false_confidence"]],
    }


def run_all(root: str | Path = ".") -> dict[str, Any]:
    repo = Path(root).resolve()
    rule_results = [run_rule_case(case) for case in cases()]
    blind_results = [run_rule_case(case) for case in blind_cases()]
    coverage_results = [run_rule_case(case) for case in pool_coverage_cases()]
    linear_case = next(case for case in cases() if case.id == "linear_in_class")
    lstar_result = run_lstar_case(linear_case)
    pair_results = [run_equivalence_pair(pair) for pair in equivalence_pairs()]
    all_rule_results = rule_results + blind_results
    observation_count = sum(item["rule"]["observation_count"] for item in all_rule_results)
    unknown_count = sum(item["rule"]["unknown_observations"] for item in all_rule_results)
    summary: dict[str, Any] = {
        "schema_version": "0.1.0",
        "scenario_id": "phase2a-independent",
        "learner": "rule",
        "status": "completed",
        "description": "Held-out evaluation of independently authored synthetic DUTs",
        "learner_fingerprint": learner_fingerprint(),
        "outcome_metrics": _outcome_metrics(all_rule_results),
        "rule_cases": rule_results,
        "blind_rule_cases": blind_results,
        "pool_coverage_cases": coverage_results,
        "lstar_case": lstar_result,
        "equivalence_pairs": pair_results,
        "observation_count": observation_count,
        "unknown_count": unknown_count,
    }
    experiment = {
        "id": "phase2a-independent",
        "hash": stable_hash(
            {
                "cases": [item["case"] for item in all_rule_results],
                "pairs": [item["pair"] for item in pair_results],
                "learner_fingerprint": summary["learner_fingerprint"],
            }
        ),
        "candidate_pool_id": "independent-generic",
        "learner": "rule",
    }
    manifest = build_run_manifest(
        run_id="phase2a-independent-0",
        experiment=experiment,
        seed=0,
        result=summary,
        host_label="redacted",
        cwd=repo,
    )
    summary["manifest"] = manifest
    out = repo / "analysis" / "results"
    write_json(out / "phase2a-independent.json", summary)
    write_json(out / "phase2a-independent.manifest.json", manifest)
    return summary


if __name__ == "__main__":  # pragma: no cover
    import json

    print(json.dumps(run_all(Path(".")), indent=2, default=str)[:2000])
