"""Repeated-trial comparison of stimulus-selection strategies.

A single run cannot compare strategies: on a well-chosen pool they can all succeed with the same
number of queries, and the difference is invisible. This harness runs **paired trials** — the same
hidden device configuration and the same pool ordering for every strategy — and reports
distributions rather than single measurements.

The two costs are recorded and reported separately, because they are paid by different people:

* **physical** — stimuli presented to the device, resets, observations. On a real device this is what
  access, risk and laboratory time buy.
* **computational** — hypothesis simulations, CPU seconds, peak memory. A device never sees this.

Two design points make the comparison meaningful:

**Trials are drawn from distinguishable configurations.** A configuration the pool cannot separate
from another makes every strategy terminate ambiguously, which measures the pool rather than the
strategy. The separating power of the pool is computed up front in one pass, and trials draw only from
configurations that the pool can in principle identify. The count of distinguishable configurations is
itself reported, because it is a property of the stimulus design.

**Timing and memory are measured in separate passes.** ``tracemalloc`` inflates CPU time by roughly
4× on this workload, so timing a run inside a ``tracemalloc`` block would misreport the very cost the
comparison is about. The timed pass runs clean; a separate pass records peak allocation.
"""

from __future__ import annotations

import random
import time
from pathlib import Path
from statistics import median
from typing import Any

from ..dut import SyntheticDut
from ..experiments import candidate_pool
from ..inference import RuleHypothesis, core_hypotheses, sequence_signature
from ..manifest import build_run_manifest, stable_hash, write_json
from .instrumentation import CountingObserver, SimulationCost, peak_memory
from .strategies import SelectionPolicy, policies, run_search

TRIAL_COUNT = 12
MEMORY_TRIALS = 3


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    position = fraction * (len(ordered) - 1)
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    weight = position - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def _distribution(values: list[float]) -> dict[str, float]:
    return {
        "median": round(median(values), 6),
        "p25": round(_percentile(values, 0.25), 6),
        "p75": round(_percentile(values, 0.75), 6),
        "min": round(min(values), 6),
        "max": round(max(values), 6),
    }


def pool_separating_power(pool: list, hypotheses: list[RuleHypothesis]) -> dict[str, Any]:
    """How many hypotheses does this pool distinguish, ignoring search strategy?

    Simulate every hypothesis on every candidate once and group them by their full observation
    profile. A hypothesis in a singleton group is identifiable in principle: its profile is unique.
    Every hypothesis in a larger group is indistinguishable from its group-mates by any strategy, so
    including it in a strategy comparison would measure the pool, not the strategy.
    """

    profiles: dict[tuple, list[int]] = {}
    for index, hypothesis in enumerate(hypotheses):
        simulator = SyntheticDut(hypothesis.to_config(), record_events=False)
        profile = []
        for candidate in pool:
            simulator.reset()
            profile.append(sequence_signature(simulator.execute_sequence(candidate)))
        profiles.setdefault(tuple(profile), []).append(index)
    distinguishable = sum(1 for members in profiles.values() if len(members) == 1)
    sizes = sorted((len(members) for members in profiles.values()), reverse=True)
    return {
        "hypothesis_count": len(hypotheses),
        "distinguishable_count": distinguishable,
        "profile_count": len(profiles),
        "largest_equivalence_class": sizes[0] if sizes else 0,
        "distinguishable_indices": [members[0] for members in profiles.values() if len(members) == 1],
        "candidate_evaluations": len(hypotheses) * len(pool),
    }


def _sample_trial(seed: int, pool_size: int, distinguishable: list[int]) -> tuple[int, list[int]]:
    """Draw a distinguishable hidden configuration and a pool ordering from one seed."""

    rng = random.Random(seed)
    hidden = distinguishable[rng.randrange(len(distinguishable))]
    order = list(range(pool_size))
    rng.shuffle(order)
    return hidden, order


