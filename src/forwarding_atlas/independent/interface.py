"""Clean interface for independently authored synthetic DUTs.

The independent DUTs deliberately do not import the learner's synthetic DUT, eligibility predicates,
state representation or hypothesis construction. They share only the externally defined stimulus and
observation types in :mod:`forwarding_atlas.core`.
"""

from __future__ import annotations

from typing import Protocol

from ..core import Observation, ObservationSequence, Stimulus, StimulusSequence


class IndependentDut(Protocol):
    """The external contract seen by the evaluation harness."""

    name: str

    def reset(self) -> None: ...

    def execute(self, stimulus: Stimulus) -> Observation: ...

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence: ...

    def ground_truth(self) -> dict: ...


class IndependentObserver(Protocol):
    """The learner-facing observation interface; hidden state remains inside the DUT."""

    def reset(self) -> None: ...

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence: ...
