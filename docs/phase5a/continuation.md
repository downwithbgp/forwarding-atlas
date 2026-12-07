# Phase V-A continuation

## State

| Item | Value |
|---|---|
| Branch | `phase5a/shipping-firmware-analysis` |
| Base | `2fafd232e15361fd07271046337c6f131da76e60` (`main`) |
| Firmware | EdgeOS 3.0.1 `v3.0.1.5862409.250924.1407`, kernel `4.14.54-UBNT` |
| Analysis mode | offline analysis; one authorized read-only R0 execution (`2026-12-07T21:56:58Z–21:57:06Z`); no vendor binary executed, no module loaded, no hardware write |
| V-A commit | `5beef4e` (signed) |
| V-A.1 commit | `7487cb0` (signed) |
| PR | #6, merged as `3fbd416` |

## Phase V-A.1 corrections

- The prior conclusion that IPv6 ports/protocol are zero because the CPU never writes
  them is **withdrawn**. Hardware creates the UNBIND entry and its lookup keys; the CPU
  binds that same entry and preserves them.
- Candidate B (CPU field-write patch) is **withdrawn**. Candidate B2 (verify
  hardware-owned keys) is the prerequisite.
- Shipping `PpeTxHandler`/`PpeRxHandler` use the hardware-supplied FOE index directly;
  they do not allocate, hash-search, copy or clear the entry.
- Historical HNAT v2 `FoeBindToPpe` also omits IPv6 port/protocol writes; upstream
  `c4f033d9` documents hardware flow detection/entry creation with software supplying
  egress routing.
- `BIT_IPV6_HASH_FLAB` is a disabled, source-defined **hash-input selector** for IPv6
  5T/6RD. Whether it changes lookup matching is unresolved; it is not proven
  transport-independent forwarding.
- IPv6 3-tuple is software-classified, but hardware acceptance is separate:
  `HAS_OPTION_HEADER` and `IPV6_5T_6RD_WITHOUT_TCP_UDP` are exception reasons.
- The strongest model is hardware-managed keys + software actions (model 3), with
  precomputed intent + hardware-triggered binding (model 2) as the plausible proactive
  extension.

## Files added/changed in V-A.1

- `docs/phase5a/lifecycle.md` — FOE lifecycle and field-ownership matrix.
- `docs/phase5a/flow-label.md` — dormant FLAB mode analysis.
- `docs/phase5a/three-tuple.md` — 3T capability reassessment.
- `docs/phase5a/proactive.md` — four programming models and constraints.
- `docs/phase5a/physical-verification.md` — pre/post-bind observation proposal.
- `docs/phase5a/review-v51.md` — independent review disposition.
- Updated `docs/phase5a/candidates.md`, `ipv6-analysis.md`, `executive-report.md`,
  `evidence-index.md`, `continuation.md`.
- `tools/shipping_foe.py` — hardware view, key-preserving overlay, flow-label
  interpretation; no hardware writer.
- `tests/test_shipping_foe.py` — ownership, overlay, flow-label and view tests.
- Pinned `linux-c4f033d9-ppe-rework` and `rt-n56u-hnat-v2` in the source corpus.

## Open items

1. Independent review of V-A.1: complete; disposition in `review-v51.md`; all blocking
   findings fixed.
2. Full pytest/ruff/validate-data: **ALL_OK**; V-A.1 commit `7487cb0` signed and pushed.
3. PR #6 closure review is complete; merged as merge commit `3fbd416`. The corrected
   field-ownership record, exact physical protocol and campaign designs are in
   `docs/phase5b/`.
4. R0 executed once on 2026-12-07 (21:56:58Z–21:57:06Z) inside the owner-granted window;
   results are in `docs/phase5b/r0-record.md`. Do not rerun R0 without a fresh grant.
5. Future lab experiment: one pre/post-bind snapshot of a hardware-created UNBIND entry
   on a recoverable ER-X; no production instrumentation.
6. Flow-label lab experiment only after source applicability is accepted.

## Next-session starting point

Read `docs/phase5b/README.md`, `docs/phase5b/r0-record.md`,
`docs/phase5a/lifecycle.md`, `docs/phase5a/flow-label.md` and
`docs/phase5a/physical-verification.md`. Do **not** implement the withdrawn CPU
port/protocol patch. R0 is complete; the next physical task is P1 admission, not another R0.
The first scientific observation is still B2: whether the hardware-created UNBIND entry's
lookup fields exactly equal the controlled ingress tuple and whether the CPU bind preserves
them. A nonzero value is not sufficient. No production-router mutation beyond the completed
R0 is authorized.