def _run_once(
    policy: SelectionPolicy,
    pool: list,
    hypotheses: list[RuleHypothesis],
    hidden: int,
    max_queries: int,
) -> dict[str, Any]:
    """One clean run: no tracemalloc, so CPU time is honest."""

    dut = SyntheticDut(hypotheses[hidden].to_config(), record_events=False)
    observer = CountingObserver(dut)
    simulation = SimulationCost()
    cpu_start = time.process_time()
    wall_start = time.perf_counter()
    outcome = run_search(pool, hypotheses, observer, policy, simulation, max_queries=max_queries)
    cpu_seconds = time.process_time() - cpu_start
    wall_seconds = time.perf_counter() - wall_start
    learning = [item for item in outcome.queries if item.phase == "learning"]
    validation = [item for item in outcome.queries if item.phase == "validation"]
    return {
        "status": outcome.status,
        "queries": len(outcome.queries),
        "learning_queries": len(learning),
        "validation_checks": outcome.validation_checks,
        "unknown_observations": outcome.unknown_observations,
        "final_hypothesis_count": len(outcome.remaining),
        "sequence_lengths": list(observer.cost.sequence_lengths),
        "physical": observer.cost.to_dict(),
        # The split matters: the validation fallback presents every unqueried candidate, so it
        # dominates total stimulus count and is identical across strategies. Selection quality only
        # shows up in the learning phase.
        "learning_stimuli": sum(len(item.stimuli) for item in learning),
        "validation_stimuli": sum(len(item.stimuli) for item in validation),
        "simulation": simulation.to_dict(),
        "cpu_seconds": round(cpu_seconds, 6),
        "wall_seconds": round(wall_seconds, 6),
    }


def _measure_peak_memory(
    policy: SelectionPolicy, pool: list, hypotheses: list[RuleHypothesis], hidden: int, max_queries: int
) -> int:
    """A second, separate pass that records peak allocation only."""

    with peak_memory() as meter:
        _run_once(policy, pool, hypotheses, hidden, max_queries)
    return meter.peak_bytes


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    statuses: dict[str, int] = {}
    for item in rows:
        statuses[item["status"]] = statuses.get(item["status"], 0) + 1
    lengths = [length for item in rows for length in item["sequence_lengths"]]
    memory = [item["peak_memory_bytes"] for item in rows if item.get("peak_memory_bytes")]
    return {
        "trials": len(rows),
        "status_counts": statuses,
        "identified_rate": round(sum(1 for item in rows if item["status"] == "identified") / len(rows), 6),
        "physical": {
            "stimuli": _distribution([item["physical"]["stimuli"] for item in rows]),
            "learning_stimuli": _distribution([item["learning_stimuli"] for item in rows]),
            "validation_stimuli": _distribution([item["validation_stimuli"] for item in rows]),
            "resets": _distribution([item["physical"]["resets"] for item in rows]),
            "observations": _distribution([item["physical"]["observations"] for item in rows]),
            "distinct_stimuli": _distribution([item["physical"]["distinct_stimuli"] for item in rows]),
            "executions": _distribution([item["physical"]["executions"] for item in rows]),
            "sequence_length_mean": _distribution(
                [sum(item["sequence_lengths"]) / len(item["sequence_lengths"]) for item in rows]
            ),
        },
        "computational": {
            "cpu_seconds": _distribution([item["cpu_seconds"] for item in rows]),
            "wall_seconds": _distribution([item["wall_seconds"] for item in rows]),
            "hypothesis_simulations": _distribution([item["simulation"]["hypothesis_simulations"] for item in rows]),
            "choice_simulations": _distribution([item["simulation"]["choice_simulations"] for item in rows]),
        },
        "peak_memory_bytes": _distribution(memory) if memory else None,
        "termination": {
            "queries": _distribution([item["queries"] for item in rows]),
            "learning_queries": _distribution([item["learning_queries"] for item in rows]),
            "final_hypothesis_count": _distribution([item["final_hypothesis_count"] for item in rows]),
        },
        "sequence_length_range": [min(lengths), max(lengths)] if lengths else [0, 0],
    }


def _paired(records: list[dict[str, Any]], names: list[str], trials: list[int]) -> dict[str, dict[str, int]]:
    """Head-to-head counts over the learning phase, where selection is the only difference.

    Total stimuli are compared too, because the observation that they coincide is itself a result:
    the learner's validation pass presents every remaining candidate, so it — not the selection
    policy — sets the total measurement cost.
    """

    result: dict[str, dict[str, int]] = {}
    for left in names:
        for right in names:
            if left >= right:
                continue
            learning_wins = learning_losses = 0
            total_wins = total_losses = 0
            for seed in trials:
                left_row = next(i for i in records if i["trial"] == seed and i["strategy"] == left)
                right_row = next(i for i in records if i["trial"] == seed and i["strategy"] == right)
                if left_row["learning_stimuli"] < right_row["learning_stimuli"]:
                    learning_wins += 1
                elif left_row["learning_stimuli"] > right_row["learning_stimuli"]:
                    learning_losses += 1
                if left_row["physical"]["stimuli"] < right_row["physical"]["stimuli"]:
                    total_wins += 1
                elif left_row["physical"]["stimuli"] > right_row["physical"]["stimuli"]:
                    total_losses += 1
            result[f"{left} vs {right}"] = {
                "trials": len(trials),
                "left_fewer_learning_stimuli": learning_wins,
                "right_fewer_learning_stimuli": learning_losses,
                "left_fewer_total_stimuli": total_wins,
                "right_fewer_total_stimuli": total_losses,
            }
    return result


