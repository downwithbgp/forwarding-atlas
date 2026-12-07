"""Level 3-4 inference and the Level 5 refusal policy."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .contract import BehaviourStatus, Level1Status, Level3, Level4, SourceAttribution


@dataclass(frozen=True, slots=True)
class AttributionContext:
    apparatus_controlled: bool = True
    apparatus_changed: bool = False
    dut_changed: bool = False
    environment_changed: bool = False
    notes: tuple[str, ...] = ()


def assess_behaviour(statuses: Sequence[Level1Status] | None) -> Level3:
    if statuses is None:
        return Level3(
            status=BehaviourStatus.INSUFFICIENT_EVIDENCE,
            notes=("no repeated trials or interventions were supplied",),
        )
    if len(statuses) < 2:
        return Level3(
            status=BehaviourStatus.INSUFFICIENT_EVIDENCE,
            repeats=len(statuses),
            notes=("fewer than two repetitions",),
        )
    changes = sum(1 for status in statuses if status is Level1Status.CHANGE_DETECTED)
    if changes >= 2:
        return Level3(
            status=BehaviourStatus.RECURRING,
            repeats=len(statuses),
            persistence=changes / len(statuses),
            notes=("the change recurs in at least two repetitions",),
        )
    if changes == 0:
        return Level3(
            status=BehaviourStatus.NOT_RECURRING,
            repeats=len(statuses),
            persistence=0.0,
            notes=("no repetition detected a change",),
        )
    return Level3(
        status=BehaviourStatus.UNRESOLVED,
        repeats=len(statuses),
        persistence=changes / len(statuses),
        notes=("the evidence is mixed across repetitions",),
    )


def attribute_source(context: AttributionContext | None) -> Level4:
    context = context or AttributionContext()
    basis: list[str] = []
    if context.apparatus_changed:
        basis.append("the apparatus changed")
    if context.dut_changed:
        basis.append("the DUT configuration changed")
    if context.environment_changed:
        basis.append("the environment changed")
    if context.apparatus_controlled:
        basis.append("the apparatus was declared controlled")
    else:
        basis.append("the apparatus was not declared controlled")

    if context.apparatus_changed and context.dut_changed:
        source = SourceAttribution.INTERACTION
    elif context.apparatus_changed:
        source = SourceAttribution.APPARATUS
    elif context.dut_changed and context.apparatus_controlled:
        source = SourceAttribution.DUT
    elif context.environment_changed:
        source = SourceAttribution.ENVIRONMENT
    else:
        source = SourceAttribution.UNRESOLVED
    return Level4(source=source, basis=tuple(basis))
