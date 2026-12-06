# Architecture decision records

This directory records consequential scientific and engineering decisions. Each ADR states the
context, the options considered, the decision, and the consequences. ADRs are not marketing
documents; they should make it easy to see what was rejected and why.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-behavioral-model.md) | Behavioural model representation | Accepted for Phase I |
| [0002](0002-inference-strategy.md) | Inference strategy and experiment selection | Accepted for Phase I |
| [0003](0003-language-and-tooling.md) | Implementation language and tooling | Accepted for Phase I |

## Planned ADRs

The following decisions are expected in later phases and should be recorded when made:

- physical execution gate and authorization model (see
  [`../safety/physical-execution-gate.md`](../safety/physical-execution-gate.md));
- measurement hardware selection after the equipment inventory;
- transition from synthetic/small-alphabet learning to a physical stimulus adapter;
- publication and artifact-review strategy.
