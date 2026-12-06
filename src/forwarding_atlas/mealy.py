"""Active Mealy-machine learning (L*) for the synthetic DUT.

The learner is deliberately small and explicit. It is a methodology demonstration, not a
production-grade automata-learning library. The implementation follows the observation-table
approach for Mealy machines with membership and equivalence queries.
"""

from __future__ import annotations

import itertools
import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from .core import (
    Observation,
    ObservationSequence,
    Stimulus,
    StimulusSequence,
    stimulus_from_dict,
    stimulus_to_dict,
)


class MembershipOracle(Protocol):
    def reset(self) -> None: ...

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence: ...


@dataclass(slots=True)
class MealyMachine:
    states: tuple[int, ...]
    initial_state: int
    transitions: dict[tuple[int, Stimulus], int]
    outputs: dict[tuple[int, Stimulus], Observation]
    alphabet: tuple[Stimulus, ...]
    metadata: dict[str, Any] = field(default_factory=dict)

    def step(self, state: int, stimulus: Stimulus) -> tuple[int, Observation]:
        key = (state, stimulus)
        if key not in self.transitions or key not in self.outputs:
            raise KeyError(f"undefined transition for state {state} and stimulus {stimulus!r}")
        return self.transitions[key], self.outputs[key]

    def run(self, stimuli: StimulusSequence) -> ObservationSequence:
        state = self.initial_state
        observations: list[Observation] = []
        for stimulus in stimuli:
            state, observation = self.step(state, stimulus)
            observations.append(observation)
        return tuple(observations)

    @property
    def transition_count(self) -> int:
        return len(self.transitions)

    def to_dict(self) -> dict[str, Any]:
        transitions = []
        for (state, stimulus), target in sorted(
            self.transitions.items(), key=lambda item: (item[0][0], repr(item[0][1]))
        ):
            transitions.append(
                {
                    "from": state,
                    "input": stimulus_to_dict(stimulus),
                    "to": target,
                    "output": self.outputs[(state, stimulus)].to_dict(),
                }
            )
        return {
            "schema_version": "0.1.0",
            "states": list(self.states),
            "initial_state": self.initial_state,
            "alphabet": [stimulus_to_dict(item) for item in self.alphabet],
            "transitions": transitions,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MealyMachine:
        alphabet = tuple(stimulus_from_dict(item) for item in data["alphabet"])
        transitions: dict[tuple[int, Stimulus], int] = {}
        outputs: dict[tuple[int, Stimulus], Observation] = {}
        for item in data["transitions"]:
            stimulus = stimulus_from_dict(item["input"])
            key = (int(item["from"]), stimulus)
            transitions[key] = int(item["to"])
            outputs[key] = Observation.from_dict(item["output"])
        return cls(
            states=tuple(int(item) for item in data["states"]),
            initial_state=int(data["initial_state"]),
            transitions=transitions,
            outputs=outputs,
            alphabet=alphabet,
            metadata=dict(data.get("metadata", {})),
        )


class LearningBudgetExceeded(RuntimeError):
    """Raised when the learner exceeds its round or query budget."""


@dataclass(slots=True)
class LearningResult:
    machine: MealyMachine
    membership_queries: int
    observations_collected: int
    equivalence_queries: int
    counterexamples: int
    rounds: int
    state_count: int
    transition_count: int
    max_depth: int
    random_walks: int
    seed: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "machine": self.machine.to_dict(),
            "membership_queries": self.membership_queries,
            "observations_collected": self.observations_collected,
            "equivalence_queries": self.equivalence_queries,
            "counterexamples": self.counterexamples,
            "rounds": self.rounds,
            "state_count": self.state_count,
            "transition_count": self.transition_count,
            "max_depth": self.max_depth,
            "random_walks": self.random_walks,
            "seed": self.seed,
        }


