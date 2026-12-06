"""Core data types for Forwarding Atlas Phase I.

The types are deliberately small and JSON-friendly. They describe external stimuli and
observations, not device internals. Internal synthetic-DUT state lives in :mod:`forwarding_atlas.dut`.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

SCHEMA_VERSION = "0.1.0"


class Protocol(StrEnum):
    UDP = "udp"
    TCP = "tcp"
    ICMPV6 = "icmpv6"
    OTHER = "other"


class Direction(StrEnum):
    FORWARD = "forward"
    REVERSE = "reverse"


class Outcome(StrEnum):
    FORWARDED_HARDWARE = "forwarded_hardware"
    FORWARDED_SOFTWARE = "forwarded_software"
    DROPPED = "dropped"
    NO_OUTPUT = "no_output"
    UNKNOWN = "unknown"


class LatencyBucket(StrEnum):
    LOW = "low"
    HIGH = "high"
    NONE = "none"
    UNKNOWN = "unknown"


PATH_CLASS_SOURCES = frozenset(
    {
        "oracle",
        "inferred_egress",
        "inferred_timing",
        "inferred_state",
        "unknown",
    }
)


VALID_EXTENSION_HEADERS = frozenset(
    {
        "hop_by_hop",
        "destination_options",
        "routing",
        "fragment",
        "authentication",
        "esp",
    }
)


def _enum_value(value: Any, enum_type: type[StrEnum], field_name: str) -> Any:
    if isinstance(value, enum_type):
        return value
    try:
        return enum_type(value)
    except ValueError as exc:
        allowed = ", ".join(sorted(str(item.value) for item in enum_type))
        raise ValueError(f"{field_name} must be one of: {allowed}") from exc


def _validate_ipv6(address: str, field_name: str) -> str:
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not a valid IP address: {address!r}") from exc
    if parsed.version != 6:
        raise ValueError(
            f"{field_name} must be IPv6 in the Phase I synthetic model; IPv4 controls are a future extension"
        )
    return str(parsed)


@dataclass(frozen=True, slots=True)
class Packet:
    """An externally specified IPv6 packet stimulus.

    The packet is a description, not a byte-exact capture. ``frame_len`` is the Ethernet frame
    length; header fields are used by the synthetic eligibility model. Payload content is reduced to
    a ``payload_tag`` because payload bytes are not part of the baseline eligibility model.
    """

    frame_len: int = 128
    protocol: Protocol = Protocol.UDP
    src_addr: str = "2001:db8:1::1"
    dst_addr: str = "2001:db8:2::1"
    src_port: int = 10001
    dst_port: int = 20001
    flow_label: int = 0
    traffic_class: int = 0
    hop_limit: int = 64
    extension_headers: tuple[str, ...] = ()
    fragmented: bool = False
    vlan_tags: tuple[int, ...] = ()
    vxlan: bool = False
    srv6: bool = False
    payload_tag: str = "default"
    ingress_port: int = 1
    egress_port: int = 2
    direction: Direction = Direction.FORWARD

    def __post_init__(self) -> None:
        object.__setattr__(self, "protocol", _enum_value(self.protocol, Protocol, "protocol"))
        object.__setattr__(self, "direction", _enum_value(self.direction, Direction, "direction"))
        object.__setattr__(self, "extension_headers", tuple(str(item) for item in self.extension_headers))
        object.__setattr__(self, "vlan_tags", tuple(int(item) for item in self.vlan_tags))

        if not 64 <= self.frame_len <= 9000:
            raise ValueError("frame_len must be between 64 and 9000 bytes")
        object.__setattr__(self, "src_addr", _validate_ipv6(self.src_addr, "src_addr"))
        object.__setattr__(self, "dst_addr", _validate_ipv6(self.dst_addr, "dst_addr"))
        for name in ("src_port", "dst_port"):
            value = getattr(self, name)
            if not 0 <= value <= 65535:
                raise ValueError(f"{name} must be between 0 and 65535")
        if not 0 <= self.flow_label <= 0xFFFFF:
            raise ValueError("flow_label must be between 0 and 0xFFFFF")
        if not 0 <= self.traffic_class <= 255:
            raise ValueError("traffic_class must be between 0 and 255")
        if not 0 <= self.hop_limit <= 255:
            raise ValueError("hop_limit must be between 0 and 255")
        invalid_headers = set(self.extension_headers) - VALID_EXTENSION_HEADERS
        if invalid_headers:
            raise ValueError(f"unsupported extension headers: {sorted(invalid_headers)}")
        if len(self.vlan_tags) > 2:
            raise ValueError("at most two VLAN tags are supported in the synthetic model")
        for tag in self.vlan_tags:
            if not 0 <= tag <= 4095:
                raise ValueError("VLAN tags must be between 0 and 4095")
        if not 0 <= self.ingress_port <= 7 or not 0 <= self.egress_port <= 7:
            raise ValueError("ingress_port and egress_port must be between 0 and 7")
        if not self.payload_tag:
            raise ValueError("payload_tag must be non-empty")

    @property
    def ip_version(self) -> int:
        return 6

    def flow_key(self) -> tuple[Any, ...]:
        """Return the synthetic model's flow key.

        The real device's flow key is a hypothesis. The synthetic model intentionally uses a fixed
        IPv6 5-tuple so the learner can focus on eligibility and state rather than key discovery.
        """

        return (
            self.protocol.value,
            self.src_addr,
            self.dst_addr,
            self.src_port,
            self.dst_port,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame_len": self.frame_len,
            "protocol": self.protocol.value,
            "src_addr": self.src_addr,
            "dst_addr": self.dst_addr,
            "src_port": self.src_port,
            "dst_port": self.dst_port,
            "flow_label": self.flow_label,
            "traffic_class": self.traffic_class,
            "hop_limit": self.hop_limit,
            "extension_headers": list(self.extension_headers),
            "fragmented": self.fragmented,
            "vlan_tags": list(self.vlan_tags),
            "vxlan": self.vxlan,
            "srv6": self.srv6,
            "payload_tag": self.payload_tag,
            "ingress_port": self.ingress_port,
            "egress_port": self.egress_port,
            "direction": self.direction.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Packet:
        return cls(**data)


@dataclass(frozen=True, slots=True)
class SendPacket:
    packet: Packet

    @property
    def kind(self) -> str:
        return "send_packet"

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "packet": self.packet.to_dict()}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SendPacket:
        return cls(packet=Packet.from_dict(data["packet"]))


@dataclass(frozen=True, slots=True)
class AdvanceTime:
    ticks: int

    def __post_init__(self) -> None:
        if self.ticks < 1:
            raise ValueError("ticks must be at least 1")

    @property
    def kind(self) -> str:
        return "advance_time"

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "ticks": self.ticks}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AdvanceTime:
        return cls(ticks=int(data["ticks"]))


@dataclass(frozen=True, slots=True)
class SetOffload:
    enabled: bool

    @property
    def kind(self) -> str:
        return "set_offload"

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "enabled": self.enabled}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SetOffload:
        return cls(enabled=bool(data["enabled"]))


@dataclass(frozen=True, slots=True)
class FlushFlows:
    @property
    def kind(self) -> str:
        return "flush_flows"

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FlushFlows:
        return cls()


Stimulus = SendPacket | AdvanceTime | SetOffload | FlushFlows
StimulusSequence = tuple[Stimulus, ...]


def stimulus_from_dict(data: dict[str, Any]) -> Stimulus:
    kind = data.get("kind")
    if kind == "send_packet":
        return SendPacket.from_dict(data)
    if kind == "advance_time":
        return AdvanceTime.from_dict(data)
    if kind == "set_offload":
        return SetOffload.from_dict(data)
    if kind == "flush_flows":
        return FlushFlows.from_dict(data)
    raise ValueError(f"unknown stimulus kind: {kind!r}")


def stimulus_to_dict(stimulus: Stimulus) -> dict[str, Any]:
    return stimulus.to_dict()


def sequence_from_dicts(data: list[dict[str, Any]]) -> StimulusSequence:
    return tuple(stimulus_from_dict(item) for item in data)


def sequence_to_dicts(sequence: StimulusSequence) -> list[dict[str, Any]]:
    return [stimulus_to_dict(item) for item in sequence]


@dataclass(frozen=True, slots=True)
class Observation:
    """An externally observable or inferred outcome.

    In the synthetic DUT, ``forwarded_hardware``/``forwarded_software`` are oracle path labels;
    ``path_class_source`` makes that provenance explicit. On a physical device the path class must
    be inferred from measured egress, timing and state history, not read directly. Drop reasons and
    internal state are not part of this type.
    """

    outcome: Outcome
    egress_port: int | None = None
    latency_bucket: LatencyBucket = LatencyBucket.NONE
    note: str = ""
    path_class_source: str = "unknown"
    observer_id: str = ""
    uncertainty: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "outcome", _enum_value(self.outcome, Outcome, "outcome"))
        object.__setattr__(self, "latency_bucket", _enum_value(self.latency_bucket, LatencyBucket, "latency_bucket"))
        if self.egress_port is not None and not 0 <= self.egress_port <= 7:
            raise ValueError("egress_port must be between 0 and 7")
        if self.path_class_source not in PATH_CLASS_SOURCES:
            raise ValueError(f"path_class_source must be one of: {', '.join(sorted(PATH_CLASS_SOURCES))}")

    @property
    def is_unknown(self) -> bool:
        return self.outcome is Outcome.UNKNOWN

    @property
    def is_drop(self) -> bool:
        return self.outcome is Outcome.DROPPED

    @property
    def is_forwarded(self) -> bool:
        return self.outcome in (
            Outcome.FORWARDED_HARDWARE,
            Outcome.FORWARDED_SOFTWARE,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "outcome": self.outcome.value,
            "egress_port": self.egress_port,
            "latency_bucket": self.latency_bucket.value,
            "note": self.note,
            "path_class_source": self.path_class_source,
            "observer_id": self.observer_id,
            "uncertainty": self.uncertainty,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Observation:
        return cls(
            outcome=Outcome(data["outcome"]),
            egress_port=data.get("egress_port"),
            latency_bucket=LatencyBucket(data.get("latency_bucket", "none")),
            note=str(data.get("note", "")),
            path_class_source=str(data.get("path_class_source", "unknown")),
            observer_id=str(data.get("observer_id", "")),
            uncertainty=str(data.get("uncertainty", "")),
        )


ObservationSequence = tuple[Observation, ...]


def observations_compatible(predicted: Observation, actual: Observation) -> bool:
    """Return whether a prediction is compatible with an observation.

    An ``unknown`` observation is compatible with any prediction: it carries no information about
    the outcome. Everything else must match exactly. This is deliberately strict; a model that
    predicts a different egress or latency bucket is not excused by a note.
    """

    if actual.is_unknown:
        return True
    return (
        predicted.outcome is actual.outcome
        and predicted.egress_port == actual.egress_port
        and predicted.latency_bucket is actual.latency_bucket
    )


def prediction_sequence_compatible(predicted: ObservationSequence, actual: ObservationSequence) -> bool:
    if len(predicted) != len(actual):
        return False
    return all(observations_compatible(p, a) for p, a in zip(predicted, actual, strict=True))
