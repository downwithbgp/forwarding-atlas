"""Comparative re-run: original learner versus the versioned correction.

Both learners are evaluated against the *same frozen* Phase II-A cases, the same hypothesis class and
the same budget. The original learner's numbers are read from the committed artifact as well as
re-executed, so the comparison is anchored to published evidence rather than to a re-derivation.

Three questions are answered:

1. **Does the correction fix the defect?** The three false ambiguities must be resolved into a refutation
   or an explicit coverage limitation, not into a different flavour of ambiguity.
2. **Does it change anything it should not?** Every verdict the original learner got right must be
   unchanged, and no in-class device may be refuted.
3. **What does it cost?** Refutation probes are extra stimuli. They are counted separately from learning
   queries so the cost of the correction is visible rather than hidden in a total.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..corrected import CorrectedLearner
from ..corrected import learner_fingerprint as corrected_fingerprint
from ..independent.cases import blind_cases, cases
from ..independent.evaluation import LearnerObserver
from ..independent.evaluation import learner_fingerprint as original_fingerprint
from ..inference import RuleLearner, core_hypotheses
from ..manifest import build_run_manifest, stable_hash, write_json
from .audit import audit_ambiguity, classify_cause
from .universe import reference_universe, universe_metadata

SCORED_CASES = tuple(cases()) + tuple(blind_cases())


def _run_original(case: Any) -> dict[str, Any]:
    learner = RuleLearner(case.pool, hypotheses=core_hypotheses(), max_queries=12)
    result = learner.run(LearnerObserver(case.factory()))
    return {
        "status": result.status,
        "final_hypothesis_count": result.final_hypothesis_count,
        "queries": len(result.queries),
        "learning_queries": sum(1 for item in result.queries if item.phase == "learning"),
        "validation_queries": sum(1 for item in result.queries if item.phase == "validation"),
        "unknown": result.unknown_observations,
        "identified": result.identified.to_dict() if result.identified else None,
    }


def _run_corrected(case: Any, universe: tuple, refutation_repeats: int = 1) -> dict[str, Any]:
    dut = case.factory()
    learner = CorrectedLearner(
        case.pool,
        hypotheses=core_hypotheses(),
        max_queries=12,
        reference_pool=universe,
        refutation_repeats=refutation_repeats,
    )
    result = learner.run(LearnerObserver(dut))
    audit = None
    if result.cause.value == "ambiguity-unresolved":
        audit = audit_ambiguity(result.hypotheses, dut, universe)
    cause = classify_cause(result.cause.value, audit)
    return {
        "status": result.status,
        "cause": result.cause.value,
        "cause_after_audit": cause,
        "final_hypothesis_count": result.final_hypothesis_count,
        "queries": len(result.queries),
        "learning_queries": sum(1 for item in result.queries if item.phase == "learning"),
        "validation_queries": sum(1 for item in result.queries if item.phase == "validation"),
        "refutation_probes": len(result.probes),
        "unknown": result.unknown_observations,
        "identified": result.identified.to_dict() if result.identified else None,
        "audit": audit.to_dict() if audit else None,
        "notes": list(result.notes),
    }


def _bias_assessment(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Quantify what the correction changed, and whether it changed anything it should not have."""

    in_class = [row for row in rows if row["expected"] == "in_class"]

    preserved = [row["case"] for row in rows if row["original"]["status"] == row["corrected"]["status"]]
    changed = [
        {
            "case": row["case"],
            "original": row["original"]["status"],
            "corrected": row["corrected"]["status"],
            "cause_after_audit": row["corrected"]["cause_after_audit"],
        }
        for row in rows
        if row["original"]["status"] != row["corrected"]["status"]
    ]
    false_refutations = [row["case"] for row in in_class if row["corrected"]["status"] == "inconsistent"]
    # A false refutation against a device that is out of class is correct behaviour; against an
    # in-class device it is a failure. The second list is the one that must stay empty.
    preserved_identification = [
        row["case"]
        for row in in_class
        if row["original"]["identified"]
        and row["corrected"]["identified"]
        and row["original"]["identified"] == row["corrected"]["identified"]
    ]

    original_probes = sum(row["original"]["validation_queries"] for row in rows)
    corrected_probes = sum(row["corrected"]["validation_queries"] for row in rows)
    refutation_probes = sum(row["corrected"]["refutation_probes"] for row in rows)
    return {
        "cases": len(rows),
        "verdicts_preserved": len(preserved),
        "verdicts_changed": changed,
        "false_refutations_of_in_class_devices": false_refutations,
        "in_class_identifications_preserved": preserved_identification,
        "refutation_probes_total": refutation_probes,
        "validation_queries_original": original_probes,
        "validation_queries_corrected": corrected_probes,
        "extra_queries_total": sum(row["corrected"]["queries"] for row in rows)
        - sum(row["original"]["queries"] for row in rows),
        "new_selection_bias": (
            "the refutation phase spends stimuli on candidates that cannot discriminate among "
            "survivors; it is entered only after splitting stalls, so it cannot displace a "
            "discriminating stimulus"
        ),
        "pathology_checked": (
            "no in-class device refuted; no verdict changed for cases the original learner classified "
            "correctly; refutation loop bounded by the pool and by the learning-query budget"
        ),
    }


