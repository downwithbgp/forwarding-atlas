"""Cost instrumentation for inference experiments.

Two kinds of cost are kept strictly apart, because they are paid by different people:

* **Physical cost** — stimuli actually presented to a device: packets, time advances, control
  operations, and the resets that make trials independent. A laboratory experiment spends this, and
  on a physical device it is bounded by access, risk and time.
* **Computational cost** — work the host does to *choose* the next stimulus: hypothesis simulations,
  CPU seconds and memory. A device never sees this, and it can be reduced by better search.

A strategy can be cheap in one and expensive in the other, so collapsing them into a single "cost"
number would hide the trade-off this experiment exists to measure.
"""

from __future__ import annotations

import time
import tracemalloc
from dataclasses import dataclass, field
from typing import Any

from ..core import ObservationSequence, Outcome, StimulusSequence
from ..manifest import canonical_json


@dataclass
class ObservationCost:
    """Physical cost: what was actually presented to the device under test."""

    resets: int = 0
    executions: int = 0
    stimuli: int = 0
    observations: int = 0
    unknown: int = 0
    sequence_lengths: list[int] = field(default_factory=list)
    distinct_stimuli: set[str] = field(default_factory=set)

    def to_dict(self) -> dict[str, Any]:
        return {
            "resets": self.resets,
            "executions": self.executions,
            "stimuli": self.stimuli,
            "observations": self.observations,
            "unknown": self.unknown,
            "sequence_lengths": list(self.sequence_lengths),
            "distinct_stimuli": len(self.distinct_stimuli),
        }


class CountingObserver:
    """Wrap a device and record every stimulus presented to it.

    The wrapped device is reached through closures, so the counting layer holds no reference that
    would let inference code reach the device directly and bypass the count.
    """

    def __init__(self, dut: Any) -> None:
        self._reset = dut.reset
        self._execute = dut.execute_sequence
        self.cost = ObservationCost()

    def reset(self) -> None:
        self.cost.resets += 1
        self._reset()

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence:
        self.cost.executions += 1
        self.cost.stimuli += len(stimuli)
        self.cost.sequence_lengths.append(len(stimuli))
        for stimulus in stimuli:
            self.cost.distinct_stimuli.add(canonical_json(stimulus.to_dict()))
        observations = self._execute(stimuli)
        self.cost.observations += len(observations)
        self.cost.unknown += sum(1 for item in observations if item.outcome is Outcome.UNKNOWN)
        return observations


@dataclass
class SimulationCost:
    """Computational cost, in units the phrase "search cost" actually refers to."""

    hypothesis_simulations: int = 0
    choice_simulations: int = 0
    validation_simulations: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "hypothesis_simulations": self.hypothesis_simulations,
            "choice_simulations": self.choice_simulations,
            "validation_simulations": self.validation_simulations,
        }


@dataclass
class RunCost:
    """The full cost record for one inference run."""

    wall_seconds: float = 0.0
    cpu_seconds: float = 0.0
    peak_memory_bytes: int = 0
    observation: ObservationCost = field(default_factory=ObservationCost)
    simulation: SimulationCost = field(default_factory=SimulationCost)

    def to_dict(self) -> dict[str, Any]:
        return {
            "wall_seconds": round(self.wall_seconds, 6),
            "cpu_seconds": round(self.cpu_seconds, 6),
            "peak_memory_bytes": self.peak_memory_bytes,
            "observation": self.observation.to_dict(),
            "simulation": self.simulation.to_dict(),
        }


class peak_memory:
    """Measure Python-allocation peak memory for a block.

    This is ``tracemalloc`` peak, which counts Python allocations only. It is not process RSS, so it
    understates the footprint of C extensions and of data held outside the interpreter. It is the
    right measure for comparing strategies that differ in simulator bookkeeping, which is the only
    claim drawn from it.
    """

    def __enter__(self) -> peak_memory:
        tracemalloc.start()
        self._start = time.perf_counter()
        self._cpu = time.process_time()
        return self

    def __exit__(self, *exc: object) -> None:
        self.peak_bytes = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        self.wall_seconds = time.perf_counter() - self._start
        self.cpu_seconds = time.process_time() - self._cpu
