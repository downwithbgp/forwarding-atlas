from __future__ import annotations

import json
from pathlib import Path

from forwarding_atlas.core import Observation, Outcome, Packet, SendPacket
from forwarding_atlas.experiments import load_lstar_scenario, run_lstar_scenario
from forwarding_atlas.mealy import MealyMachine


def test_lstar_learns_and_validates(repo_root: Path):
    data = load_lstar_scenario(repo_root / "data" / "synthetic" / "lstar.json")
    result, manifest = run_lstar_scenario(data, host_label="test", cwd=repo_root)
    assert result["status"] == "learned"
    assert result["held_out"]["mismatch_count"] == 0
    assert result["held_out"]["accuracy"] == 1.0
    assert result["learning"]["state_count"] <= 10
    assert manifest["result"]["status"] == "learned"


def test_machine_json_roundtrip():
    stimulus = SendPacket(Packet())
    output = Observation(
        outcome=Outcome.FORWARDED_HARDWARE,
        egress_port=2,
        latency_bucket="low",
    )
    machine = MealyMachine(
        states=(0, 1),
        initial_state=0,
        transitions={(0, stimulus): 1, (1, stimulus): 1},
        outputs={(0, stimulus): output, (1, stimulus): output},
        alphabet=(stimulus,),
        metadata={"test": True},
    )
    encoded = json.loads(json.dumps(machine.to_dict()))
    decoded = MealyMachine.from_dict(encoded)
    assert decoded.run((stimulus,)) == machine.run((stimulus,))
    assert decoded.states == machine.states
    assert decoded.initial_state == machine.initial_state
    assert decoded.transition_count == 2


def test_machine_undefined_transition_raises():
    machine = MealyMachine(
        states=(0,),
        initial_state=0,
        transitions={},
        outputs={},
        alphabet=(),
    )
    try:
        machine.step(0, SendPacket(Packet()))
    except KeyError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected KeyError")
