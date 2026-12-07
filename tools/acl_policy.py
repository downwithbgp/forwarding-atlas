#!/usr/bin/env python3
"""Offline resource-expression model for candidate IPv6 ACL policies.

This is a counting/model tool, not a compiler backend. It performs no I/O and cannot touch a switch.
The model is intentionally small: it counts 16-bit pattern words, rule selections and action-table
entries under a configurable capacity, and labels every policy. It is not a P4 compiler, and it does
not claim that the hardware implements the working model.

The capacity values are provisional. The 64/32/32 configuration is the MT7530-class utility figure;
MT7621's actual table sizes remain unverified. The 256/128/128 configuration is the MT7531 utility
figure. The recovered utility encodes a 64-bit pattern-selection entry, so a policy using pattern
index 64 or above is reported as not encodable under that entry even when the nominal pattern count
fits a larger MT7531 table. This is not a silicon limit: MT7531's 256-pattern selection mechanism
(bank/group select, multiple mask entries) is unresolved.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

import acl_codec as codec


class EvidenceLabel(StrEnum):
    """Claim label attached to a compiled rule or policy."""

    SOURCE_SUPPORTED = "source-supported"
    HYPOTHETICAL = "hypothetical"
    UNRESOLVED = "unresolved"
    UNSUPPORTED = "unsupported"


_EVIDENCE_RANK = {
    EvidenceLabel.SOURCE_SUPPORTED: 0,
    EvidenceLabel.HYPOTHETICAL: 1,
    EvidenceLabel.UNRESOLVED: 2,
    EvidenceLabel.UNSUPPORTED: 3,
}


def combine_evidence(labels: Iterable[EvidenceLabel]) -> EvidenceLabel:
    """Return the least-supported label in ``labels``."""

    labels = tuple(labels)
    if not labels:
        return EvidenceLabel.SOURCE_SUPPORTED
    return max(labels, key=_EVIDENCE_RANK.__getitem__)


def _check_range(name: str, value: int, low: int, high: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    if not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}], got {value}")


@dataclass(frozen=True)
class AclCapacity:
    """A configurable ACL table budget.

    ``pattern_bitmap_width`` is the number of pattern entries selectable by one mask-table entry.
    The recovered 64-bit entry is the default; it is not a claim that every chip has 64 patterns.
    """

    pattern_slots: int = 64
    rule_slots: int = 32
    action_slots: int = 32
    pattern_bitmap_width: int = 64
    word_offset_max: int = 0x7F
    counter_slots: int = 8
    rate_slots: int = 32
    trtcm_slots: int = 32
    label: str = "provisional-64/32/32"

    def __post_init__(self) -> None:
        for name in ("pattern_slots", "rule_slots", "action_slots", "pattern_bitmap_width"):
            if not isinstance(getattr(self, name), int) or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be a positive integer")
        _check_range("pattern_bitmap_width", self.pattern_bitmap_width, 1, codec.ACL_PATTERN_BITMAP_WIDTH)
        _check_range("word_offset_max", self.word_offset_max, 0, 0x7F)
        for name in ("counter_slots", "rate_slots", "trtcm_slots"):
            if not isinstance(getattr(self, name), int) or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be a positive integer")

    @classmethod
    def mt7621_candidate(cls) -> AclCapacity:
        return cls(label="MT7621 candidate 64/32/32 (unverified)")

    @classmethod
    def mt7530(cls) -> AclCapacity:
        return cls(label="MT7530 64/32/32 (utility help)")

    @classmethod
    def mt7531(cls) -> AclCapacity:
        return cls(
            pattern_slots=256,
            rule_slots=128,
            action_slots=128,
            pattern_bitmap_width=64,
            label="MT7531 256/128/128 (utility help; 64-bit selection bitmap)",
        )


@dataclass(frozen=True)
class PolicyTerm:
    """One IPv6 prefix/service policy term."""

    name: str
    prefix: ipaddress.IPv6Network | str
    field_name: str
    action: codec.AclAction
    ingress_portmap: int = 0xFF
    next_header: int | None = None
    ethertype_guard: bool = True
    evidence: EvidenceLabel = EvidenceLabel.HYPOTHETICAL
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if isinstance(self.prefix, ipaddress.IPv6Network):
            prefix = self.prefix
        else:
            prefix = ipaddress.IPv6Network(self.prefix, strict=False)
        object.__setattr__(self, "prefix", prefix)
        if self.field_name not in {"src", "dst"}:
            raise ValueError("field_name must be 'src' or 'dst'")
        _check_range("ingress_portmap", self.ingress_portmap, 0, 0xFF)
        if self.next_header is not None:
            _check_range("next_header", self.next_header, 0, 0xFF)
        if not isinstance(self.ethertype_guard, bool):
            raise ValueError("ethertype_guard must be a bool")


@dataclass(frozen=True)
class ServiceTerm:
    """One word-aligned service/tenant value."""

    name: str
    value: int
    action: codec.AclAction
    ingress_portmap: int = 0xFF
    evidence: EvidenceLabel = EvidenceLabel.HYPOTHETICAL
    notes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _check_range("value", self.value, 0, 0xFFFF)
        _check_range("ingress_portmap", self.ingress_portmap, 0, 0xFF)


@dataclass(frozen=True)
class CompiledRule:
    """One rule: a mask-table selection plus an action-table index."""

    name: str
    pattern_indices: tuple[int, ...]
    action_index: int
    evidence: EvidenceLabel
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class CompiledPolicy:
    """A counted policy under a capacity; no hardware state is created."""

    name: str
    capacity: AclCapacity
    patterns: tuple[codec.AclPattern, ...]
    rules: tuple[CompiledRule, ...]
    actions: tuple[codec.AclAction, ...]
    evidence: EvidenceLabel
    notes: tuple[str, ...] = ()

    @property
    def pattern_count(self) -> int:
        return len(self.patterns)

    @property
    def rule_count(self) -> int:
        return len(self.rules)

    @property
    def action_count(self) -> int:
        return len(self.actions)

    @property
    def mask_bits_used(self) -> int:
        return sum(len(rule.pattern_indices) for rule in self.rules)

    @property
    def unique_patterns_referenced(self) -> int:
        return len({index for rule in self.rules for index in rule.pattern_indices})

    @property
    def encodable(self) -> bool:
        return all(index < self.capacity.pattern_bitmap_width for rule in self.rules for index in rule.pattern_indices)

    @property
    def word_offsets_fit(self) -> bool:
        return all(pattern.word_offset <= self.capacity.word_offset_max for pattern in self.patterns)

    @property
    def fits(self) -> bool:
        return (
            self.pattern_count <= self.capacity.pattern_slots
            and self.rule_count <= self.capacity.rule_slots
            and self.action_count <= self.capacity.action_slots
            and self.encodable
            and self.word_offsets_fit
        )

    def report(self) -> dict[str, object]:
        return {
            "name": self.name,
            "capacity": self.capacity.label,
            "patterns": self.pattern_count,
            "rules": self.rule_count,
            "actions": self.action_count,
            "mask_bits_used": self.mask_bits_used,
            "unique_patterns_referenced": self.unique_patterns_referenced,
            "encodable": self.encodable,
            "word_offsets_fit": self.word_offsets_fit,
            "fits": self.fits,
            "evidence": self.evidence.value,
            "notes": list(self.notes),
        }


class _Builder:
    def __init__(self, capacity: AclCapacity, *, shared: bool) -> None:
        self.capacity = capacity
        self.shared = shared
        self.patterns: list[codec.AclPattern] = []
        self.rules: list[CompiledRule] = []
        self.actions: list[codec.AclAction] = []
        self._pattern_index: dict[codec.AclPattern, int] = {}
        self._action_index: dict[codec.AclAction, int] = {}

    def add_pattern(self, pattern: codec.AclPattern) -> int:
        if self.shared:
            existing = self._pattern_index.get(pattern)
            if existing is not None:
                return existing
        index = len(self.patterns)
        self.patterns.append(pattern)
        self._pattern_index[pattern] = index
        return index

    def add_action(self, action: codec.AclAction) -> int:
        existing = self._action_index.get(action)
        if existing is not None:
            return existing
        index = len(self.actions)
        self.actions.append(action)
        self._action_index[action] = index
        return index

    def add_rule(
        self,
        name: str,
        pattern_indices: Iterable[int],
        action: codec.AclAction,
        evidence: EvidenceLabel,
        notes: tuple[str, ...] = (),
    ) -> None:
        self.rules.append(
            CompiledRule(
                name=name,
                pattern_indices=tuple(pattern_indices),
                action_index=self.add_action(action),
                evidence=evidence,
                notes=notes,
            )
        )

    def build(self, name: str, evidence: EvidenceLabel, notes: tuple[str, ...]) -> CompiledPolicy:
        return CompiledPolicy(
            name=name,
            capacity=self.capacity,
            patterns=tuple(self.patterns),
            rules=tuple(self.rules),
            actions=tuple(self.actions),
            evidence=evidence,
            notes=notes,
        )


def _model_notes(capacity: AclCapacity) -> tuple[str, ...]:
    return (
        f"capacity model: {capacity.label}",
        "one 16-bit compare word per pattern entry; comparator width/CMP_SEL unresolved",
        "IPv6 offset type 6 is source-defined but not utility-tested",
    )


def _term_patterns(term: PolicyTerm) -> list[codec.AclPattern]:
    patterns: list[codec.AclPattern] = []
    if term.ethertype_guard:
        patterns.append(codec.ethernet_ethertype_pattern(0x86DD, ingress_portmap=term.ingress_portmap))
    first_word = codec.IPV6_SOURCE_WORD if term.field_name == "src" else codec.IPV6_DESTINATION_WORD
    patterns.extend(
        codec.ipv6_prefix_patterns(
            term.prefix,
            first_word_offset=first_word,
            ingress_portmap=term.ingress_portmap,
        )
    )
    if term.next_header is not None:
        patterns.append(codec.ipv6_next_header_pattern(term.next_header, ingress_portmap=term.ingress_portmap))
    return patterns


def _term_evidence(term: PolicyTerm) -> EvidenceLabel:
    labels = [term.evidence]
    if term.prefix.prefixlen > 0:
        labels.append(EvidenceLabel.HYPOTHETICAL)
    if term.next_header is not None:
        labels.append(EvidenceLabel.HYPOTHETICAL)
    return combine_evidence(labels)


def compile_independent(
    terms: Sequence[PolicyTerm],
    capacity: AclCapacity,
    *,
    name: str = "independent",
) -> CompiledPolicy:
    """Allocate fresh pattern entries for every term; no sharing."""

    builder = _Builder(capacity, shared=False)
    rule_evidence: list[EvidenceLabel] = []
    for term in terms:
        indices = [builder.add_pattern(pattern) for pattern in _term_patterns(term)]
        evidence = _term_evidence(term)
        builder.add_rule(term.name, indices, term.action, evidence, term.notes)
        rule_evidence.append(evidence)
    return builder.build(name, combine_evidence(rule_evidence), _model_notes(capacity))


def compile_shared(
    terms: Sequence[PolicyTerm],
    capacity: AclCapacity,
    *,
    name: str = "shared",
) -> CompiledPolicy:
    """Deduplicate identical pattern entries across terms."""

    builder = _Builder(capacity, shared=True)
    rule_evidence: list[EvidenceLabel] = []
    for term in terms:
        indices = [builder.add_pattern(pattern) for pattern in _term_patterns(term)]
        evidence = _term_evidence(term)
        builder.add_rule(term.name, indices, term.action, evidence, term.notes)
        rule_evidence.append(evidence)
    return builder.build(name, combine_evidence(rule_evidence), _model_notes(capacity))


def _service_common_patterns(
    *,
    common_prefix: ipaddress.IPv6Network,
    prefix_field: str,
    ingress_portmap: int,
    next_header: int | None,
    ethertype_guard: bool,
) -> list[codec.AclPattern]:
    patterns: list[codec.AclPattern] = []
    if ethertype_guard:
        patterns.append(codec.ethernet_ethertype_pattern(0x86DD, ingress_portmap=ingress_portmap))
    first_word = codec.IPV6_SOURCE_WORD if prefix_field == "src" else codec.IPV6_DESTINATION_WORD
    patterns.extend(
        codec.ipv6_prefix_patterns(
            common_prefix,
            first_word_offset=first_word,
            ingress_portmap=ingress_portmap,
        )
    )
    if next_header is not None:
        patterns.append(codec.ipv6_next_header_pattern(next_header, ingress_portmap=ingress_portmap))
    return patterns


def compile_service_words(
    services: Sequence[ServiceTerm],
    capacity: AclCapacity,
    *,
    common_prefix: ipaddress.IPv6Network,
    service_word_offset: int,
    prefix_field: str = "dst",
    next_header: int | None = None,
    ethertype_guard: bool = True,
    name: str = "service-words",
) -> CompiledPolicy:
    """Compile shared common-prefix patterns plus one word-aligned service pattern per service."""

    if prefix_field not in {"src", "dst"}:
        raise ValueError("prefix_field must be 'src' or 'dst'")
    _check_range("service_word_offset", service_word_offset, 0, 0x7F)
    builder = _Builder(capacity, shared=True)
    rule_evidence: list[EvidenceLabel] = []
    for service in services:
        common = _service_common_patterns(
            common_prefix=common_prefix,
            prefix_field=prefix_field,
            ingress_portmap=service.ingress_portmap,
            next_header=next_header,
            ethertype_guard=ethertype_guard,
        )
        service_pattern = codec.AclPattern(
            pattern=service.value,
            mask=0xFFFF,
            offset_type=codec.AclOffsetType.IPV6_HEADER,
            word_offset=service_word_offset,
            ingress_portmap=service.ingress_portmap,
        )
        indices = [builder.add_pattern(pattern) for pattern in (*common, service_pattern)]
        evidence = combine_evidence([service.evidence, EvidenceLabel.HYPOTHETICAL])
        builder.add_rule(service.name, indices, service.action, evidence, service.notes)
        rule_evidence.append(evidence)
    notes = _model_notes(capacity) + (
        "service word offset is an administrative choice; prefix/field encoding must be verified",
    )
    return builder.build(name, combine_evidence(rule_evidence), notes)


def compile_hierarchical(
    services: Sequence[ServiceTerm],
    class_action: codec.AclAction,
    capacity: AclCapacity,
    *,
    common_prefix: ipaddress.IPv6Network,
    service_word_offset: int,
    prefix_field: str = "dst",
    next_header: int | None = None,
    ethertype_guard: bool = True,
    name: str = "hierarchical",
) -> CompiledPolicy:
    """Model a broad class rule plus specific service rules.

    This is hypothetical: the recovered sources do not establish whether a broad rule shadows
    specific rules or how multiple matching actions combine. The report says so explicitly.
    """

    policy = compile_service_words(
        services,
        capacity,
        common_prefix=common_prefix,
        service_word_offset=service_word_offset,
        prefix_field=prefix_field,
        next_header=next_header,
        ethertype_guard=ethertype_guard,
        name=name,
    )
    builder = _Builder(capacity, shared=True)
    for pattern in policy.patterns:
        builder.add_pattern(pattern)
    # Reuse the already-allocated patterns; add the broad class rule first.
    common_patterns = _service_common_patterns(
        common_prefix=common_prefix,
        prefix_field=prefix_field,
        ingress_portmap=0xFF,
        next_header=next_header,
        ethertype_guard=ethertype_guard,
    )
    class_indices = [builder.add_pattern(pattern) for pattern in common_patterns]
    builder.add_rule(
        "class",
        class_indices,
        class_action,
        EvidenceLabel.HYPOTHETICAL,
        ("valid only if rule precedence/combination permits a broad class rule",),
    )
    for rule in policy.rules:
        builder.add_rule(rule.name, rule.pattern_indices, policy.actions[rule.action_index], rule.evidence, rule.notes)
    return builder.build(
        name,
        EvidenceLabel.HYPOTHETICAL,
        _model_notes(capacity)
        + ("hierarchical factoring is hypothetical: rule precedence and action combination are unresolved",),
    )


@dataclass(frozen=True)
class StrategyComparison:
    """Independent versus shared pattern cost for the same terms."""

    independent: CompiledPolicy
    shared: CompiledPolicy

    @property
    def pattern_savings(self) -> int:
        return self.independent.pattern_count - self.shared.pattern_count

    @property
    def pattern_savings_pct(self) -> float:
        if self.independent.pattern_count == 0:
            return 0.0
        return 100.0 * self.pattern_savings / self.independent.pattern_count

    def report(self) -> dict[str, object]:
        return {
            "independent": self.independent.report(),
            "shared": self.shared.report(),
            "pattern_savings": self.pattern_savings,
            "pattern_savings_pct": round(self.pattern_savings_pct, 1),
        }


def compare_strategies(terms: Sequence[PolicyTerm], capacity: AclCapacity) -> StrategyComparison:
    """Compare independent and shared allocation for the same terms."""

    return StrategyComparison(
        independent=compile_independent(terms, capacity, name="independent"),
        shared=compile_shared(terms, capacity, name="shared"),
    )


def tenant_terms(count: int = 8, *, common_prefix: str = "2001:db8:1000::/48") -> list[PolicyTerm]:
    """Build ``count`` /64 tenant prefixes under a common /48.

    The tenant identifier is the fourth 16-bit word. The example is administrative, not a hardware
    claim.
    """

    if count < 1 or count > 0x10000:
        raise ValueError("count must be in [1, 65536]")
    base = ipaddress.IPv6Network(common_prefix, strict=False)
    if base.prefixlen != 48:
        raise ValueError("tenant_terms expects a /48 common prefix")
    terms: list[PolicyTerm] = []
    for index in range(count):
        prefix = ipaddress.IPv6Network((int(base.network_address) + (index << 64), 64))
        terms.append(
            PolicyTerm(
                name=f"tenant-{index:04d}",
                prefix=prefix,
                field_name="dst",
                action=codec.AclAction(counter_enable=True, counter_index=index % 8),
                evidence=EvidenceLabel.HYPOTHETICAL,
                notes=("tenant word is administrative",),
            )
        )
    return terms


def service_terms(count: int = 8, *, first_value: int = 0x0100) -> list[ServiceTerm]:
    """Build ``count`` word-aligned service identifiers."""

    if count < 1:
        raise ValueError("count must be positive")
    services: list[ServiceTerm] = []
    for index in range(count):
        value = first_value + index * 0x0100
        if value > 0xFFFF:
            raise ValueError("service value exceeds 16 bits")
        services.append(
            ServiceTerm(
                name=f"service-{index:04d}",
                value=value,
                action=codec.AclAction(counter_enable=True, counter_index=index % 8),
                evidence=EvidenceLabel.HYPOTHETICAL,
                notes=("service word is administrative",),
            )
        )
    return services
