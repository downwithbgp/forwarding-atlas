from __future__ import annotations

from forwarding_atlas.core import (
    AdvanceTime,
    FlushFlows,
    LatencyBucket,
    Outcome,
    Packet,
    Protocol,
    SendPacket,
    SetOffload,
)
from forwarding_atlas.dut import (
    IneligibleAction,
    NoisyObserver,
    SyntheticDut,
    SyntheticDutConfig,
    TablePolicy,
)


def pkt(index: int = 1, **overrides) -> Packet:
    values = {
        "src_addr": f"2001:db8:1::{index}",
        "dst_addr": f"2001:db8:2::{index}",
        "src_port": 10000 + index,
        "dst_port": 20000 + index,
        "frame_len": 256,
    }
    values.update(overrides)
    return Packet(**values)


def send(index: int = 1, **overrides) -> SendPacket:
    return SendPacket(pkt(index, **overrides))


def test_first_packet_software_then_hardware():
    dut = SyntheticDut(SyntheticDutConfig())
    first = dut.execute(send(1))
    second = dut.execute(send(1))
    assert first.outcome is Outcome.FORWARDED_SOFTWARE
    assert second.outcome is Outcome.FORWARDED_HARDWARE
    assert second.latency_bucket is LatencyBucket.LOW


def test_offload_disabled_forces_software():
    dut = SyntheticDut(SyntheticDutConfig(offload_enabled=False))
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE


def test_idle_expiry_reestablishes_flow():
    dut = SyntheticDut(SyntheticDutConfig(idle_timeout_ticks=2))
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_HARDWARE
    dut.execute(AdvanceTime(2))
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE


def test_explicit_flush_reestablishes_flow():
    dut = SyntheticDut(SyntheticDutConfig())
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_HARDWARE
    dut.execute(FlushFlows())
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE


def test_capacity_software_fallback():
    config = SyntheticDutConfig(
        flow_table_capacity=2,
        hash_buckets=1,
        bucket_capacity=2,
        on_table_full=TablePolicy.SOFTWARE_FALLBACK,
    )
    dut = SyntheticDut(config)
    for index in (1, 2):
        assert dut.execute(send(index)).outcome is Outcome.FORWARDED_SOFTWARE
        assert dut.execute(send(index)).outcome is Outcome.FORWARDED_HARDWARE
    assert dut.execute(send(3)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(3)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.oracle_snapshot()["flow_count"] == 2


def test_capacity_evict_lru():
    config = SyntheticDutConfig(
        flow_table_capacity=2,
        hash_buckets=1,
        bucket_capacity=2,
        on_table_full=TablePolicy.EVICT_LRU,
    )
    dut = SyntheticDut(config)
    for index in (1, 2):
        dut.execute(send(index))
        dut.execute(send(index))
    # Flow 1 is the least recently used and is evicted by flow 3.
    assert dut.execute(send(3)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(3)).outcome is Outcome.FORWARDED_HARDWARE
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_HARDWARE


def test_bucket_capacity_collision():
    config = SyntheticDutConfig(
        flow_table_capacity=4,
        hash_buckets=2,
        bucket_capacity=1,
    )
    dut = SyntheticDut(config)
    # Flows 2 and 3 share the synthetic bucket under two buckets.
    assert dut.execute(send(2)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(2)).outcome is Outcome.FORWARDED_HARDWARE
    assert dut.execute(send(3)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(3)).outcome is Outcome.FORWARDED_SOFTWARE


def test_a_d_bucket_collision():
    config = SyntheticDutConfig(
        flow_table_capacity=4,
        hash_buckets=2,
        bucket_capacity=1,
    )
    dut = SyntheticDut(config)
    # Flows 1 and 7 share the synthetic bucket under two buckets.
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_HARDWARE
    assert dut.execute(send(7)).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(7)).outcome is Outcome.FORWARDED_SOFTWARE


def test_offload_change_flush_true():
    dut = SyntheticDut(SyntheticDutConfig(flush_on_offload_change=True))
    dut.execute(send(1))
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_HARDWARE
    dut.execute(SetOffload(False))
    dut.execute(SetOffload(True))
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_SOFTWARE


def test_offload_change_flush_false():
    dut = SyntheticDut(SyntheticDutConfig(flush_on_offload_change=False))
    dut.execute(send(1))
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_HARDWARE
    dut.execute(SetOffload(False))
    dut.execute(SetOffload(True))
    assert dut.execute(send(1)).outcome is Outcome.FORWARDED_HARDWARE


def test_payload_dependent_misspecification():
    dut = SyntheticDut(
        SyntheticDutConfig(
            payload_dependent=True,
            payload_block_tag="blocked",
        )
    )
    dut.execute(send(1))
    assert dut.execute(send(1, payload_tag="blocked")).outcome is Outcome.FORWARDED_SOFTWARE
    assert dut.execute(send(1, payload_tag="blocked")).outcome is Outcome.FORWARDED_SOFTWARE


def test_ineligible_action_drop():
    dut = SyntheticDut(
        SyntheticDutConfig(
            allowed_protocols=(Protocol.UDP,),
            ineligible_action=IneligibleAction.DROP,
        )
    )
    assert dut.execute(send(1, protocol=Protocol.ICMPV6)).outcome is Outcome.DROPPED


def test_determinism():
    sequence = (send(1), send(1), send(2), send(1), AdvanceTime(2), send(1))
    first = SyntheticDut(SyntheticDutConfig()).execute_sequence(sequence)
    second = SyntheticDut(SyntheticDutConfig()).execute_sequence(sequence)
    assert first == second


def test_noisy_observer_preserves_unknown():
    dut = NoisyObserver(SyntheticDut(SyntheticDutConfig()), unknown_every=4)
    observations = [dut.execute(send(1)) for _ in range(8)]
    unknown = [item for item in observations if item.outcome is Outcome.UNKNOWN]
    assert len(unknown) == 2
    assert all(item.latency_bucket is LatencyBucket.UNKNOWN for item in unknown)
    assert dut.unknown_count == 2


def test_oracle_snapshot_is_ground_truth_not_observation():
    dut = SyntheticDut(SyntheticDutConfig(flow_table_capacity=1))
    dut.execute(send(1))
    snapshot = dut.oracle_snapshot()
    assert snapshot["flow_count"] == 1
    assert snapshot["config"]["flow_table_capacity"] == 1
    assert "outcome" not in snapshot
