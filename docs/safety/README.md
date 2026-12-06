# Safety documentation

This directory contains the safety framework for Forwarding Atlas.

| Document | Purpose |
|---|---|
| [`physical-execution-gate.md`](physical-execution-gate.md) | Authorization, isolation, bounded execution, independent observation, abort and recovery requirements for any physical experiment |
| [`responsible-disclosure.md`](responsible-disclosure.md) | How to handle security-sensitive findings about third-party devices or networks |

**Current status:** the physical gate is defined but **not passed**. No physical experiment is
authorized. The production EdgeRouter X has not been contacted. Phase I executes only synthetic and
isolated Linux-namespace experiments.

The gate is deliberately separate from the research plan. A good experiment idea does not authorize
itself; the owner must authorize the device, risk tier, window and rollback.