class MealyLearner:
    """L* for Mealy machines with bounded exhaustive/random equivalence testing."""

    def __init__(
        self,
        alphabet: Sequence[Stimulus],
        max_depth: int = 4,
        random_walks: int = 100,
        max_random_length: int = 10,
        seed: int = 0,
        max_rounds: int = 20,
    ) -> None:
        if not alphabet:
            raise ValueError("alphabet must not be empty")
        if max_depth < 1:
            raise ValueError("max_depth must be at least 1")
        if random_walks < 0:
            raise ValueError("random_walks must be non-negative")
        if max_random_length < 1:
            raise ValueError("max_random_length must be at least 1")
        if max_rounds < 1:
            raise ValueError("max_rounds must be at least 1")
        self.alphabet = tuple(alphabet)
        self.alphabet_set = frozenset(alphabet)
        self.max_depth = max_depth
        self.random_walks = random_walks
        self.max_random_length = max_random_length
        self.seed = seed
        self.max_rounds = max_rounds

        self.S: list[tuple[Stimulus, ...]] = [()]
        self.E: list[tuple[Stimulus, ...]] = [()]
        self._S_set: set[tuple[Stimulus, ...]] = {()}
        self._E_set: set[tuple[Stimulus, ...]] = {()}
        self._cache: dict[tuple[Stimulus, ...], ObservationSequence] = {}
        self._membership_queries = 0
        self._observations_collected = 0
        self._equivalence_queries = 0
        self._counterexamples = 0
        self._oracle: MembershipOracle | None = None

    @property
    def membership_queries(self) -> int:
        return self._membership_queries

    @property
    def observations_collected(self) -> int:
        return self._observations_collected

    @property
    def equivalence_queries(self) -> int:
        return self._equivalence_queries

    def _add_s(self, prefix: tuple[Stimulus, ...]) -> None:
        if prefix not in self._S_set:
            self._S_set.add(prefix)
            self.S.append(prefix)

    def _add_e(self, suffix: tuple[Stimulus, ...]) -> None:
        if suffix not in self._E_set:
            self._E_set.add(suffix)
            self.E.append(suffix)

    def _outputs(self, sequence: tuple[Stimulus, ...]) -> ObservationSequence:
        cached = self._cache.get(sequence)
        if cached is not None:
            return cached
        if self._oracle is None:
            raise RuntimeError("learner has no oracle")
        self._oracle.reset()
        outputs = self._oracle.execute_sequence(sequence)
        self._membership_queries += 1
        self._observations_collected += len(outputs)
        self._cache[sequence] = outputs
        return outputs

    def _suffix_outputs(self, prefix: tuple[Stimulus, ...], suffix: tuple[Stimulus, ...]) -> ObservationSequence:
        full = self._outputs(prefix + suffix)
        return full[len(prefix) :]

    def _row(self, prefix: tuple[Stimulus, ...]) -> tuple[ObservationSequence, ...]:
        return tuple(self._suffix_outputs(prefix, suffix) for suffix in self.E)

    def _is_closed(self) -> bool:
        rows = {self._row(prefix) for prefix in self.S}
        for prefix in self.S:
            for stimulus in self.alphabet:
                if self._row(prefix + (stimulus,)) not in rows:
                    return False
        return True

    def _close(self) -> None:
        changed = True
        while changed:
            changed = False
            rows = {self._row(prefix) for prefix in self.S}
            for prefix in list(self.S):
                for stimulus in self.alphabet:
                    candidate = prefix + (stimulus,)
                    if self._row(candidate) not in rows:
                        self._add_s(candidate)
                        changed = True
                        break
                if changed:
                    break

    def _consistent(self) -> bool:
        rows: dict[tuple[ObservationSequence, ...], tuple[Stimulus, ...]] = {}
        for prefix in self.S:
            row = self._row(prefix)
            if row in rows:
                other = rows[row]
                for stimulus in self.alphabet:
                    if self._row(other + (stimulus,)) != self._row(prefix + (stimulus,)):
                        return False
            else:
                rows[row] = prefix
        return True

    def _make_consistent(self) -> None:
        while True:
            rows: dict[tuple[ObservationSequence, ...], tuple[Stimulus, ...]] = {}
            found = False
            for prefix in self.S:
                row = self._row(prefix)
                if row not in rows:
                    rows[row] = prefix
                    continue
                other = rows[row]
                for stimulus in self.alphabet:
                    if self._row(other + (stimulus,)) == self._row(prefix + (stimulus,)):
                        continue
                    # Find the suffix in E that distinguishes the two extended prefixes.
                    for suffix in self.E:
                        left = self._suffix_outputs(other + (stimulus,), suffix)
                        right = self._suffix_outputs(prefix + (stimulus,), suffix)
                        if left != right:
                            self._add_e((stimulus,) + suffix)
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if not found:
                return

    def _build_hypothesis(self) -> MealyMachine:
        rows: dict[tuple[ObservationSequence, ...], int] = {}
        representatives: list[tuple[Stimulus, ...]] = []
        for prefix in self.S:
            row = self._row(prefix)
            if row not in rows:
                rows[row] = len(representatives)
                representatives.append(prefix)
        transitions: dict[tuple[int, Stimulus], int] = {}
        outputs: dict[tuple[int, Stimulus], Observation] = {}
        for state, prefix in enumerate(representatives):
            for stimulus in self.alphabet:
                target_row = self._row(prefix + (stimulus,))
                if target_row not in rows:
                    raise RuntimeError("hypothesis construction on a non-closed table")
                target = rows[target_row]
                output_sequence = self._outputs(prefix + (stimulus,))
                transitions[(state, stimulus)] = target
                outputs[(state, stimulus)] = output_sequence[-1]
        initial = rows[self._row(())]
        return MealyMachine(
            states=tuple(range(len(representatives))),
            initial_state=initial,
            transitions=transitions,
            outputs=outputs,
            alphabet=self.alphabet,
            metadata={"learner": "L*", "table_rows": len(representatives)},
        )

    def _test_sequences(self) -> list[tuple[Stimulus, ...]]:
        sequences: list[tuple[Stimulus, ...]] = []
        seen: set[tuple[Stimulus, ...]] = set()
        for length in range(1, self.max_depth + 1):
            for sequence in itertools.product(self.alphabet, repeat=length):
                if sequence not in seen:
                    seen.add(sequence)
                    sequences.append(sequence)
        rng = random.Random(self.seed)
        for _ in range(self.random_walks):
            length = rng.randint(1, self.max_random_length)
            sequence = tuple(rng.choice(self.alphabet) for _ in range(length))
            if sequence not in seen:
                seen.add(sequence)
                sequences.append(sequence)
        return sequences

    def _equivalence_query(self, hypothesis: MealyMachine) -> tuple[Stimulus, ...] | None:
        self._equivalence_queries += 1
        for sequence in self._test_sequences():
            predicted = hypothesis.run(sequence)
            actual = self._outputs(sequence)
            if predicted != actual:
                return sequence
        return None

    def learn(self, oracle: MembershipOracle) -> LearningResult:
        self._oracle = oracle
        rounds = 0
        while True:
            if rounds >= self.max_rounds:
                raise LearningBudgetExceeded(f"learning did not converge within {self.max_rounds} rounds")
            rounds += 1
            for _ in range(1000):
                self._close()
                if self._is_closed() and self._consistent():
                    break
                self._make_consistent()
            else:
                raise LearningBudgetExceeded("observation table did not stabilise")
            hypothesis = self._build_hypothesis()
            counterexample = self._equivalence_query(hypothesis)
            if counterexample is None:
                return LearningResult(
                    machine=hypothesis,
                    membership_queries=self._membership_queries,
                    observations_collected=self._observations_collected,
                    equivalence_queries=self._equivalence_queries,
                    counterexamples=self._counterexamples,
                    rounds=rounds,
                    state_count=len(hypothesis.states),
                    transition_count=hypothesis.transition_count,
                    max_depth=self.max_depth,
                    random_walks=self.random_walks,
                    seed=self.seed,
                )
            self._counterexamples += 1
            for index in range(len(counterexample) + 1):
                self._add_s(counterexample[:index])
                self._add_e(counterexample[index:])


def validate_machine_against_oracle(
    machine: MealyMachine,
    oracle: MembershipOracle,
    sequences: Sequence[StimulusSequence],
) -> tuple[int, int, list[dict[str, Any]]]:
    """Return (matched, total, mismatches) for a set of held-out sequences."""

    matched = 0
    mismatches: list[dict[str, Any]] = []
    for sequence in sequences:
        predicted = machine.run(sequence)
        oracle.reset()
        actual = oracle.execute_sequence(sequence)
        if predicted == actual:
            matched += 1
        else:
            mismatches.append(
                {
                    "stimuli": [stimulus_to_dict(item) for item in sequence],
                    "predicted": [item.to_dict() for item in predicted],
                    "actual": [item.to_dict() for item in actual],
                }
            )
    return matched, len(sequences), mismatches
