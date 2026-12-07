# Phase V-A continuation

## State

| Item | Value |
|---|---|
| Branch | `phase5a/shipping-firmware-analysis` |
| Base | `2fafd232e15361fd07271046337c6f131da76e60` (`main`) |
| Firmware | EdgeOS 3.0.1 `v3.0.1.5862409.250924.1407`, kernel `4.14.54-UBNT` |
| Analysis mode | offline only; no vendor binary executed, no module loaded, no hardware write |
| Commit | `5beef4ec804542ca1c2cf0f32ac159a5fa3fc3bf` (signed) |
| PR | #6, open and unmerged |

## What was established

- Artifact and member hashes, uImage CRCs and SquashFS superblock verified.
- Raw MIPS image mapped at `vaddr = 0x81001000 + file offset`; 20,609 kallsyms
  symbols recovered.
- Shipping implementation is the built-in `net/nat/hw_nat` HNAT v2.50 driver, not the
  older `mtk_offload.c` lineage.
- Control path: `system offload hwnat enable` -> `/proc/mt7621/hw_nat` ->
  `PpeTxHandler`/`PpeRxHandler` -> `PpeSetFoeEbl(1)`.
- IPv6 parser and 3T/5T/DSLite/6RD packet types are present. The L4 population is
  incomplete: no writes to `ipv6_5t_route.sport/dport` or `ipv6_3t_route.prot`.
- FOE geometry: 16,384 x 80 bytes (0x140000); reservation list
  `{12,25,38,51,76,89,102}`; no 115-specific handling.
- MT7530 ACL access path present via `/sbin/switch` and `fe_do_ioctl`; HNAT ACL policy
  engine excluded by `CONFIG_HNAT_V2=y`; VTCR sequence has no dedicated lock.
- Offline codec `tools/shipping_foe.py` and tests implemented.

## Files added

- `spec/phase5a/requirements.md`, `design.md`, `tasks.md`, `traceability.md`.
- `docs/phase5a/evidence-index.md`, `component-inventory.md`, `control-path.md`,
  `ipv6-analysis.md`, `foe-layout.md`, `switch-acl.md`, `differential.md`,
  `atlas-and-ledger.md`, `candidates.md`, `r0-manifest.md`, `prototype.md`,
  `executive-report.md`, `review.md`, `continuation.md`.
- `platforms/mediatek/mt7621/shipping-registers.yaml`.
- `tools/shipping_foe.py`, `tests/test_shipping_foe.py`.
- Additive `shipping_evidence` block in `research/hardware-reclamation/ledger.yaml`.

## Open items

1. Independent review disposition (run `/review` on the branch diff; fix blocking
   findings).
2. Full test/lint gate results (recorded in the final commit).
3. Open the public PR; do not merge.
4. Future lab experiment: build the IPv6 L4 fill in an experimental driver, install on
   a recoverable lab ER-X, and verify entry readback/hit behavior. Not authorized in
   this phase.

## Next-session starting point

Read `docs/phase5a/executive-report.md` and `docs/phase5a/ipv6-analysis.md` first. The
shortest path is candidate B: add IPv6 `sport`/`dport` and `prot` writes in
`PpeFillInL4Info`/`PpeFillInL3Info`, then test the completed entry on lab hardware.
Do not re-investigate the older `mtk_offload.c` AF_INET6 rejection; it is a different
lineage.
