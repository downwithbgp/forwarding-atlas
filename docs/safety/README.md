# Safety documentation

This directory contains the safety framework for Forwarding Atlas.

| Document | Purpose |
|---|---|
| [`physical-execution-gate.md`](physical-execution-gate.md) | Authorization, isolation, bounded execution, independent observation, abort and recovery requirements for any physical experiment |
| [`responsible-disclosure.md`](responsible-disclosure.md) | How to handle security-sensitive findings about third-party devices or networks |

**Current status:** the physical gate is defined. A single owner-authorized, read-only R0
inspection was executed on 2026-12-07 (`docs/phase5b/r0-record.md`); it recorded kernel,
firmware and HNAT hook status only. No R1 or higher-risk physical experiment is authorized.
Phase I executed only synthetic and isolated Linux-namespace experiments.

The gate is deliberately separate from the research plan. A good experiment idea does not authorize
itself; the owner must authorize the device, risk tier, window and rollback.
