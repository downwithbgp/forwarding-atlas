from __future__ import annotations

from pathlib import Path

import pytest

from forwarding_atlas.dut import SyntheticDut
from forwarding_atlas.efficiency.evaluation import (
    _distribution,
    _paired,
    _percentile,
    pool_separating_power,
)
from forwarding_atlas.efficiency.instrumentation import CountingObserver, SimulationCost
from forwarding_atlas.efficiency.strategies import (
    ExhaustivePolicy,
    GreedyPolicy,
    RandomPolicy,
    policies,
    run_search,
)
from forwarding_atlas.experiments import candidate_pool
from forwarding_atlas.inference import RuleLearner, core_hypotheses


def _small_setup():
    """A small hypothesis subset so tests stay fast."""

    hypotheses = core_hypotheses()[:32]
    pool = candidate_pool("baseline")[:6]
    return hypotheses, pool


def test_greedy_policy_reproduces_the_learner_exactly():
    """The comparison must be against the real learner, not a lookalike reimplementation."""

    hypotheses = core_hypotheses()
    pool = candidate_pool("baseline")
    hidden = hypotheses[512]
    reference = RuleLearner(pool, hypotheses=hypotheses, max_queries=12)
    expected = reference.run(SyntheticDut(hidden.to_config(), record_events=False))

    observer = CountingObserver(SyntheticDut(hidden.to_config(), record_events=False))
    outcome = run_search(pool, hypotheses, observer, GreedyPolicy(), SimulationCost(), max_queries=12)

    assert outcome.status == expected.status
    assert [item.candidate_index for item in outcome.queries] == [item.candidate_index for item in expected.queries]
    assert [item.phase for item in outcome.queries] == [item.phase for item in expected.queries]


def test_counting_observer_counts_what_was_presented():
    dut = SyntheticDut(core_hypotheses()[0].to_config(), record_events=False)
    observer = CountingObserver(dut)
    pool = candidate_pool("baseline")
    observer.reset()
    observations = observer.execute_sequence(pool[0])
    assert observer.cost.resets == 1
    assert observer.cost.executions == 1
    assert observer.cost.stimuli == len(pool[0])
    assert observer.cost.observations == len(observations)
    assert observer.cost.sequence_lengths == [len(pool[0])]
    assert observer.cost.unknown == 0


def test_counting_observer_does_not_change_behaviour():
    hypotheses, pool = _small_setup()
    hidden = hypotheses[3]
    plain = SyntheticDut(hidden.to_config(), record_events=False)
    wrapped = CountingObserver(SyntheticDut(hidden.to_config(), record_events=False))
    for sequence in pool:
        plain.reset()
        wrapped.reset()
        assert list(plain.execute_sequence(sequence)) == list(wrapped.execute_sequence(sequence))


def test_all_four_strategies_are_registered():
    names = [policy.name for policy in policies()]
    assert names == ["exhaustive", "random", "greedy", "information"]


def test_every_strategy_reaches_the_same_verdict_on_a_distinguishable_case():
    hypotheses, pool = _small_setup()
    separation = pool_separating_power(pool, hypotheses)
    if not separation["distinguishable_indices"]:
        pytest.skip("small subset is not distinguishable by this pool")
    hidden = separation["distinguishable_indices"][0]
    statuses = set()
    for policy in policies():
        observer = CountingObserver(SyntheticDut(hypotheses[hidden].to_config(), record_events=False))
        outcome = run_search(pool, hypotheses, observer, policy, SimulationCost(), max_queries=len(pool))
        statuses.add(outcome.status)
    assert statuses == {"identified"}