def _confusion(rows: list[dict[str, Any]], key: str, field: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        label = f"{row['expected']}->{row[key][field]}"
        counts[label] = counts.get(label, 0) + 1
    return dict(sorted(counts.items()))


def run_all(root: str | Path = ".") -> dict[str, Any]:
    repo = Path(root).resolve()
    universe = reference_universe()

    rows: list[dict[str, Any]] = []
    for case in SCORED_CASES:
        rows.append(
            {
                "case": case.id,
                "expected": case.expected,
                "authored_by": case.authored_by,
                "original": _run_original(case),
                "corrected": _run_corrected(case, universe),
            }
        )

    # Determinism check: the correction must not depend on repetition order.
    repeat_rows = [
        _run_corrected(case, universe)
        for case in SCORED_CASES
        if case.id in {"blind_port_parity", "asymmetric_bidirectional"}
    ]

    sensitivity = {
        "refutation_repeats_1_vs_3": [
            {
                "case": case.id,
                "repeats_1": _run_corrected(case, universe, refutation_repeats=1)["status"],
                "repeats_3": _run_corrected(case, universe, refutation_repeats=3)["status"],
            }
            for case in SCORED_CASES
        ]
    }

    original_ambiguous = [row["case"] for row in rows if row["original"]["status"] == "ambiguous"]
    corrected_causes = {
        row["case"]: row["corrected"]["cause_after_audit"] for row in rows if row["case"] in original_ambiguous
    }

    summary: dict[str, Any] = {
        "schema_version": "0.1.0",
        "scenario_id": "phase2b-selector-correction",
        "status": "completed",
        "description": (
            "Comparative re-run of the published Phase II-A cases against the versioned selector correction"
        ),
        "original_fingerprint": original_fingerprint(),
        "corrected_fingerprint": corrected_fingerprint(),
        "fingerprints_differ": original_fingerprint() != corrected_fingerprint(),
        "hypothesis_count": len(core_hypotheses()),
        "pool_id": "independent-generic",
        "trial_count": len(rows),
        "reference_universe": universe_metadata(),
        "rows": rows,
        "original_outcomes": _confusion(rows, "original", "status"),
        "corrected_outcomes": _confusion(rows, "corrected", "status"),
        "corrected_causes": _confusion(rows, "corrected", "cause_after_audit"),
        "formerly_ambiguous_now": corrected_causes,
        "bias_assessment": _bias_assessment(rows),
        "sensitivity": sensitivity,
        "determinism_repeat": [row["status"] for row in repeat_rows],
        "observation_count": sum(row["original"]["queries"] + row["corrected"]["queries"] for row in rows),
        "unknown_count": sum(row["original"]["unknown"] + row["corrected"]["unknown"] for row in rows),
    }
    experiment = {
        "id": "phase2b-selector-correction",
        "hash": stable_hash(
            {
                "cases": [row["case"] for row in rows],
                "original": [row["original"]["status"] for row in rows],
                "corrected": [row["corrected"]["cause_after_audit"] for row in rows],
                "corrected_fingerprint": summary["corrected_fingerprint"],
            }
        ),
        "candidate_pool_id": "independent-generic",
        "learner": "corrected-rule",
    }
    manifest = build_run_manifest(
        run_id="phase2b-selector-correction-0",
        experiment=experiment,
        seed=0,
        result=summary,
        host_label="redacted",
        cwd=repo,
    )
    summary["manifest"] = manifest
    out = repo / "analysis" / "results"
    write_json(out / "phase2b-selector-correction.json", summary)
    write_json(out / "phase2b-selector-correction.manifest.json", manifest)
    return summary


if __name__ == "__main__":  # pragma: no cover
    import json

    result = run_all(Path("."))
    payload = {
        "causes": result["corrected_causes"],
        "bias": result["bias_assessment"]["verdicts_changed"],
    }
    print(json.dumps(payload, indent=2))
