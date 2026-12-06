"""Finite-hypothesis rule identification for the synthetic DUT.

The learner maintains a set of hypotheses consistent with all observations, selects the experiment
that best splits the surviving set, and reports ``identified``, ``ambiguous`` or ``inconsistent``.
It never sees the DUT's hidden configuration; it only sees observations.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from .core import (
    Observation,
    ObservationSequence,
    Outcome,
    StimulusSequence,
    prediction_sequence_compatible,
)
from .core import (
    Protocol as PacketProtocol,
)
from .dut import IneligibleAction, SyntheticDut, SyntheticDutConfig, TablePolicy

ObservationSignature = tuple[str, int | None, str]
ObservationSignatureSequence = tuple[ObservationSignature, ...]
GroupMap = dict[ObservationSignatureSequence, tuple[ObservationSequence, list[int]]]

MAX_FRAME_LEN_CHOICES = (1024, 1518)
PROTOCOL_CHOICES = (("udp",), ("udp", "tcp"))
BOOL_CHOICES = (False, True)
CAPACITY_CHOICES = (2, 4)
HASH_BUCKET_CHOICES = (1, 2)
BUCKET_CAPACITY_CHOICES = (1, 2)
IDLE_TIMEOUT_CHOICES = (2, 4)
WARMUP_CHOICES = (1, 2)
TABLE_POLICY_CHOICES = ("software_fallback", "evict_lru")


@dataclass(frozen=True, slots=True)
class RuleHypothesis:
    """A parameterised synthetic forwarding rule."""

    max_frame_len: int
    allowed_protocols: tuple[str, ...]
    allow_fragmented: bool
    allow_extension_headers: bool
    allow_vlan: bool
    allow_srv6: bool
    allow_vxlan: bool
    flow_table_capacity: int
    hash_buckets: int
    bucket_capacity: int
    idle_timeout_ticks: int
    warmup_packets: int
    on_table_full: str
    flush_on_offload_change: bool

    def to_config(self) -> SyntheticDutConfig:
        return SyntheticDutConfig(
            max_frame_len=self.max_frame_len,
            allowed_protocols=tuple(PacketProtocol(item) for item in self.allowed_protocols),
            allow_fragmented=self.allow_fragmented,
            allow_extension_headers=self.allow_extension_headers,
            allow_vlan=self.allow_vlan,
            allow_srv6=self.allow_srv6,
            allow_vxlan=self.allow_vxlan,
            flow_table_capacity=self.flow_table_capacity,
            hash_buckets=self.hash_buckets,
            bucket_capacity=self.bucket_capacity,
            idle_timeout_ticks=self.idle_timeout_ticks,
            warmup_packets=self.warmup_packets,
            on_table_full=TablePolicy(self.on_table_full),
            flush_on_offload_change=self.flush_on_offload_change,
            require_bidirectional=False,
            ineligible_action=IneligibleAction.SOFTWARE,
            payload_dependent=False,
        )

    def predict(self, stimuli: StimulusSequence) -> ObservationSequence:
        simulator = SyntheticDut(self.to_config(), record_events=False)
        return simulator.execute_sequence(stimuli)

    def key(self) -> tuple[Any, ...]:
        return (
            self.max_frame_len,
            self.allowed_protocols,
            self.allow_fragmented,
            self.allow_extension_headers,
            self.allow_vlan,
            self.allow_srv6,
            self.allow_vxlan,
            self.flow_table_capacity,
            self.hash_buckets,
            self.bucket_capacity,
            self.idle_timeout_ticks,
            self.warmup_packets,
            self.on_table_full,
            self.flush_on_offload_change,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_frame_len": self.max_frame_len,
            "allowed_protocols": list(self.allowed_protocols),
            "allow_fragmented": self.allow_fragmented,
            "allow_extension_headers": self.allow_extension_headers,
            "allow_vlan": self.allow_vlan,
            "allow_srv6": self.allow_srv6,
            "allow_vxlan": self.allow_vxlan,
            "flow_table_capacity": self.flow_table_capacity,
            "hash_buckets": self.hash_buckets,
            "bucket_capacity": self.bucket_capacity,
            "idle_timeout_ticks": self.idle_timeout_ticks,
            "warmup_packets": self.warmup_packets,
            "on_table_full": self.on_table_full,
            "flush_on_offload_change": self.flush_on_offload_change,
        }


def _hypotheses_from_product(
    *,
    max_frame_lens: tuple[int, ...],
    protocol_choices: tuple[tuple[str, ...], ...],
    capacity_choices: tuple[int, ...],
    hash_bucket_choices: tuple[int, ...],
    bucket_capacity_choices: tuple[int, ...],
    idle_timeout_choices: tuple[int, ...],
    warmup_choices: tuple[int, ...],
    table_policy_choices: tuple[str, ...],
    flush_choices: tuple[bool, ...],
) -> list[RuleHypothesis]:
    hypotheses: list[RuleHypothesis] = []
    for values in itertools.product(
        max_frame_lens,
        protocol_choices,
        BOOL_CHOICES,
        BOOL_CHOICES,
        BOOL_CHOICES,
        BOOL_CHOICES,
        BOOL_CHOICES,
        capacity_choices,
        hash_bucket_choices,
        bucket_capacity_choices,
        idle_timeout_choices,
        warmup_choices,
        table_policy_choices,
        flush_choices,
    ):
        (
            max_frame_len,
            protocols,
            allow_fragmented,
            allow_extension_headers,
            allow_vlan,
            allow_srv6,
            allow_vxlan,
            capacity,
            hash_buckets,
            bucket_capacity,
            idle_timeout,
            warmup,
            table_policy,
            flush_on_change,
        ) = values
        hypotheses.append(
            RuleHypothesis(
                max_frame_len=max_frame_len,
                allowed_protocols=protocols,
                allow_fragmented=allow_fragmented,
                allow_extension_headers=allow_extension_headers,
                allow_vlan=allow_vlan,
                allow_srv6=allow_srv6,
                allow_vxlan=allow_vxlan,
                flow_table_capacity=capacity,
                hash_buckets=hash_buckets,
                bucket_capacity=bucket_capacity,
                idle_timeout_ticks=idle_timeout,
                warmup_packets=warmup,
                on_table_full=table_policy,
                flush_on_offload_change=flush_on_change,
            )
        )
    return hypotheses


def core_hypotheses() -> list[RuleHypothesis]:
    """The 1,024-hypothesis class used by the baseline/ambiguous/misspecified/noisy scenarios.

    Hash-bucket, bucket-capacity, table-policy and flush-on-offload-change parameters are fixed to
    the values exercised by the core scenarios. A separate resource class infers those parameters.
    """

    return _hypotheses_from_product(
        max_frame_lens=MAX_FRAME_LEN_CHOICES,
        protocol_choices=PROTOCOL_CHOICES,
        capacity_choices=CAPACITY_CHOICES,
        hash_bucket_choices=(2,),
        bucket_capacity_choices=(2,),
        idle_timeout_choices=IDLE_TIMEOUT_CHOICES,
        warmup_choices=WARMUP_CHOICES,
        table_policy_choices=("software_fallback",),
        flush_choices=(True,),
    )


def resource_hypotheses() -> list[RuleHypothesis]:
    """A 16-hypothesis class for capacity, hash-bucket and table-policy inference.

    Eligibility, idle timeout and warm-up are fixed to the baseline values so the candidate pool can
    focus on resource placement.
    """

    hypotheses: list[RuleHypothesis] = []
    for capacity, hash_buckets, bucket_capacity, table_policy in itertools.product(
        CAPACITY_CHOICES,
        HASH_BUCKET_CHOICES,
        BUCKET_CAPACITY_CHOICES,
        TABLE_POLICY_CHOICES,
    ):
        hypotheses.append(
            RuleHypothesis(
                max_frame_len=1518,
                allowed_protocols=("udp", "tcp"),
                allow_fragmented=False,
                allow_extension_headers=False,
                allow_vlan=True,
                allow_srv6=False,
                allow_vxlan=False,
                flow_table_capacity=capacity,
                hash_buckets=hash_buckets,
                bucket_capacity=bucket_capacity,
                idle_timeout_ticks=4,
                warmup_packets=1,
                on_table_full=table_policy,
                flush_on_offload_change=True,
            )
        )
    return hypotheses


def all_hypotheses() -> list[RuleHypothesis]:
    """Enumerate the full 16,384-hypothesis Phase I rule class (for audits/property tests)."""

    return _hypotheses_from_product(
        max_frame_lens=MAX_FRAME_LEN_CHOICES,
        protocol_choices=PROTOCOL_CHOICES,
        capacity_choices=CAPACITY_CHOICES,
        hash_bucket_choices=HASH_BUCKET_CHOICES,
        bucket_capacity_choices=BUCKET_CAPACITY_CHOICES,
        idle_timeout_choices=IDLE_TIMEOUT_CHOICES,
        warmup_choices=WARMUP_CHOICES,
        table_policy_choices=TABLE_POLICY_CHOICES,
        flush_choices=BOOL_CHOICES,
    )


def hypotheses_for_class(name: str) -> list[RuleHypothesis]:
    if name == "core":
        return core_hypotheses()
    if name == "resource":
        return resource_hypotheses()
    if name == "full":
        return all_hypotheses()
    raise ValueError(f"unknown hypothesis class: {name!r}")


def hypothesis_from_config(config: SyntheticDutConfig) -> RuleHypothesis | None:
    """Map a DUT config into the rule class, or return ``None`` if it is outside the class."""

    parameter = RuleHypothesis(
        max_frame_len=config.max_frame_len,
        allowed_protocols=tuple(item.value for item in config.allowed_protocols),
        allow_fragmented=config.allow_fragmented,
        allow_extension_headers=config.allow_extension_headers,
        allow_vlan=config.allow_vlan,
        allow_srv6=config.allow_srv6,
        allow_vxlan=config.allow_vxlan,
        flow_table_capacity=config.flow_table_capacity,
        hash_buckets=config.hash_buckets,
        bucket_capacity=config.bucket_capacity,
        idle_timeout_ticks=config.idle_timeout_ticks,
        warmup_packets=config.warmup_packets,
        on_table_full=config.on_table_full.value,
        flush_on_offload_change=config.flush_on_offload_change,
    )
    if parameter in all_hypotheses():
        return parameter
    return None


def observation_signature(observation: Observation) -> ObservationSignature:
    return (
        observation.outcome.value,
        observation.egress_port,
        observation.latency_bucket.value,
    )


def sequence_signature(observations: ObservationSequence) -> ObservationSignatureSequence:
    return tuple(observation_signature(item) for item in observations)


def _prediction_groups(
    hypotheses: Sequence[RuleHypothesis],
    simulators: Sequence[SyntheticDut],
    candidate: StimulusSequence,
) -> dict[tuple[tuple[str, int | None, str], ...], tuple[ObservationSequence, list[int]]]:
    groups: GroupMap = {}
    for index, simulator in enumerate(simulators):
        simulator.reset()
        prediction = simulator.execute_sequence(candidate)
        signature = sequence_signature(prediction)
        if signature not in groups:
            groups[signature] = (prediction, [])
        groups[signature][1].append(index)
    return groups


@dataclass(slots=True)
class QueryRecord:
    candidate_index: int
    stimuli: StimulusSequence
    actual: ObservationSequence
    remaining_before: int
    remaining_after: int
    unknown_count: int
    phase: str = "learning"

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_index": self.candidate_index,
            "phase": self.phase,
            "stimuli": [item.to_dict() for item in self.stimuli],
            "actual": [item.to_dict() for item in self.actual],
            "remaining_before": self.remaining_before,
            "remaining_after": self.remaining_after,
            "unknown_count": self.unknown_count,
        }


@dataclass(slots=True)
class IdentificationResult:
    status: str
    hypotheses: list[RuleHypothesis]
    queries: list[QueryRecord]
    initial_hypothesis_count: int
    final_hypothesis_count: int
    unknown_observations: int
    discriminating_candidates: list[dict[str, Any]]
    validation_checks: int = 0

    @property
    def identified(self) -> RuleHypothesis | None:
        return self.hypotheses[0] if self.status == "identified" and len(self.hypotheses) == 1 else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "initial_hypothesis_count": self.initial_hypothesis_count,
            "final_hypothesis_count": self.final_hypothesis_count,
            "unknown_observations": self.unknown_observations,
            "validation_checks": self.validation_checks,
            "hypotheses": [item.to_dict() for item in self.hypotheses],
            "queries": [item.to_dict() for item in self.queries],
            "discriminating_candidates": self.discriminating_candidates,
        }


class ObserverProtocol(Protocol):
    def reset(self) -> None: ...

    def execute_sequence(self, stimuli: StimulusSequence) -> ObservationSequence: ...


class RuleLearner:
    """Version-space learner with greedy worst-case-split experiment selection."""

    def __init__(
        self,
        candidate_pool: Sequence[StimulusSequence],
        hypotheses: Iterable[RuleHypothesis] | None = None,
        max_queries: int = 12,
    ) -> None:
        if not candidate_pool:
            raise ValueError("candidate_pool must not be empty")
        if max_queries < 1:
            raise ValueError("max_queries must be at least 1")
        self.candidate_pool = list(candidate_pool)
        self.hypotheses = list(hypotheses) if hypotheses is not None else all_hypotheses()
        if not self.hypotheses:
            raise ValueError("hypotheses must not be empty")
        self.max_queries = max_queries

    def _simulators(self, hypotheses: Sequence[RuleHypothesis]) -> list[SyntheticDut]:
        return [SyntheticDut(hypothesis.to_config(), record_events=False) for hypothesis in hypotheses]

    def _best_candidate(
        self,
        hypotheses: Sequence[RuleHypothesis],
        simulators: Sequence[SyntheticDut],
        excluded_indices: set[int] | None = None,
    ) -> tuple[int | None, dict[int, GroupMap], bool]:
        excluded = excluded_indices or set()
        best_index: int | None = None
        best_score: tuple[int, int, int, int] | None = None
        best_groups: GroupMap = {}
        all_groups: dict[int, GroupMap] = {}
        for candidate_index, candidate in enumerate(self.candidate_pool):
            if candidate_index in excluded:
                continue
            groups = _prediction_groups(hypotheses, simulators, candidate)
            all_groups[candidate_index] = groups
            largest = max(len(indices) for _, indices in groups.values())
            score = (largest, -len(groups), len(candidate), candidate_index)
            if best_score is None or score < best_score:
                best_score = score
                best_index = candidate_index
                best_groups = groups
        if best_index is None:
            return None, all_groups, False
        # If the best candidate cannot split the current version space, no candidate can.
        splittable = max(len(indices) for _, indices in best_groups.values()) < len(hypotheses)
        return best_index, all_groups, splittable

    def _discriminating_candidates(
        self,
        hypotheses: Sequence[RuleHypothesis],
        simulators: Sequence[SyntheticDut],
    ) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for candidate_index, candidate in enumerate(self.candidate_pool):
            groups = _prediction_groups(hypotheses, simulators, candidate)
            if len(groups) > 1:
                result.append(
                    {
                        "candidate_index": candidate_index,
                        "group_count": len(groups),
                        "largest_group": max(len(indices) for _, indices in groups.values()),
                        "stimuli": [item.to_dict() for item in candidate],
                    }
                )
        return result

    def _validate_hypothesis(
        self,
        hypothesis: RuleHypothesis,
        queried_indices: set[int],
        observer: ObserverProtocol,
    ) -> tuple[bool, list[QueryRecord], int]:
        """Check the sole surviving hypothesis against every unqueried candidate.

        This is the learner's fallback equivalence test over the candidate pool. It is necessary:
        a hypothesis can be the only survivor of the learning queries and still be falsified by an
        unqueried stimulus, which is exactly what the misspecified synthetic scenario is designed to
        expose.
        """

        simulator = SyntheticDut(hypothesis.to_config(), record_events=False)
        records: list[QueryRecord] = []
        unknown_total = 0
        for candidate_index, candidate in enumerate(self.candidate_pool):
            if candidate_index in queried_indices:
                continue
            simulator.reset()
            predicted = simulator.execute_sequence(candidate)
            observer.reset()
            actual = observer.execute_sequence(candidate)
            unknown_count = sum(1 for item in actual if item.outcome is Outcome.UNKNOWN)
            unknown_total += unknown_count
            compatible = prediction_sequence_compatible(predicted, actual)
            records.append(
                QueryRecord(
                    candidate_index=candidate_index,
                    stimuli=candidate,
                    actual=actual,
                    remaining_before=1,
                    remaining_after=1 if compatible else 0,
                    unknown_count=unknown_count,
                    phase="validation",
                )
            )
            if not compatible:
                return False, records, unknown_total
        return True, records, unknown_total

    def run(self, observer: ObserverProtocol) -> IdentificationResult:
        remaining = list(self.hypotheses)
        simulators = self._simulators(remaining)
        queries: list[QueryRecord] = []
        unknown_total = 0
        validation_checks = 0
        queried_indices: set[int] = set()

        while True:
            if not remaining:
                status = "inconsistent"
                break
            if len(remaining) == 1:
                valid, validation_records, validation_unknown = self._validate_hypothesis(
                    remaining[0], queried_indices, observer
                )
                queries.extend(validation_records)
                unknown_total += validation_unknown
                validation_checks += len(validation_records)
                if valid:
                    status = "identified"
                else:
                    status = "inconsistent"
                    remaining = []
                break
            if len(queries) >= self.max_queries:
                status = "budget-exhausted"
                break

            best_index, all_groups, splittable = self._best_candidate(remaining, simulators, queried_indices)
            if best_index is None or not splittable:
                status = "ambiguous"
                break
            queried_indices.add(best_index)

            candidate = self.candidate_pool[best_index]
            remaining_before = len(remaining)
            observer.reset()
            actual = observer.execute_sequence(candidate)
            unknown_count = sum(1 for item in actual if item.outcome is Outcome.UNKNOWN)
            unknown_total += unknown_count

            groups = all_groups[best_index]
            next_indices: list[int] = []
            for prediction, indices in groups.values():
                if prediction_sequence_compatible(prediction, actual):
                    next_indices.extend(indices)
            next_indices = sorted(set(next_indices))
            queries.append(
                QueryRecord(
                    candidate_index=best_index,
                    stimuli=candidate,
                    actual=actual,
                    remaining_before=remaining_before,
                    remaining_after=len(next_indices),
                    unknown_count=unknown_count,
                )
            )
            remaining = [remaining[index] for index in next_indices]
            simulators = [simulators[index] for index in next_indices]
            if not remaining:
                status = "inconsistent"
                break

        discriminating = (
            self._discriminating_candidates(remaining, simulators)
            if status in {"ambiguous", "budget-exhausted"} and len(remaining) > 1
            else []
        )
        return IdentificationResult(
            status=status,
            hypotheses=remaining,
            queries=queries,
            initial_hypothesis_count=len(self.hypotheses),
            final_hypothesis_count=len(remaining),
            unknown_observations=unknown_total,
            discriminating_candidates=discriminating,
            validation_checks=validation_checks,
        )