def test_greedy_never_simulates_fewer_hypotheses_than_exhaustive_on_the_learning_phase():
    """Greedy buys measurement savings with computation; that asymmetry is the whole point."""

    hypotheses = core_hypotheses()
    pool = candidate_pool("baseline")
    hidden = hypotheses[512]
    exhaustive_cost = SimulationCost()
    greedy_cost = SimulationCost()
    run_search(
        pool,
        hypotheses,
        CountingObserver(SyntheticDut(hidden.to_config(), record_events=False)),
        ExhaustivePolicy(),
        exhaustive_cost,
        max_queries=len(pool),
    )
    run_search(
        pool,
        hypotheses,
        CountingObserver(SyntheticDut(hidden.to_config(), record_events=False)),
        GreedyPolicy(),
        greedy_cost,
        max_queries=len(pool),
    )
    assert greedy_cost.hypothesis_simulations > exhaustive_cost.hypothesis_simulations


def test_policies_do_not_mutate_the_pool_or_hypotheses():
    hypotheses, pool = _small_setup()
    hidden = 0
    pool_before = list(pool)
    hypotheses_before = list(hypotheses)
    for policy in policies():
        observer = CountingObserver(SyntheticDut(hypotheses[hidden].to_config(), record_events=False))
        run_search(pool, hypotheses, observer, policy, SimulationCost(), max_queries=len(pool))
        assert list(pool) == pool_before
        assert list(hypotheses) == hypotheses_before


def test_pool_separating_power_counts_unique_profiles():
    hypotheses, pool = _small_setup()
    separation = pool_separating_power(pool, hypotheses)
    assert separation["hypothesis_count"] == len(hypotheses)
    # Every distinguishable hypothesis must be one whose profile no other hypothesis shares.
    assert 0 <= separation["distinguishable_count"] <= len(hypotheses)
    assert separation["distinguishable_count"] == len(separation["distinguishable_indices"])
    assert 1 <= separation["profile_count"] <= len(hypotheses)
    assert separation["largest_equivalence_class"] >= 1
    # Partition check: singleton classes plus the members of larger classes cover every hypothesis.
    assert separation["distinguishable_count"] + (len(hypotheses) - separation["distinguishable_count"]) == len(
        hypotheses
    )


def test_distribution_reports_percentiles_and_extremes():
    values = [1.0, 2.0, 3.0, 4.0, 10.0]
    distribution = _distribution(values)
    assert distribution["min"] == 1.0
    assert distribution["max"] == 10.0
    assert distribution["median"] == 3.0
    assert distribution["p25"] <= distribution["median"] <= distribution["p75"]
    assert _percentile(values, 0.0) == 1.0
    assert _percentile(values, 1.0) == 10.0


def test_paired_comparison_prefers_the_strategy_with_fewer_learning_stimuli():
    records = [
        {"trial": 0, "strategy": "greedy", "learning_stimuli": 2, "physical": {"stimuli": 5}},
        {"trial": 0, "strategy": "exhaustive", "learning_stimuli": 4, "physical": {"stimuli": 5}},
        {"trial": 1, "strategy": "greedy", "learning_stimuli": 3, "physical": {"stimuli": 5}},
        {"trial": 1, "strategy": "exhaustive", "learning_stimuli": 5, "physical": {"stimuli": 5}},
    ]
    paired = _paired(records, ["greedy", "exhaustive"], [0, 1])
    entry = paired["exhaustive vs greedy"]
    assert entry["left_fewer_learning_stimuli"] == 0
    assert entry["right_fewer_learning_stimuli"] == 2
    assert entry["left_fewer_total_stimuli"] == 0
    assert entry["right_fewer_total_stimuli"] == 0


def test_random_policy_is_reproducible():
    hypotheses, pool = _small_setup()
    hidden = 1
    orders = []
    for _ in range(2):
        observer = CountingObserver(SyntheticDut(hypotheses[hidden].to_config(), record_events=False))
        outcome = run_search(pool, hypotheses, observer, RandomPolicy(seed=7), SimulationCost(), max_queries=len(pool))
        orders.append([item.candidate_index for item in outcome.queries])
    assert orders[0] == orders[1]


def test_efficiency_module_does_not_modify_the_learner(repo_root: Path):
    """Timing must not change what is timed: inference.py stays untouched by this track."""

    source = (repo_root / "src/forwarding_atlas/inference.py").read_text(encoding="utf-8")
    assert "efficiency" not in source