def run_all(
    root: str | Path = ".",
    trial_count: int = TRIAL_COUNT,
    *,
    hypotheses: list[RuleHypothesis] | None = None,
    pool: list | None = None,
    memory_trials: int = MEMORY_TRIALS,
) -> dict[str, Any]:
    repo = Path(root).resolve()
    hypothesis_set = hypotheses if hypotheses is not None else core_hypotheses()
    base_pool = pool if pool is not None else candidate_pool("baseline")
    strategy_set = policies(seed=0)
    names = [policy.name for policy in strategy_set]

    separability = pool_separating_power(base_pool, hypothesis_set)
    distinguishable = separability["distinguishable_indices"]
    if not distinguishable:
        raise ValueError("the pool cannot distinguish any hypothesis; strategy comparison is meaningless")

    max_queries = len(base_pool)
    records: list[dict[str, Any]] = []
    for seed in range(trial_count):
        hidden, order = _sample_trial(seed, len(base_pool), distinguishable)
        ordered_pool = [base_pool[index] for index in order]
        for policy in strategy_set:
            result = _run_once(policy, ordered_pool, hypothesis_set, hidden, max_queries)
            if seed < memory_trials:
                result["peak_memory_bytes"] = _measure_peak_memory(
                    policy, ordered_pool, hypothesis_set, hidden, max_queries
                )
            records.append({"trial": seed, "hidden_hypothesis": hidden, "strategy": policy.name, **result})

    per_strategy = {name: _aggregate([item for item in records if item["strategy"] == name]) for name in names}
    ranking_computation = sorted(
        names, key=lambda name: per_strategy[name]["computational"]["hypothesis_simulations"]["median"]
    )
    ranking_measurement = sorted(names, key=lambda name: per_strategy[name]["physical"]["stimuli"]["median"])

    identified_all = [
        seed
        for seed in range(trial_count)
        if all(
            next(item for item in records if item["trial"] == seed and item["strategy"] == name)["status"]
            == "identified"
            for name in names
        )
    ]
    conditional = {}
    for name in names:
        rows = [item for item in records if item["strategy"] == name and item["trial"] in identified_all]
        if rows:
            conditional[name] = {
                "trials": len(rows),
                "stimuli": _distribution([item["physical"]["stimuli"] for item in rows]),
                "hypothesis_simulations": _distribution(
                    [item["simulation"]["hypothesis_simulations"] for item in rows]
                ),
                "cpu_seconds": _distribution([item["cpu_seconds"] for item in rows]),
            }

    summary: dict[str, Any] = {
        "schema_version": "0.1.0",
        "scenario_id": "efficiency",
        "status": "completed",
        "description": "Repeated-trial comparison of stimulus-selection strategies",
        "trial_count": trial_count,
        "memory_trials": memory_trials,
        "max_queries": max_queries,
        "hypothesis_count": len(hypothesis_set),
        "pool_id": "baseline" if pool is None else "custom",
        "pool_size": len(base_pool),
        "strategies": names,
        "pool_separating_power": {
            key: value for key, value in separability.items() if key != "distinguishable_indices"
        },
        "per_strategy": per_strategy,
        "identified_all_trials": identified_all,
        "conditional_on_identification": conditional,
        "paired_measurement_comparison": _paired(records, names, identified_all),
        "ranking_computational": ranking_computation,
        "ranking_measurement": ranking_measurement,
        "computational_and_measurement_agree": ranking_computation == ranking_measurement,
        "records": records,
        "observation_count": sum(item["physical"]["observations"] for item in records),
        "unknown_count": sum(item["unknown_observations"] for item in records),
    }
    experiment = {
        "id": "efficiency",
        "hash": stable_hash(
            {
                "strategies": names,
                "trial_count": trial_count,
                "max_queries": max_queries,
                "per_strategy": {
                    name: {
                        "status_counts": value["status_counts"],
                        "stimuli_median": value["physical"]["stimuli"]["median"],
                        "simulations_median": value["computational"]["hypothesis_simulations"]["median"],
                    }
                    for name, value in per_strategy.items()
                },
            }
        ),
        "candidate_pool_id": "baseline",
        "learner": "rule",
    }
    manifest = build_run_manifest(
        run_id="efficiency-0",
        experiment=experiment,
        seed=0,
        result=summary,
        host_label="redacted",
        cwd=repo,
    )
    summary["manifest"] = manifest
    out = repo / "analysis" / "results"
    write_json(out / "efficiency.json", summary)
    write_json(out / "efficiency.manifest.json", manifest)
    return summary
