"""Formal experimental interface and a bounded distinguishability search.

An identifiability claim is only meaningful relative to an interface: which stimuli the experimenter
may apply, what they may observe, and how much of it. This module makes that interface an explicit
object rather than a paragraph of prose, so a claim can be checked against it.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Protocol

from ..core import Observation, Stimulus, StimulusSequence


class DeterministicDut(Protocol):
    """The minimum a device must offer to take part in a distinguishability search."""

    name: str

    def reset(self) -> None: ...

    def execute_sequence(self, stimuli: StimulusSequence) -> Sequence[Observation]: ...


def observation_signature(observation: Observation) -> tuple[str, int | None, str]:
    """Project an observation onto the externally observable channel.

    ``observer_id``, ``note``, ``uncertainty`` and ``path_class_source`` are deliberately excluded.
    They are apparatus metadata, not device behaviour. Including them would let a search claim two
    devices are distinguishable because of how they were instrumented rather than what they do.
    """

    return (
        observation.outcome.value,
        observation.egress_port,
        observation.latency_bucket.value,
    )


def sequence_signature(observations: Sequence[Observation]) -> tuple[tuple[str, int | None, str], ...]:
    return tuple(observation_signature(item) for item in observations)


@dataclass(frozen=True)
class ExperimentalInterface:
    """A declared, finite experimental capability.

    ``alphabet`` is the observable input alphabet: the stimuli the experimenter may apply.
    ``max_sequence_length`` bounds the intervention: the experimenter may present any word over the
    alphabet up to that length, and nothing longer. The observation alphabet is fixed by
    :func:`observation_signature`; reset semantics are fixed by the protocol (``reset()`` returns the
    device to its initial hidden state).

    Every claim in this package is relative to one of these. "Indistinguishable" always means
    "indistinguishable under this declared capability", never "identical in principle".
    """

    name: str
    alphabet: tuple[Stimulus, ...]
    max_sequence_length: int
    description: str = ""
    reset_semantics: str = "reset() restores the initial hidden state exactly"

    def __post_init__(self) -> None:
        if not self.alphabet:
            raise ValueError("alphabet must contain at least one stimulus")
        if self.max_sequence_length < 1:
            raise ValueError("max_sequence_length must be at least 1")

    def with_max_length(self, max_sequence_length: int) -> ExperimentalInterface:
        """The same interface with a longer permitted intervention."""

        return ExperimentalInterface(
            name=f"{self.name}-extended-{max_sequence_length}",
            alphabet=self.alphabet,
            max_sequence_length=max_sequence_length,
            description=self.description + " (longer interventions permitted)",
            reset_semantics=self.reset_semantics,
        )

    def sequences(self) -> Iterator[StimulusSequence]:
        """Every permitted intervention, shortest first.

        Length order guarantees that the first distinction found is the shortest one, which is the
        cheapest discriminating experiment.
        """

        for length in range(1, self.max_sequence_length + 1):
            yield from itertools.product(self.alphabet, repeat=length)

    def sequence_count(self) -> int:
        size = len(self.alphabet)
        return sum(size**length for length in range(1, self.max_sequence_length + 1))


@dataclass(frozen=True)
class Distinguishability:
    """The result of searching an interface for a discriminating intervention."""

    interface: str
    distinguished: bool
    sequences_tested: int
    shortest_length: int | None = None
    shortest_sequence: StimulusSequence | None = None
    observations_a: tuple[tuple[str, int | None, str], ...] | None = None
    observations_b: tuple[tuple[str, int | None, str], ...] | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "interface": self.interface,
            "distinguished": self.distinguished,
            "sequences_tested": self.sequences_tested,
            "shortest_length": self.shortest_length,
            "shortest_sequence": (
                [item.to_dict() for item in self.shortest_sequence] if self.shortest_sequence is not None else None
            ),
            "observations_a": self.observations_a,
            "observations_b": self.observations_b,
        }


def find_distinction(
    dut_a: DeterministicDut, dut_b: DeterministicDut, interface: ExperimentalInterface
) -> Distinguishability:
    """Exhaustively search ``interface`` for the shortest intervention that separates two devices.

    Both devices are reset before every trial, so each trial is independent. The search is exhaustive
    over the declared finite interface: if it returns ``distinguished=False``, then the two devices
    agreed on every permitted intervention, which is a bounded empirical equivalence, not a proof of
    equivalence for longer interventions.
    """

    tested = 0
    for sequence in interface.sequences():
        tested += 1
        dut_a.reset()
        observations_a = sequence_signature(dut_a.execute_sequence(sequence))
        dut_b.reset()
        observations_b = sequence_signature(dut_b.execute_sequence(sequence))
        if observations_a != observations_b:
            return Distinguishability(
                interface=interface.name,
                distinguished=True,
                sequences_tested=tested,
                shortest_length=len(sequence),
                shortest_sequence=sequence,
                observations_a=observations_a,
                observations_b=observations_b,
            )
    return Distinguishability(
        interface=interface.name,
        distinguished=False,
        sequences_tested=tested,
    )
