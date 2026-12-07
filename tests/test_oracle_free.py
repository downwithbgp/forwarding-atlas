"""Tests for the oracle-free observation interface.

The important tests here are the leak tests. It is easy to *intend* that a learner never sees a path
label; it is harder to make that true structurally. These tests pin the structure:

* the observation type has no field that could carry a label;
* the observer's dictionary holds exactly two callables and no device, channel or log reference;
* a trace contains only physical quantities;
* and a label written for evaluation cannot be reached from anything inference is given.

The residual risk is stated rather than hidden: Python closures can be introspected. A learner that
walks ``__closure__`` could reach the log. That is outside a black-box protocol, and it is recorded as
a limitation in the Phase II-B documentation rather than claimed away.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from forwarding_atlas.core import AdvanceTime, FlushFlows, Packet, SendPacket, SetOffload
from forwarding_atlas.oracle_free import (
    ChannelConfig,
    Decision,
    MeasurementChannel,
    OracleLabelLog,
    PhysicalObservation,
    PhysicalTrace,
    oracle_free_observer,
)
from forwarding_atlas.oracle_free.observables import Decision as DecisionType


class _StubDevice:
    """Two regimes with different inherent latency; used only to exercise the interface."""

    def __init__(self, latency_ns: float = 1000.0, regime: str = "fast") -> None:
        self.latency_ns = latency_ns
        self.regime = regime
        self.delivered = True
        self.calls = 0

    def reset(self) -> None:
        self.calls = 0

    def decide(self, stimulus: Any) -> Decision | None:
        if isinstance(stimulus, SendPacket):
            self.calls += 1
            return Decision(
                delivered=self.delivered,
                egress_port=stimulus.packet.egress_port,
                inherent_latency_ns=self.latency_ns,
                regime=self.regime,
            )
        return None


def test_observation_type_has_no_path_class_field():
    names = {item.name for item in dataclasses.fields(PhysicalObservation)}
    assert names == {"delivered", "egress_port", "payload_tag", "latency_ns", "sequence"}
    for forbidden in ("outcome", "path_class", "path_class_source", "regime", "accelerated", "hardware"):
        assert forbidden not in names


def test_decision_is_a_separate_type_and_carries_the_regime():
    assert {item.name for item in dataclasses.fields(DecisionType)} >= {"delivered", "regime"}
    # The two types must not be related, or a cast would smuggle the regime through.
    assert not issubclass(DecisionType, PhysicalObservation)
    assert not issubclass(PhysicalObservation, DecisionType)


def test_observer_surface_is_exactly_two_callables():
    device = _StubDevice()
    labels = OracleLabelLog()
    observer = oracle_free_observer(device, MeasurementChannel(), labels)
    # A slots dataclass has no __dict__, so no attribute can be attached later either.
    assert {item.name for item in dataclasses.fields(observer)} == {"reset", "execute_sequence"}
    assert not hasattr(observer, "__dict__")
    for forbidden in ("device", "dut", "channel", "labels", "ground_truth", "regime"):
        assert not hasattr(observer, forbidden)


def test_observer_to_dict_does_not_mention_labels():
    observer = oracle_free_observer(_StubDevice(), MeasurementChannel(), OracleLabelLog())
    assert observer.to_dict() == {"surface": ["reset", "execute_sequence"]}


def test_trace_contains_only_physical_quantities():
    device = _StubDevice(latency_ns=2500.0)
    observer = oracle_free_observer(device, MeasurementChannel(), OracleLabelLog())
    trace = observer.execute_sequence((SendPacket(Packet()),))
    assert isinstance(trace, PhysicalTrace)
    observation = trace.observations[0]
    assert similar(observation.to_dict().keys(), {"delivered", "egress_port", "payload_tag", "latency_ns", "sequence"})
    assert "fast" not in str(observation.to_dict())


def similar(left, right) -> bool:
    return set(left) == set(right)


def test_labels_are_written_to_the_evaluation_log_only():
    device = _StubDevice(regime="accelerated")
    labels = OracleLabelLog()
    observer = oracle_free_observer(device, MeasurementChannel(), labels)
    observer.execute_sequence((SendPacket(Packet()), SendPacket(Packet())))
    assert len(labels.records) == 2
    assert set(labels.regimes()) == {"accelerated"}
    # And the trace itself carries nothing about it.
    trace = observer.execute_sequence((SendPacket(Packet()),))
    assert "accelerated" not in str(trace.to_dict())


def test_no_labels_without_a_log():
    device = _StubDevice()
    observer = oracle_free_observer(device, MeasurementChannel(), None)
    trace = observer.execute_sequence((SendPacket(Packet()),))
    assert len(trace.observations) == 1


def test_control_stimuli_produce_no_observations():
    device = _StubDevice()
    observer = oracle_free_observer(device, MeasurementChannel(), OracleLabelLog())
    trace = observer.execute_sequence((AdvanceTime(1), SetOffload(False), FlushFlows()))
    assert trace.observations == ()
    assert trace.stimuli_applied == 3


def test_channel_reports_no_latency_for_a_dropped_packet():
    device = _StubDevice()
    device.delivered = False
    observer = oracle_free_observer(device, MeasurementChannel(), OracleLabelLog())
    trace = observer.execute_sequence((SendPacket(Packet()),))
    assert trace.observations[0].delivered is False
    assert trace.observations[0].latency_ns is None


def test_capture_loss_is_indistinguishable_from_a_device_drop():
    """This is a real limitation, asserted so it cannot be forgotten: the channel reports both alike."""

    device = _StubDevice()
    device.delivered = False
    device_loss = oracle_free_observer(device, MeasurementChannel(), OracleLabelLog())
    device_trace = device_loss.execute_sequence((SendPacket(Packet()),))

    channel = MeasurementChannel(ChannelConfig(capture_loss_probability=1.0))
    channel_loss = oracle_free_observer(_StubDevice(), channel, OracleLabelLog())
    channel_trace = channel_loss.execute_sequence((SendPacket(Packet()),))

    assert device_trace.observations[0].delivered is False
    assert channel_trace.observations[0].delivered is False


def test_quantisation_is_applied():
    device = _StubDevice(latency_ns=1234.0)
    channel = MeasurementChannel(ChannelConfig(quantisation_ns=100))
    observer = oracle_free_observer(device, channel, OracleLabelLog())
    trace = observer.execute_sequence((SendPacket(Packet()),))
    assert trace.observations[0].latency_ns == 1200


def test_jitter_is_reproducible_for_a_fixed_seed():
    device = _StubDevice(latency_ns=1000.0)
    first = oracle_free_observer(device, MeasurementChannel(ChannelConfig(jitter_ns_sigma=50.0, seed=7)), None)
    second = oracle_free_observer(device, MeasurementChannel(ChannelConfig(jitter_ns_sigma=50.0, seed=7)), None)
    sequence = tuple(SendPacket(Packet()) for _ in range(5))
    assert first.execute_sequence(sequence).to_dict() == second.execute_sequence(sequence).to_dict()


def test_reset_restarts_the_channel_and_the_sequence_counter():
    device = _StubDevice()
    observer = oracle_free_observer(device, MeasurementChannel(ChannelConfig(seed=11)), OracleLabelLog())
    sequence = (SendPacket(Packet()), SendPacket(Packet()))
    first = observer.execute_sequence(sequence).to_dict()
    observer.reset()
    assert observer.execute_sequence(sequence).to_dict() == first
    assert [item["sequence"] for item in first["observations"]] == [0, 1]


def test_channel_clock_drift_scales_latency():
    device = _StubDevice(latency_ns=1000.0)
    reference = oracle_free_observer(device, MeasurementChannel(), None)
    drifted = oracle_free_observer(device, MeasurementChannel(ChannelConfig(clock_drift_ppm=1000)), None)
    sequence = (SendPacket(Packet()),)
    assert drifted.execute_sequence(sequence).observations[0].latency_ns > (
        reference.execute_sequence(sequence).observations[0].latency_ns
    )


def test_channel_rejects_impossible_configurations():
    with pytest.raises(ValueError):
        ChannelConfig(quantisation_ns=0)
    with pytest.raises(ValueError):
        ChannelConfig(capture_loss_probability=1.5)
    with pytest.raises(ValueError):
        ChannelConfig(jitter_ns_sigma=-1.0)


def test_no_oracle_import_in_the_observation_path():
    """The oracle-free package must not import the synthetic DUT that emits oracle labels."""

    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "src/forwarding_atlas/oracle_free"
    for path in root.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "from ..dut" not in source, path
        assert "SyntheticDut" not in source, path
        assert "Outcome.FORWARDED_HARDWARE" not in source, path
